"""DeepSeek 客户端：意图解析、结果整理、失败日志分析。"""

from __future__ import annotations

import json
import logging
from typing import Any, Sequence

from openai import OpenAI

from devops_copilot.constants import ACTION_LABELS, LOG_TRUNCATE_CHARS
from devops_copilot.exceptions import IntentParseError, LLMError
from devops_copilot.llm.prompts import (
    FAILURE_ANALYSIS_TEMPLATE,
    INTENT_SYSTEM_PROMPT,
    RESPONSE_SYSTEM_PROMPT,
)
from devops_copilot.models import IntentResult, LLMConfig
from devops_copilot.utils import extract_json, truncate_log

logger = logging.getLogger(__name__)


class DeepSeekClient:
    """封装 DeepSeek Chat Completions（思考模式 + reasoning_effort）。"""

    def __init__(self, config: LLMConfig, client: Any | None = None) -> None:
        if not config.api_key:
            raise LLMError("DeepSeek 大模型密钥未配置")
        self.config = config
        self._client = client or OpenAI(api_key=config.api_key, base_url=config.base_url)

    # ---- 底层调用 ----
    def chat(
        self,
        messages: Sequence[dict[str, str]],
        system_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        full_messages = [{"role": "system", "content": system_prompt}, *messages]
        try:
            response = self._client.chat.completions.create(
                model=self.config.model,
                messages=full_messages,
                temperature=temperature,
                stream=False,
                reasoning_effort=self.config.reasoning_effort,
                extra_body={"thinking": {"type": "enabled"}},
            )
        except Exception as exc:  # 网络、鉴权、限流等
            raise LLMError(f"DeepSeek API 调用失败: {exc}") from exc

        content = response.choices[0].message.content
        if not content:
            raise LLMError("DeepSeek 返回空内容")
        return content.strip()

    # ---- 业务能力 ----
    def parse_intent(
        self, user_input: str, history: Sequence[dict[str, str]]
    ) -> IntentResult:
        messages = [*history, {"role": "user", "content": user_input}]
        raw = self.chat(messages, INTENT_SYSTEM_PROMPT, temperature=0.1)
        try:
            intent = IntentResult.from_dict(extract_json(raw))
        except IntentParseError as exc:
            raise IntentParseError(f"意图解析失败：{exc}") from exc

        if intent.action != "chat":
            logger.info("意图识别：%s -> %s", user_input, intent.action)
        return intent

    def format_response(self, user_input: str, raw_data: Any, action: str) -> str:
        payload = json.dumps(raw_data, ensure_ascii=False, indent=2, default=str)
        user_msg = (
            f"用户原始问题: {user_input}\n"
            f"执行操作: {ACTION_LABELS.get(action, action)}\n"
            f"Jenkins 返回数据:\n```json\n{payload}\n```\n"
            f"请用中文整理成友好回复，构建状态请翻译成中文。"
        )
        return self.chat([{"role": "user", "content": user_msg}], RESPONSE_SYSTEM_PROMPT)

    def analyze_failure_log(self, job_name: str, build_number: int, log: str) -> str:
        prompt = FAILURE_ANALYSIS_TEMPLATE.format(
            job_name=job_name,
            build_number=build_number,
            log=truncate_log(log, LOG_TRUNCATE_CHARS),
        )
        return self.chat(
            [{"role": "user", "content": prompt}],
            RESPONSE_SYSTEM_PROMPT,
            temperature=0.2,
        )
