from __future__ import annotations

from types import SimpleNamespace

import pytest

from devops_copilot.exceptions import IntentParseError, LLMError
from devops_copilot.llm.client import DeepSeekClient
from devops_copilot.models import LLMConfig
from tests.fakes import FakeOpenAI

CONFIG = LLMConfig(api_key="sk-test", model="deepseek-v4-pro", reasoning_effort="high")


class _BoomCompletions:
    def create(self, **kwargs):
        raise RuntimeError("network down")


def test_parse_intent_returns_structured_result() -> None:
    fake = FakeOpenAI('{"action": "trigger_build", "job_name": "jenkins-demo"}')
    client = DeepSeekClient(CONFIG, client=fake)

    intent = client.parse_intent("启动 jenkins-demo", [])

    assert intent.action == "trigger_build"
    assert intent.job_name == "jenkins-demo"
    payload = fake.calls[0]
    assert payload["model"] == "deepseek-v4-pro"
    assert payload["reasoning_effort"] == "high"
    assert payload["extra_body"] == {"thinking": {"type": "enabled"}}
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][-1]["content"] == "启动 jenkins-demo"


def test_parse_intent_rejects_non_json_reply() -> None:
    client = DeepSeekClient(CONFIG, client=FakeOpenAI("我不知道你在说什么"))
    with pytest.raises(IntentParseError):
        client.parse_intent("随便", [])


def test_chat_wraps_api_errors() -> None:
    client = DeepSeekClient(
        CONFIG, client=SimpleNamespace(chat=SimpleNamespace(completions=_BoomCompletions()))
    )
    with pytest.raises(LLMError, match="network down"):
        client.chat([{"role": "user", "content": "hi"}], "system")


def test_empty_content_raises() -> None:
    client = DeepSeekClient(CONFIG, client=FakeOpenAI(""))
    with pytest.raises(LLMError):
        client.chat([{"role": "user", "content": "hi"}], "system")


def test_format_response_embeds_payload() -> None:
    fake = FakeOpenAI("已触发构建")
    client = DeepSeekClient(CONFIG, client=fake)

    reply = client.format_response("启动任务", {"job_name": "jenkins-demo"}, "trigger_build")

    assert reply == "已触发构建"
    user_message = fake.calls[0]["messages"][-1]["content"]
    assert "触发构建" in user_message
    assert "jenkins-demo" in user_message


def test_analyze_failure_truncates_long_log() -> None:
    fake = FakeOpenAI("分析结果")
    client = DeepSeekClient(CONFIG, client=fake)
    long_log = "ERROR " * 10_000

    client.analyze_failure_log("jenkins-demo", 17, long_log)

    prompt = fake.calls[0]["messages"][-1]["content"]
    assert "日志已截断" in prompt
    assert len(prompt) < len(long_log)


def test_missing_api_key_is_rejected() -> None:
    with pytest.raises(LLMError):
        DeepSeekClient(LLMConfig(api_key=""))
