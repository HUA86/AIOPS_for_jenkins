"""对话渲染与消息处理。"""

from __future__ import annotations

import logging

import streamlit as st

from devops_copilot.exceptions import (
    InvalidRequestError,
    JenkinsConnectionError,
    JenkinsError,
    LLMError,
)
from devops_copilot.jenkins.service import JenkinsService
from devops_copilot.llm.client import DeepSeekClient
from devops_copilot.models import JenkinsCredentials, LLMConfig
from devops_copilot.orchestrator import DevOpsOrchestrator

logger = logging.getLogger(__name__)


def render_chat_history() -> None:
    for message in st.session_state.messages:
        if message["role"] == "user":
            with st.chat_message("您", avatar="🧑"):
                st.markdown(message["content"])
        else:
            with st.chat_message("助手", avatar="🤖"):
                st.markdown(message["content"])


def handle_user_message(
    user_input: str,
    credentials: JenkinsCredentials,
    llm_config: LLMConfig,
) -> None:
    """一条用户消息的完整处理流程。"""
    if not llm_config.api_key:
        st.error("请先在左侧配置面板填写 DeepSeek 大模型密钥")
        return

    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("助手", avatar="🤖"):
        with st.spinner("正在理解您的指令并调用 Jenkins..."):
            try:
                orchestrator = DevOpsOrchestrator(
                    JenkinsService(credentials), DeepSeekClient(llm_config)
                )
                history = [
                    {"role": message["role"], "content": message["content"]}
                    for message in st.session_state.messages[:-1]
                ]
                result = orchestrator.execute(user_input, history)

                st.session_state.last_intent = result.intent.to_dict()
                st.session_state.last_debug = {
                    "user_input": user_input,
                    **result.to_debug(),
                }
                st.markdown(result.reply)
                st.session_state.messages.append(
                    {"role": "assistant", "content": result.reply}
                )

            except JenkinsConnectionError as exc:
                _fail(st.error, f"🔌 **连接失败**：{exc}\n\n请检查服务地址、用户名和 API Token 是否正确。")
            except InvalidRequestError as exc:
                _fail(st.warning, f"⚠️ **参数有误**：{exc}")
            except LLMError as exc:
                _fail(
                    st.error,
                    f"🤖 **大模型调用失败**：{exc}\n\n请检查大模型密钥是否正确，以及网络是否正常。",
                )
            except JenkinsError as exc:
                _fail(st.error, f"🔧 **Jenkins 接口错误**：{exc}")
            except Exception as exc:
                logger.exception("处理用户消息失败")
                _fail(st.error, f"❌ **发生未知错误**：{exc}")


def _fail(renderer, message: str) -> None:
    renderer(message)
    st.session_state.messages.append({"role": "assistant", "content": message})
