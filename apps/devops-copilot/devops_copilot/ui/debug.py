"""调试面板：意图识别结果 + Jenkins 原始返回。"""

from __future__ import annotations

from typing import Any, Mapping

import streamlit as st

from devops_copilot.constants import ACTION_LABELS


def format_intent_for_display(intent: Mapping[str, Any]) -> dict[str, Any]:
    action = intent.get("action", "")
    return {
        "操作类型": ACTION_LABELS.get(action, action),
        "任务名称": intent.get("job_name") or "（未指定）",
        "构建编号": intent.get("build_number") or "（未指定）",
        "返回条数": intent.get("limit") or "（默认）",
        "识别说明": intent.get("reason") or "",
    }


def render_debug_panel() -> None:
    if not (st.session_state.last_intent or st.session_state.last_debug):
        return

    with st.expander("🔍 调试信息（意图识别与接口原始数据）", expanded=False):
        if st.session_state.last_intent:
            st.markdown("**意图识别结果：**")
            st.json(format_intent_for_display(st.session_state.last_intent))

        if st.session_state.last_debug:
            raw = st.session_state.last_debug.get("jenkins_result")
            if raw is not None:
                st.markdown("**Jenkins 接口返回：**")
                display = raw
                if isinstance(display, dict) and "log" in display:
                    display = {
                        **display,
                        "log": f"[日志共 {len(display['log'])} 字符，此处已省略]",
                    }
                st.json(display)
