"""全局常量：默认配置、动作枚举、中文文案。"""

from __future__ import annotations

# ---- 默认配置 ----
# Jenkins 地址不设默认值：由 .env / 环境变量 / 侧边栏提供，避免把任何地址写进代码
DEFAULT_JENKINS_URL = ""
DEFAULT_JENKINS_TIMEOUT = 30
DEFAULT_LLM_BASE_URL = "https://api.deepseek.com"
DEFAULT_LLM_MODEL = "deepseek-v4-pro"
DEFAULT_LLM_REASONING_EFFORT = "high"

# ---- 业务默认值 ----
DEFAULT_HISTORY_LIMIT = 10
DEFAULT_ALERT_SCAN_LIMIT = 50
LOG_TRUNCATE_CHARS = 12_000
LOG_PREVIEW_CHARS = 8_000

# ---- 动作 ----
CHAT_ACTION = "chat"

SUPPORTED_ACTIONS: tuple[str, ...] = (
    "list_jobs",
    "trigger_build",
    "get_build_status",
    "get_build_history",
    "get_build_log",
    "stop_build",
    "get_alerts",
    "analyze_failure",
    "chat",
)

ACTION_LABELS: dict[str, str] = {
    "list_jobs": "列出所有任务",
    "trigger_build": "触发构建",
    "get_build_status": "查询构建状态",
    "get_build_history": "查询构建历史",
    "get_build_log": "获取构建日志",
    "stop_build": "停止构建",
    "get_alerts": "获取异常告警",
    "analyze_failure": "分析失败原因",
    "chat": "普通对话",
}

# 需要 job_name 的动作
JOB_REQUIRED_ACTIONS: frozenset[str] = frozenset(
    {
        "trigger_build",
        "get_build_status",
        "get_build_history",
        "get_build_log",
        "stop_build",
        "analyze_failure",
    }
)

# ---- Jenkins 构建状态 ----
BUILD_RESULT_LABELS: dict[str, str] = {
    "SUCCESS": "成功",
    "FAILURE": "失败",
    "UNSTABLE": "不稳定",
    "ABORTED": "已中止",
    "NOT_BUILT": "未构建",
    "BUILDING": "构建中",
    "UNKNOWN": "未知",
}

BUILD_RESULT_EMOJI: dict[str, str] = {
    "SUCCESS": "✅",
    "FAILURE": "❌",
    "UNSTABLE": "⚠️",
    "ABORTED": "⏹️",
    "NOT_BUILT": "⬜",
    "BUILDING": "🔄",
}
