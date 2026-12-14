"""对话式 DevOps 运维平台（DeepSeek + Jenkins + Streamlit）。

分层：
    constants   常量与文案
    config      运行配置（环境变量 / .env）
    models      领域模型
    utils       纯函数工具
    llm         大模型调用（意图解析、结果整理）
    jenkins     Jenkins REST API 操作
    orchestrator 编排：意图 -> Jenkins -> 中文回复
    ui          Streamlit 界面
"""

from devops_copilot.models import IntentResult, JenkinsCredentials, LLMConfig
from devops_copilot.orchestrator import DevOpsOrchestrator, ExecutionResult

__version__ = "1.0.0"

__all__ = [
    "DevOpsOrchestrator",
    "ExecutionResult",
    "IntentResult",
    "JenkinsCredentials",
    "LLMConfig",
    "__version__",
]
