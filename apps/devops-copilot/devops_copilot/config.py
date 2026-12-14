"""运行配置：优先读环境变量，其次读同目录 .env。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from dotenv import load_dotenv

from devops_copilot.constants import (
    DEFAULT_JENKINS_URL,
    DEFAULT_LLM_BASE_URL,
    DEFAULT_LLM_MODEL,
    DEFAULT_LLM_REASONING_EFFORT,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _read(source: Mapping[str, str], *names: str, default: str = "") -> str:
    """按顺序取第一个非空环境变量。"""
    for name in names:
        value = source.get(name)
        if value is not None and value.strip():
            return value.strip()
    return default


@dataclass(frozen=True, slots=True)
class AppConfig:
    """应用级配置（不可变）。"""

    jenkins_url: str = DEFAULT_JENKINS_URL
    jenkins_username: str = ""
    jenkins_token: str = ""
    llm_api_key: str = ""
    llm_base_url: str = DEFAULT_LLM_BASE_URL
    llm_model: str = DEFAULT_LLM_MODEL
    llm_reasoning_effort: str = DEFAULT_LLM_REASONING_EFFORT
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "AppConfig":
        """从环境变量构造；显式传入 env 时便于测试。"""
        if env is None:
            load_dotenv(PROJECT_ROOT / ".env", override=False)
            source: Mapping[str, str] = os.environ
        else:
            source = env

        return cls(
            jenkins_url=_read(source, "JENKINS_URL", default=DEFAULT_JENKINS_URL).rstrip("/"),
            jenkins_username=_read(source, "JENKINS_USERNAME"),
            jenkins_token=_read(source, "JENKINS_TOKEN", "JENKINS_API_TOKEN"),
            llm_api_key=_read(source, "DEEPSEEK_API_KEY", "LLM_API_KEY"),
            llm_base_url=_read(source, "DEEPSEEK_BASE_URL", default=DEFAULT_LLM_BASE_URL),
            llm_model=_read(source, "DEEPSEEK_MODEL", default=DEFAULT_LLM_MODEL),
            llm_reasoning_effort=_read(
                source, "LLM_REASONING_EFFORT", default=DEFAULT_LLM_REASONING_EFFORT
            ),
            log_level=_read(source, "LOG_LEVEL", default="INFO").upper(),
        )
