"""编排层：意图解析 -> Jenkins 调用 -> 中文回复。"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from devops_copilot.constants import ACTION_LABELS, CHAT_ACTION, JOB_REQUIRED_ACTIONS
from devops_copilot.exceptions import InvalidRequestError
from devops_copilot.jenkins.service import JenkinsService
from devops_copilot.llm.client import DeepSeekClient
from devops_copilot.llm.prompts import RESPONSE_SYSTEM_PROMPT
from devops_copilot.models import IntentResult

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ExecutionResult:
    """一次对话的完整结果，便于 UI 与测试复用。"""

    reply: str
    intent: IntentResult
    raw_result: Any | None = None

    def to_debug(self) -> dict[str, Any]:
        return {"intent": self.intent.to_dict(), "jenkins_result": self.raw_result}


@dataclass(slots=True)
class DevOpsOrchestrator:
    """协调 LLM 意图解析、Jenkins 操作与结果整理。"""

    jenkins: JenkinsService
    llm: DeepSeekClient

    def execute(
        self, user_input: str, history: Sequence[Mapping[str, str]]
    ) -> ExecutionResult:
        intent = self.llm.parse_intent(user_input, history)

        if intent.action == CHAT_ACTION:
            reply = self.llm.chat(
                [*history, {"role": "user", "content": user_input}],
                RESPONSE_SYSTEM_PROMPT,
            )
            return ExecutionResult(reply=reply, intent=intent, raw_result=None)

        raw_result = self._dispatch(intent)

        if intent.action == "analyze_failure":
            reply = self.llm.analyze_failure_log(
                raw_result["job_name"], raw_result["build_number"], raw_result.get("log", "")
            )
        else:
            reply = self.llm.format_response(user_input, raw_result, intent.action)

        return ExecutionResult(reply=reply, intent=intent, raw_result=raw_result)

    def _dispatch(self, intent: IntentResult) -> Any:
        action = intent.action
        job = intent.job_name

        if action == "list_jobs":
            return self.jenkins.list_jobs()
        if action == "get_alerts":
            return self.jenkins.get_alerts()

        if action in JOB_REQUIRED_ACTIONS and not job:
            raise InvalidRequestError(
                f"「{ACTION_LABELS.get(action, action)}」操作需要指定任务名称，"
                "请在对话中说明要操作哪个任务"
            )

        if action == "trigger_build":
            return self.jenkins.trigger_build(job)
        if action == "get_build_status":
            return self.jenkins.get_build_status(job, intent.build_number)
        if action == "get_build_history":
            return self.jenkins.get_build_history(job, intent.limit or 10)
        if action == "get_build_log":
            return self.jenkins.get_build_log(job, intent.build_number)
        if action == "stop_build":
            return self.jenkins.stop_build(job, intent.build_number)
        if action == "analyze_failure":
            return self.jenkins.analyze_failure(job, intent.build_number)

        raise InvalidRequestError(f"不支持的动作: {action}")
