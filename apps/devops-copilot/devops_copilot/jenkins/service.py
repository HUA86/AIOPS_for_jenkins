"""封装 python-jenkins：连接、构建、日志、告警。"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Callable, Optional

import jenkins

from devops_copilot.constants import (
    DEFAULT_ALERT_SCAN_LIMIT,
    DEFAULT_HISTORY_LIMIT,
    DEFAULT_JENKINS_TIMEOUT,
    LOG_PREVIEW_CHARS,
)
from devops_copilot.exceptions import (
    BuildNotFoundError,
    JenkinsAuthError,
    JenkinsConnectionError,
    JenkinsError,
    JobNotFoundError,
)
from devops_copilot.models import JenkinsCredentials
from devops_copilot.utils import format_duration, truncate_log

logger = logging.getLogger(__name__)

# (url, username, token) -> jenkins.Jenkins，测试时可注入假对象
ServerFactory = Callable[[str, str, str], Any]

_AUTH_KEYWORDS = ("401", "403", "unauthorized", "forbidden", "authentication")


def _default_server_factory(url: str, username: str, token: str) -> Any:
    if username and token:
        return jenkins.Jenkins(
            url, username=username, password=token, timeout=DEFAULT_JENKINS_TIMEOUT
        )
    return jenkins.Jenkins(url, timeout=DEFAULT_JENKINS_TIMEOUT)


class JenkinsService:
    """Jenkins 业务能力（懒加载连接 + 连接缓存）。"""

    def __init__(
        self,
        credentials: JenkinsCredentials,
        *,
        server_factory: ServerFactory | None = None,
    ) -> None:
        self.credentials = credentials
        self._server_factory = server_factory or _default_server_factory
        self._server: Any | None = None
        self._version: str | None = None

    # ---- 连接管理 ----
    def connect(self) -> Any:
        """建立（并缓存）Jenkins 连接。

        注意：python-jenkins 1.8.x 的 get_version() 首个请求不带认证，对开启了鉴权、
        匿名返回 403 的 Jenkins 会被误判为认证失败。因此先用一次带认证的 whoAmI
        请求完成认证协商，再取版本号。
        """
        if self._server is not None:
            return self._server

        credentials = self.credentials
        if not credentials.url:
            raise JenkinsConnectionError("Jenkins 服务地址未配置")
        if credentials.username and not credentials.token:
            raise JenkinsConnectionError("已填写用户名但未填写 API Token，请补全")
        if credentials.token and not credentials.username:
            raise JenkinsConnectionError("已填写 API Token 但未填写用户名，请补全")

        url = credentials.url.rstrip("/")
        try:
            server = self._server_factory(url, credentials.username, credentials.token)
            if not credentials.use_anonymous:
                server.get_whoami()
            self._version = server.get_version()
        except jenkins.JenkinsException as exc:
            raise self._translate(exc, url) from exc
        except Exception as exc:  # 网络层异常
            raise self._translate_network(exc, url) from exc

        self._server = server
        logger.info("Jenkins 已连接：%s（版本 %s）", url, self._version)
        return server

    @property
    def version(self) -> str | None:
        return self._version

    def _translate(self, exc: Exception, url: str) -> JenkinsError:
        message = str(exc)
        lowered = message.lower()
        if any(keyword in lowered for keyword in _AUTH_KEYWORDS):
            if self.credentials.use_anonymous:
                return JenkinsAuthError("Jenkins 不允许匿名访问，请填写用户名和 API Token")
            return JenkinsAuthError(
                "Jenkins 认证失败：请检查用户名和 API Token 是否正确。"
                "（API 接口使用 Token，不是网页登录密码）"
            )
        return JenkinsError(f"Jenkins 接口错误：{message}（{url}）")

    def _translate_network(self, exc: Exception, url: str) -> JenkinsError:
        name = type(exc).__name__
        if "Connection" in name or "Timeout" in name:
            return JenkinsConnectionError(
                f"无法连接到 Jenkins（{url}），请确认地址可达、端口开放、服务已启动"
            )
        return JenkinsConnectionError(f"Jenkins 连接异常：{exc}")

    # ---- 内部工具 ----
    def _ensure_job_exists(self, server: Any, job_name: str) -> None:
        try:
            server.get_job_name(job_name)
        except jenkins.JenkinsException as exc:
            raise JobNotFoundError(f"任务「{job_name}」不存在，请检查任务名称是否正确") from exc

    def _resolve_build_number(
        self, server: Any, job_name: str, build_number: Optional[int]
    ) -> int:
        if build_number is not None:
            return build_number
        last_build = server.get_job_info(job_name).get("lastBuild")
        if not last_build:
            raise BuildNotFoundError(f"任务「{job_name}」还没有任何构建记录")
        return last_build["number"]

    def _find_running_build(self, server: Any, job_name: str) -> Optional[int]:
        for build_ref in server.get_job_info(job_name).get("builds", []):
            if server.get_build_info(job_name, build_ref["number"]).get("building"):
                return build_ref["number"]
        return None

    @staticmethod
    def _result_of(build_info: dict[str, Any]) -> str:
        if build_info.get("result"):
            return build_info["result"]
        return "BUILDING" if build_info.get("building") else "UNKNOWN"

    # ---- 业务能力 ----
    def list_jobs(self) -> dict[str, Any]:
        """列出所有任务及数量。"""
        server = self.connect()
        jobs = [
            {
                "name": job.get("name"),
                "url": job.get("url"),
                "color": job.get("color"),
                "full_name": job.get("fullname", job.get("name")),
            }
            for job in server.get_all_jobs(folder_depth=3)
        ]
        return {
            "total_count": len(jobs),
            "jobs": jobs,
            "queried_at": datetime.now().isoformat(),
        }

    def trigger_build(self, job_name: str) -> dict[str, Any]:
        """触发指定任务构建。"""
        server = self.connect()
        self._ensure_job_exists(server, job_name)
        queue_id = server.build_job(job_name)
        logger.info("已触发构建：%s（queue=%s）", job_name, queue_id)
        return {
            "job_name": job_name,
            "queue_id": queue_id,
            "message": f"已成功触发任务「{job_name}」的构建",
            "triggered_at": datetime.now().isoformat(),
        }

    def get_build_status(
        self, job_name: str, build_number: Optional[int] = None
    ) -> dict[str, Any]:
        server = self.connect()
        self._ensure_job_exists(server, job_name)
        number = self._resolve_build_number(server, job_name, build_number)
        info = server.get_build_info(job_name, number)
        return {
            "job_name": job_name,
            "build_number": number,
            "result": self._result_of(info),
            "building": info.get("building", False),
            "duration": format_duration(info.get("duration")),
            "duration_ms": info.get("duration"),
            "timestamp": info.get("timestamp"),
            "url": info.get("url"),
            "description": info.get("description"),
        }

    def get_build_history(
        self, job_name: str, limit: int = DEFAULT_HISTORY_LIMIT
    ) -> dict[str, Any]:
        server = self.connect()
        self._ensure_job_exists(server, job_name)
        info = server.get_job_info(job_name)
        builds = info.get("builds", [])[:limit]
        history = []
        for ref in builds:
            build_info = server.get_build_info(job_name, ref["number"])
            history.append(
                {
                    "number": ref["number"],
                    "result": self._result_of(build_info),
                    "building": build_info.get("building", False),
                    "duration": format_duration(build_info.get("duration")),
                    "timestamp": build_info.get("timestamp"),
                    "url": build_info.get("url"),
                }
            )
        return {
            "job_name": job_name,
            "total_builds": len(info.get("builds", [])),
            "returned_count": len(history),
            "history": history,
        }

    def get_build_log(
        self, job_name: str, build_number: Optional[int] = None
    ) -> dict[str, Any]:
        server = self.connect()
        self._ensure_job_exists(server, job_name)
        number = self._resolve_build_number(server, job_name, build_number)
        log = server.get_build_console_output(job_name, number)
        return {
            "job_name": job_name,
            "build_number": number,
            "log_length": len(log),
            "log_preview": truncate_log(log, LOG_PREVIEW_CHARS),
            "full_log_available": len(log) > LOG_PREVIEW_CHARS,
        }

    def stop_build(
        self, job_name: str, build_number: Optional[int] = None
    ) -> dict[str, Any]:
        server = self.connect()
        self._ensure_job_exists(server, job_name)
        if build_number is None:
            build_number = self._find_running_build(server, job_name)
            if build_number is None:
                raise BuildNotFoundError(f"任务「{job_name}」当前没有正在运行的构建")
        elif not server.get_build_info(job_name, build_number).get("building"):
            raise BuildNotFoundError(f"任务「{job_name}」的第 {build_number} 次构建未在运行中")

        server.stop_build(job_name, build_number)
        logger.info("已发送停止指令：%s #%s", job_name, build_number)
        return {
            "job_name": job_name,
            "build_number": build_number,
            "message": f"已向任务「{job_name}」第 {build_number} 次构建发送停止指令",
            "stopped_at": datetime.now().isoformat(),
        }

    def get_alerts(self, scan_limit: int = DEFAULT_ALERT_SCAN_LIMIT) -> dict[str, Any]:
        """扫描任务，汇总失败 / 不稳定 / 构建中 的告警。"""
        server = self.connect()
        jobs = server.get_all_jobs(folder_depth=3)
        alerts: list[dict[str, Any]] = []

        for job in jobs[:scan_limit]:
            name = job.get("fullname") or job.get("name")
            if not name:
                continue
            try:
                info = server.get_job_info(name)
            except jenkins.JenkinsException:
                continue

            color = job.get("color", "")
            last_build = info.get("lastBuild")
            last_failed = info.get("lastFailedBuild")
            last_unstable = info.get("lastUnstableBuild")

            if color.endswith("_anime"):
                alerts.append(
                    {
                        "level": "info",
                        "job_name": name,
                        "type": "building",
                        "message": f"任务「{name}」正在构建中",
                    }
                )
            elif "red" in color and last_failed:
                alerts.append(
                    {
                        "level": "error",
                        "job_name": name,
                        "type": "failure",
                        "build_number": last_failed.get("number"),
                        "message": f"任务「{name}」最近构建失败（第 {last_failed.get('number')} 次）",
                    }
                )
            elif "yellow" in color and last_unstable:
                alerts.append(
                    {
                        "level": "warning",
                        "job_name": name,
                        "type": "unstable",
                        "build_number": last_unstable.get("number"),
                        "message": f"任务「{name}」构建不稳定（第 {last_unstable.get('number')} 次）",
                    }
                )
            elif last_build:
                build_info = server.get_build_info(name, last_build["number"])
                if build_info.get("building") is False and build_info.get("result") == "FAILURE":
                    alerts.append(
                        {
                            "level": "error",
                            "job_name": name,
                            "type": "failure",
                            "build_number": last_build["number"],
                            "message": f"任务「{name}」最新一次构建失败",
                        }
                    )

        return {
            "total_alerts": len(alerts),
            "error_count": sum(1 for alert in alerts if alert["level"] == "error"),
            "warning_count": sum(1 for alert in alerts if alert["level"] == "warning"),
            "alerts": alerts,
            "scanned_jobs": min(len(jobs), scan_limit),
            "queried_at": datetime.now().isoformat(),
        }

    def analyze_failure(
        self, job_name: str, build_number: Optional[int] = None
    ) -> dict[str, Any]:
        """取失败构建的日志，交给上层做排障分析。"""
        server = self.connect()
        self._ensure_job_exists(server, job_name)

        if build_number is None:
            info = server.get_job_info(job_name)
            target = info.get("lastFailedBuild") or info.get("lastBuild")
            if not target:
                raise BuildNotFoundError(f"任务「{job_name}」没有可分析的构建记录")
            build_number = target["number"]

        build_info = server.get_build_info(job_name, build_number)
        log = server.get_build_console_output(job_name, build_number)
        return {
            "job_name": job_name,
            "build_number": build_number,
            "result": build_info.get("result"),
            "log": log,
            "url": build_info.get("url"),
        }
