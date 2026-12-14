from __future__ import annotations

from devops_copilot.models import IntentResult, JenkinsCredentials


def test_from_dict_full_payload() -> None:
    intent = IntentResult.from_dict(
        {
            "action": " Trigger_Build ",
            "job_name": " jenkins-demo ",
            "build_number": "7",
            "limit": 5,
            "reason": "用户要构建",
        }
    )
    assert intent.action == "trigger_build"
    assert intent.job_name == "jenkins-demo"
    assert intent.build_number == 7
    assert intent.limit == 5
    assert intent.reason == "用户要构建"


def test_from_dict_unknown_action_falls_back_to_chat() -> None:
    assert IntentResult.from_dict({"action": "delete_everything"}).action == "chat"


def test_from_dict_missing_action_falls_back_to_chat() -> None:
    assert IntentResult.from_dict({}).action == "chat"


def test_from_dict_bad_numbers_become_none() -> None:
    intent = IntentResult.from_dict(
        {"action": "get_build_status", "build_number": "abc", "limit": None}
    )
    assert intent.build_number is None
    assert intent.limit is None


def test_to_dict_roundtrip() -> None:
    intent = IntentResult(action="list_jobs", reason="全部任务")
    assert intent.to_dict() == {
        "action": "list_jobs",
        "job_name": None,
        "build_number": None,
        "limit": None,
        "reason": "全部任务",
    }


def test_credentials_anonymous_flag() -> None:
    assert JenkinsCredentials(url="http://x").use_anonymous is True
    assert JenkinsCredentials(url="http://x", username="u", token="t").use_anonymous is False
