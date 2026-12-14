"""领域模型：意图、Jenkins 凭证、大模型配置。"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping, Optional

from devops_copilot.constants import (
    DEFAULT_LLM_BASE_URL,
    DEFAULT_LLM_MODEL,
    DEFAULT_LLM_REASONING_EFFORT,
    SUPPORTED_ACTIONS,
    CHAT_ACTION,
)


def _to_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@dataclass(slots=True)
class IntentResult:
    """大模型解析出的结构化意图。"""

    action: str
    job_name: Optional[str] = None
    build_number: Optional[int] = None
    limit: Optional[int] = None
    reason: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "IntentResult":
        action = str(data.get("action") or CHAT_ACTION).strip().lower()
        if action not in SUPPORTED_ACTIONS:
            action = CHAT_ACTION

        job_name = data.get("job_name")
        return cls(
            action=action,
            job_name=str(job_name).strip() if job_name else None,
            build_number=_to_int(data.get("build_number")),
            limit=_to_int(data.get("limit")),
            reason=str(data.get("reason") or ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class JenkinsCredentials:
    """Jenkins 连接凭证（来自侧边栏或环境变量，不硬编码）。"""

    url: str
    username: str = ""
    token: str = ""

    @property
    def use_anonymous(self) -> bool:
        return not self.username and not self.token


@dataclass(frozen=True, slots=True)
class LLMConfig:
    """DeepSeek 大模型配置。"""

    api_key: str
    base_url: str = DEFAULT_LLM_BASE_URL
    model: str = DEFAULT_LLM_MODEL
    reasoning_effort: str = DEFAULT_LLM_REASONING_EFFORT
