"""Streamlit 会话状态初始化。"""

from __future__ import annotations

import streamlit as st

from devops_copilot.config import AppConfig


def init_session_state(config: AppConfig) -> None:
    """把配置里的默认值灌进 session_state（只在首次进入时生效）。"""
    defaults = {
        "messages": [],
        "last_intent": None,
        "last_debug": None,
        "jenkins_connected": False,
        "jenkins_url": config.jenkins_url,
        "jenkins_user": config.jenkins_username,
        "jenkins_token": config.jenkins_token,
        "jenkins_test_ok": None,
        "jenkins_test_msg": "",
        "deepseek_key": config.llm_api_key,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)
