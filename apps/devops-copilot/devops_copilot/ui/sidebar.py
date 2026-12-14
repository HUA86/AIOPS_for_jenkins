"""左侧配置面板：Jenkins 连接测试 + 大模型密钥。"""

from __future__ import annotations

import logging

import requests
import streamlit as st
from requests.auth import HTTPBasicAuth

from devops_copilot.config import AppConfig
from devops_copilot.constants import ACTION_LABELS, SUPPORTED_ACTIONS
from devops_copilot.exceptions import JenkinsError
from devops_copilot.jenkins.service import JenkinsService
from devops_copilot.models import JenkinsCredentials, LLMConfig

logger = logging.getLogger(__name__)


def render_sidebar(config: AppConfig) -> tuple[JenkinsCredentials, LLMConfig]:
    """渲染配置面板，返回当前的 Jenkins 凭证与大模型配置。"""
    st.sidebar.title("⚙️ 配置面板")

    with st.sidebar.form("jenkins_form", clear_on_submit=False):
        st.markdown("**Jenkins 连接**")
        st.caption("使用「用户名 + API Token」认证，Token 在 Jenkins → 设置 → API Token 生成")

        jenkins_url = st.text_input(
            "服务地址",
            value=st.session_state.jenkins_url,
            placeholder="http://jenkins.example.com:30008",
        )
        jenkins_user = st.text_input(
            "用户名",
            value=st.session_state.jenkins_user,
            placeholder="例如：root",
        )
        jenkins_token = st.text_input(
            "API Token",
            value=st.session_state.jenkins_token,
            type="password",
            placeholder="粘贴 Jenkins API Token",
        )
        test_submitted = st.form_submit_button(
            "🔗 测试 Jenkins 连接",
            use_container_width=True,
            type="primary",
        )

    if test_submitted:
        st.session_state.jenkins_url = jenkins_url.strip()
        st.session_state.jenkins_user = jenkins_user.strip()
        st.session_state.jenkins_token = jenkins_token.strip()
        test_jenkins_connection(
            JenkinsCredentials(
                url=st.session_state.jenkins_url,
                username=st.session_state.jenkins_user,
                token=st.session_state.jenkins_token,
            )
        )

    if st.session_state.jenkins_test_msg:
        (st.sidebar.success if st.session_state.jenkins_test_ok else st.sidebar.error)(
            st.session_state.jenkins_test_msg
        )

    st.sidebar.divider()
    st.sidebar.subheader("DeepSeek 大模型")
    deepseek_key = st.sidebar.text_input(
        "大模型密钥",
        value=st.session_state.deepseek_key,
        type="password",
        placeholder="请输入 DeepSeek 密钥（sk- 开头）",
        key="deepseek_key_input",
    )
    st.session_state.deepseek_key = deepseek_key.strip()

    st.sidebar.divider()
    st.sidebar.markdown("**支持的操作**")
    for action in SUPPORTED_ACTIONS:
        st.sidebar.caption(f"• {ACTION_LABELS.get(action, action)}")

    st.sidebar.divider()
    if st.sidebar.button("🗑️ 清空对话记录", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_intent = None
        st.session_state.last_debug = None
        st.rerun()

    credentials = JenkinsCredentials(
        url=st.session_state.jenkins_url,
        username=st.session_state.jenkins_user,
        token=st.session_state.jenkins_token,
    )
    llm_config = LLMConfig(
        api_key=st.session_state.deepseek_key,
        base_url=config.llm_base_url,
        model=config.llm_model,
        reasoning_effort=config.llm_reasoning_effort,
    )
    return credentials, llm_config


def _probe_http(credentials: JenkinsCredentials) -> tuple[bool, str]:
    """先用 requests 直连 /api/json，错误信息比 python-jenkins 更清楚。"""
    url = credentials.url.rstrip("/") + "/api/json?tree=jobs[name]"
    try:
        if credentials.use_anonymous:
            response = requests.get(url, timeout=15)
        else:
            response = requests.get(
                url,
                auth=HTTPBasicAuth(credentials.username, credentials.token),
                timeout=15,
            )
    except requests.ConnectionError:
        return False, (
            f"无法连接到 {credentials.url}，"
            "请检查地址是否正确、Jenkins 是否已启动、网络是否可达"
        )
    except requests.Timeout:
        return False, f"连接 {credentials.url} 超时，请检查 Jenkins 服务是否正常"
    except Exception as exc:
        return False, f"网络异常：{exc}"

    if response.status_code == 200:
        return True, "HTTP 接口连通正常"
    if response.status_code == 401:
        return False, "认证失败（401）：用户名或 API Token 不正确，请重新生成 Token 后重试"
    if response.status_code == 403:
        return False, "权限不足（403）：该 Token 没有访问 Jenkins 的权限"
    return False, f"Jenkins 返回 HTTP {response.status_code}：{response.text[:150]}"


def test_jenkins_connection(credentials: JenkinsCredentials) -> None:
    """两步校验：HTTP 可达性 + python-jenkins 认证，结果写入 session_state 持久显示。"""
    if not credentials.url:
        _record(False, "请先填写 Jenkins 服务地址")
        return
    if not credentials.use_anonymous and not (credentials.username and credentials.token):
        _record(False, "请同时填写用户名和 API Token")
        return

    ok, http_message = _probe_http(credentials)
    if not ok:
        _record(False, http_message)
        return

    try:
        service = JenkinsService(credentials)
        server = service.connect()
        try:
            whoami = server.get_whoami()
            user_name = whoami.get("fullName") or whoami.get("id") or credentials.username
        except Exception:
            user_name = credentials.username
        job_count = len(server.get_all_jobs())
        _record(
            True,
            f"✅ 连接成功！版本 {service.version}，用户 {user_name}，共 {job_count} 个任务",
        )
    except JenkinsError as exc:
        _record(False, str(exc))
    except Exception as exc:
        logger.exception("Jenkins 连接测试出现未知异常")
        _record(False, f"连接异常：{exc}")


def _record(ok: bool, message: str) -> None:
    st.session_state.jenkins_connected = ok
    st.session_state.jenkins_test_ok = ok
    st.session_state.jenkins_test_msg = message
