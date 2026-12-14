"""测试替身：假 Jenkins 服务、假 OpenAI 客户端。"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import jenkins


class FakeServer:
    """模拟 python-jenkins 的 Jenkins 对象。"""

    def __init__(self) -> None:
        self.calls: list[Any] = []
        self.version = "2.580.3"
        self.whoami = {"id": "root", "fullName": "root"}
        self.jobs: list[dict[str, Any]] = []
        self.job_infos: dict[str, dict[str, Any]] = {}
        self.build_infos: dict[tuple[str, int], dict[str, Any]] = {}
        self.console: dict[tuple[str, int], str] = {}

    def get_whoami(self) -> dict[str, Any]:
        self.calls.append("whoami")
        return self.whoami

    def get_version(self) -> str:
        self.calls.append("version")
        return self.version

    def get_all_jobs(self, folder_depth: int = 3) -> list[dict[str, Any]]:
        self.calls.append("all_jobs")
        return self.jobs

    def get_job_name(self, name: str) -> str:
        if name not in self.job_infos:
            raise jenkins.JenkinsException(f"job[{name}] not found")
        return name

    def get_job_info(self, name: str) -> dict[str, Any]:
        self.calls.append(("job_info", name))
        return self.job_infos[name]

    def get_build_info(self, name: str, number: int) -> dict[str, Any]:
        self.calls.append(("build_info", name, number))
        return self.build_infos[(name, number)]

    def get_build_console_output(self, name: str, number: int) -> str:
        self.calls.append(("console", name, number))
        return self.console.get((name, number), "")

    def build_job(self, name: str) -> int:
        self.calls.append(("build", name))
        return 42

    def stop_build(self, name: str, number: int) -> None:
        self.calls.append(("stop", name, number))


def make_jenkins_server(**kwargs: Any) -> FakeServer:
    server = FakeServer()
    for key, value in kwargs.items():
        setattr(server, key, value)
    return server


def factory_for(server: FakeServer):
    """返回一个符合 ServerFactory 协议的工厂。"""

    def _factory(url: str, username: str, token: str) -> FakeServer:
        server.calls.append(("connect", url, username, token))
        return server

    return _factory


class _Message:
    def __init__(self, content: str) -> None:
        self.content = content


class _Choice:
    def __init__(self, content: str) -> None:
        self.message = _Message(content)


class _Response:
    def __init__(self, content: str) -> None:
        self.choices = [_Choice(content)]


class FakeCompletions:
    def __init__(self, contents: list[str]) -> None:
        self._contents = list(contents)
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> _Response:
        self.calls.append(kwargs)
        return _Response(self._contents.pop(0))


class FakeOpenAI:
    """只实现 chat.completions.create。"""

    def __init__(self, *contents: str) -> None:
        self.completions = FakeCompletions(list(contents))
        self.chat = SimpleNamespace(completions=self.completions)

    @property
    def calls(self) -> list[dict[str, Any]]:
        return self.completions.calls
