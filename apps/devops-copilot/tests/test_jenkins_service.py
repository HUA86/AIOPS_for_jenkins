from __future__ import annotations

import jenkins
import pytest
import requests

from devops_copilot.exceptions import (
    BuildNotFoundError,
    JenkinsAuthError,
    JenkinsConnectionError,
    JobNotFoundError,
)
from devops_copilot.jenkins.service import JenkinsService
from devops_copilot.models import JenkinsCredentials
from tests.fakes import factory_for, make_jenkins_server

CREDS = JenkinsCredentials(url="http://jenkins:30008", username="root", token="root")


def service_with(server, credentials=CREDS) -> JenkinsService:
    return JenkinsService(credentials, server_factory=factory_for(server))


def test_connect_primes_auth_before_version() -> None:
    server = make_jenkins_server()
    service = service_with(server)

    service.connect()

    assert server.calls[0][0] == "connect"
    assert server.calls[1] == "whoami"
    assert server.calls[2] == "version"
    assert service.version == "2.580.3"


def test_connect_is_cached() -> None:
    server = make_jenkins_server()
    service = service_with(server)
    assert service.connect() is service.connect()
    assert sum(1 for call in server.calls if call[0] == "connect") == 1


def test_anonymous_mode_skips_whoami() -> None:
    server = make_jenkins_server()
    service = service_with(server, JenkinsCredentials(url="http://jenkins:30008"))

    service.connect()

    assert "whoami" not in server.calls
    assert "version" in server.calls


def test_incomplete_credentials_are_rejected() -> None:
    with pytest.raises(JenkinsConnectionError, match="API Token"):
        service_with(
            make_jenkins_server(), JenkinsCredentials(url="http://x", username="root")
        ).connect()
    with pytest.raises(JenkinsConnectionError, match="用户名"):
        service_with(
            make_jenkins_server(), JenkinsCredentials(url="http://x", token="root")
        ).connect()


def test_empty_url_is_rejected() -> None:
    with pytest.raises(JenkinsConnectionError, match="未配置"):
        service_with(make_jenkins_server(), JenkinsCredentials(url="")).connect()


def test_auth_error_is_translated() -> None:
    class AuthFailServer:
        def get_whoami(self):
            raise jenkins.JenkinsException("Error 403 Forbidden")

    with pytest.raises(JenkinsAuthError):
        JenkinsService(CREDS, server_factory=lambda *_: AuthFailServer()).connect()


def test_network_error_is_translated() -> None:
    def boom(*_):
        raise requests.exceptions.ConnectionError("refused")

    with pytest.raises(JenkinsConnectionError, match="无法连接到 Jenkins"):
        JenkinsService(CREDS, server_factory=boom).connect()


def test_list_jobs_summarises() -> None:
    server = make_jenkins_server(
        jobs=[{"name": "jenkins-demo", "url": "u", "color": "blue", "fullname": "jenkins-demo"}]
    )
    result = service_with(server).list_jobs()

    assert result["total_count"] == 1
    assert result["jobs"][0]["name"] == "jenkins-demo"


def test_trigger_build_calls_jenkins() -> None:
    server = make_jenkins_server(job_infos={"jenkins-demo": {"lastBuild": None}})
    result = service_with(server).trigger_build("jenkins-demo")

    assert result["queue_id"] == 42
    assert ("build", "jenkins-demo") in server.calls


def test_trigger_missing_job_raises() -> None:
    with pytest.raises(JobNotFoundError):
        service_with(make_jenkins_server()).trigger_build("nope")


def test_status_defaults_to_last_build() -> None:
    server = make_jenkins_server(
        job_infos={"jenkins-demo": {"lastBuild": {"number": 19}, "builds": [{"number": 19}]}},
        build_infos={
            ("jenkins-demo", 19): {"result": "SUCCESS", "building": False, "duration": 423_682}
        },
    )
    result = service_with(server).get_build_status("jenkins-demo")

    assert result["build_number"] == 19
    assert result["result"] == "SUCCESS"
    assert result["duration"] == "7 分 3 秒"


def test_status_without_builds_raises() -> None:
    server = make_jenkins_server(job_infos={"jenkins-demo": {"lastBuild": None}})
    with pytest.raises(BuildNotFoundError):
        service_with(server).get_build_status("jenkins-demo")


def test_history_marks_failed_build() -> None:
    server = make_jenkins_server(
        job_infos={"jenkins-demo": {"builds": [{"number": 2}, {"number": 1}]}},
        build_infos={
            ("jenkins-demo", 2): {"result": "FAILURE", "duration": 29_000},
            ("jenkins-demo", 1): {"result": "SUCCESS", "duration": 41_000},
        },
    )
    result = service_with(server).get_build_history("jenkins-demo", limit=2)

    assert [item["result"] for item in result["history"]] == ["FAILURE", "SUCCESS"]
    assert result["returned_count"] == 2


def test_build_log_is_previewed() -> None:
    server = make_jenkins_server(
        job_infos={"jenkins-demo": {"lastBuild": {"number": 19}}},
        build_infos={("jenkins-demo", 19): {"result": "SUCCESS"}},
        console={("jenkins-demo", 19): "x" * 9_000},
    )
    result = service_with(server).get_build_log("jenkins-demo")

    assert result["log_length"] == 9_000
    assert result["full_log_available"] is True
    assert "日志已截断" in result["log_preview"]


def test_alerts_flag_failed_job() -> None:
    server = make_jenkins_server(
        jobs=[{"name": "jenkins-demo", "fullname": "jenkins-demo", "color": "red"}],
        job_infos={"jenkins-demo": {"lastFailedBuild": {"number": 17}}},
    )
    result = service_with(server).get_alerts()

    assert result["error_count"] == 1
    assert result["alerts"][0]["build_number"] == 17


def test_stop_build_finds_running_build() -> None:
    server = make_jenkins_server(
        job_infos={"jenkins-demo": {"builds": [{"number": 20}]}},
        build_infos={("jenkins-demo", 20): {"building": True}},
    )
    result = service_with(server).stop_build("jenkins-demo")

    assert result["build_number"] == 20
    assert ("stop", "jenkins-demo", 20) in server.calls


def test_stop_build_without_running_build_raises() -> None:
    server = make_jenkins_server(
        job_infos={"jenkins-demo": {"builds": [{"number": 20}]}},
        build_infos={("jenkins-demo", 20): {"building": False}},
    )
    with pytest.raises(BuildNotFoundError):
        service_with(server).stop_build("jenkins-demo")


def test_analyze_failure_prefers_last_failed_build() -> None:
    server = make_jenkins_server(
        job_infos={
            "jenkins-demo": {"lastFailedBuild": {"number": 17}, "lastBuild": {"number": 19}}
        },
        build_infos={("jenkins-demo", 17): {"result": "FAILURE", "url": "u"}},
        console={("jenkins-demo", 17): "boom"},
    )
    result = service_with(server).analyze_failure("jenkins-demo")

    assert result["build_number"] == 17
    assert result["log"] == "boom"
