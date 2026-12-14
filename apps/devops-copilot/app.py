#!/usr/bin/env python3
"""对话式 DevOps 运维平台 —— Streamlit 入口。

启动：
    streamlit run app.py
    streamlit run app.py --server.headless=true   # 跳过首次运行的邮箱引导
"""

from __future__ import annotations

import streamlit as st

from devops_copilot.config import AppConfig
from devops_copilot.logging_setup import configure_logging
from devops_copilot.ui.chat import handle_user_message, render_chat_history
from devops_copilot.ui.debug import render_debug_panel
from devops_copilot.ui.sidebar import render_sidebar
from devops_copilot.ui.state import init_session_state

EXAMPLE_PROMPTS = (
    "帮我列出所有 jenkins 任务，一共有多少个",
    "启动 jenkins-demo 这个任务",
    "查看 jenkins-demo 最新一次构建状态",
    "查看 jenkins-demo 的构建历史",
    "停止正在运行的 jenkins-demo 流水线",
    "获取 Jenkins 异常告警信息",
    "把 jenkins-demo 最新构建日志拿出来，分析失败原因给出运维排障建议",
)


def main() -> None:
    config = AppConfig.from_env()
    configure_logging(config.log_level)

    st.set_page_config(
        page_title="DevOps 运维助手",
        page_icon="🚀",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    init_session_state(config)

    st.title("🚀 对话式 DevOps 运维平台")
    st.caption("DeepSeek 大模型 + Jenkins 流水线 | 用自然语言管理构建任务")

    credentials, llm_config = render_sidebar(config)

    _render_status(credentials, llm_config)
    st.divider()
    _render_examples()

    render_chat_history()

    user_input = st.chat_input("请输入运维指令，例如：列出所有 Jenkins 任务...")
    if user_input:
        handle_user_message(user_input, credentials, llm_config)
        st.rerun()

    render_debug_panel()


def _render_status(credentials, llm_config) -> None:
    left, right = st.columns(2)
    with left:
        if st.session_state.jenkins_connected:
            st.success(f"Jenkins：已连接 — {st.session_state.jenkins_test_msg}")
        elif st.session_state.jenkins_test_ok is False:
            st.error(f"Jenkins：连接失败 — {st.session_state.jenkins_test_msg}")
        else:
            st.info("Jenkins：未测试（请在左侧填写用户名和 Token，点击「测试 Jenkins 连接」）")
    with right:
        if llm_config.api_key:
            st.success("DeepSeek 大模型：密钥已填写")
        else:
            st.warning("DeepSeek 大模型：请先填写密钥")


def _render_examples() -> None:
    with st.expander("💡 您可以这样提问", expanded=False):
        for prompt in EXAMPLE_PROMPTS:
            st.code(prompt, language=None)


if __name__ == "__main__":
    main()
