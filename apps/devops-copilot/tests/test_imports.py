"""导入冒烟测试：确保每个模块都能被正常导入（抓语法/循环导入问题）。"""

from __future__ import annotations

import importlib

import pytest

MODULES = [
    "devops_copilot",
    "devops_copilot.config",
    "devops_copilot.constants",
    "devops_copilot.exceptions",
    "devops_copilot.logging_setup",
    "devops_copilot.models",
    "devops_copilot.utils",
    "devops_copilot.llm",
    "devops_copilot.llm.client",
    "devops_copilot.llm.prompts",
    "devops_copilot.jenkins",
    "devops_copilot.jenkins.service",
    "devops_copilot.orchestrator",
    "devops_copilot.ui",
    "devops_copilot.ui.chat",
    "devops_copilot.ui.debug",
    "devops_copilot.ui.sidebar",
    "devops_copilot.ui.state",
]


@pytest.mark.parametrize("module_name", MODULES)
def test_module_imports(module_name: str) -> None:
    assert importlib.import_module(module_name) is not None


def test_configure_logging_is_idempotent() -> None:
    from devops_copilot.logging_setup import configure_logging

    configure_logging("DEBUG")
    configure_logging("DEBUG")
