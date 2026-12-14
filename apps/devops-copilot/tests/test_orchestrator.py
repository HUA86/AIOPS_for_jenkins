from __future__ import annotations

import pytest

from devops_copilot.exceptions import InvalidRequestError
from devops_copilot.models import IntentResult
from devops_copilot.orchestrator import DevOpsOrchestrator


class FakeLLM:
    def __init__(self, intent: IntentResult) -> None:
        self.intent = intent
        self.calls: list[str] = []

    def parse_intent(self, user_input, history):
        self.calls.append("parse_intent")
        return self.intent

    def chat(self, messages, system_prompt, temperature=0.3):
        self.calls.append("chat")
        return "闲聊回复"

    def format_response(self, user_input, raw_data, action):
        self.calls.append("format_response")
        return f"格式化:{action}"

    def analyze_failure_log(self, job_name, build_number, log):
        self.calls.append("analyze_failure_log")
        return f"分析:{job_name}#{build_number}"


class FakeJenkins:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def list_jobs(self):
        self.calls.append("list_jobs")
        return {"total_count": 2, "jobs": []}

    def get_alerts(self):
        self.calls.append("get_alerts")
        return {"total_alerts": 0}

    def trigger_build(self, job_name):
        self.calls.append("trigger_build")
        return {"job_name": job_name, "queue_id": 1}

    def get_build_status(self, job_name, build_number=None):
        self.calls.append("get_build_status")
        return {"job_name": job_name, "build_number": 19, "result": "SUCCESS"}

    def get_build_history(self, job_name, limit=10):
        self.calls.append("get_build_history")
        return {"history": [], "returned_count": 0}

    def get_build_log(self, job_name, build_number=None):
        self.calls.append("get_build_log")
        return {"log_preview": ""}

    def stop_build(self, job_name, build_number=None):
        self.calls.append("stop_build")
        return {"job_name": job_name, "build_number": 1}

    def analyze_failure(self, job_name, build_number=None):
        self.calls.append("analyze_failure")
        return {"job_name": job_name, "build_number": 17, "log": "boom"}


def build_orchestrator(intent: IntentResult) -> tuple[DevOpsOrchestrator, FakeLLM, FakeJenkins]:
    llm = FakeLLM(intent)
    jenkins = FakeJenkins()
    return DevOpsOrchestrator(jenkins, llm), llm, jenkins


def test_chat_action_skips_jenkins() -> None:
    orchestrator, llm, jenkins = build_orchestrator(IntentResult(action="chat"))

    result = orchestrator.execute("你好", [])

    assert result.reply == "闲聊回复"
    assert result.raw_result is None
    assert jenkins.calls == []
    assert llm.calls == ["parse_intent", "chat"]


def test_list_jobs_is_dispatched() -> None:
    orchestrator, _, jenkins = build_orchestrator(IntentResult(action="list_jobs"))

    result = orchestrator.execute("列出所有任务", [])

    assert jenkins.calls == ["list_jobs"]
    assert result.raw_result == {"total_count": 2, "jobs": []}
    assert result.reply == "格式化:list_jobs"


def test_trigger_build_passes_job_name() -> None:
    orchestrator, _, jenkins = build_orchestrator(
        IntentResult(action="trigger_build", job_name="jenkins-demo")
    )

    result = orchestrator.execute("启动 jenkins-demo", [])

    assert jenkins.calls == ["trigger_build"]
    assert result.raw_result["job_name"] == "jenkins-demo"


def test_job_required_action_without_job_raises() -> None:
    orchestrator, _, jenkins = build_orchestrator(IntentResult(action="trigger_build"))

    with pytest.raises(InvalidRequestError, match="需要指定任务名称"):
        orchestrator.execute("启动那个", [])

    assert jenkins.calls == []


def test_analyze_failure_uses_dedicated_prompt() -> None:
    orchestrator, llm, _ = build_orchestrator(
        IntentResult(action="analyze_failure", job_name="jenkins-demo")
    )

    result = orchestrator.execute("分析失败原因", [])

    assert llm.calls[-1] == "analyze_failure_log"
    assert result.reply == "分析:jenkins-demo#17"


def test_unknown_action_raises() -> None:
    orchestrator, _, _ = build_orchestrator(IntentResult(action="whatever"))

    with pytest.raises(InvalidRequestError, match="不支持的动作"):
        orchestrator.execute("???", [])


def test_debug_payload_shape() -> None:
    orchestrator, _, _ = build_orchestrator(IntentResult(action="list_jobs", reason="全部"))

    debug = orchestrator.execute("列出所有任务", []).to_debug()

    assert debug["intent"]["action"] == "list_jobs"
    assert debug["jenkins_result"]["total_count"] == 2
