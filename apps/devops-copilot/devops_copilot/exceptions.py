"""异常层次：让 UI 能按类型给出不同的中文提示。"""

from __future__ import annotations


class DevOpsCopilotError(Exception):
    """所有自定义异常的基类。"""


class ConfigurationError(DevOpsCopilotError):
    """配置缺失或非法。"""


class InvalidRequestError(DevOpsCopilotError, ValueError):
    """用户参数不合法（例如缺少任务名）。"""


class JenkinsError(DevOpsCopilotError):
    """Jenkins 相关错误基类。"""


class JenkinsConnectionError(JenkinsError, ConnectionError):
    """连不上 Jenkins，或凭证不完整。"""


class JenkinsAuthError(JenkinsConnectionError):
    """认证失败（401/403）。"""


class JobNotFoundError(InvalidRequestError):
    """指定的 Jenkins 任务不存在。"""


class BuildNotFoundError(InvalidRequestError):
    """指定的构建编号不存在，或没有可用的构建记录。"""


class LLMError(DevOpsCopilotError):
    """大模型调用失败。"""


class IntentParseError(LLMError):
    """无法把大模型回复解析成意图 JSON。"""
