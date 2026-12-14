"""纯函数工具：JSON 抽取、日志截断、时长格式化。"""

from __future__ import annotations

import json
import re
from typing import Any, Optional

from devops_copilot.constants import BUILD_RESULT_EMOJI
from devops_copilot.exceptions import IntentParseError

_CODE_BLOCK = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)
_BRACE_BLOCK = re.compile(r"\{[\s\S]*\}")


def extract_json(text: str) -> dict[str, Any]:
    """从大模型回复中抽取 JSON 对象。

    兼容三种情况：纯 JSON、```json 代码块、夹在说明文字中间。
    """
    text = (text or "").strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        return parsed

    code_block = _CODE_BLOCK.search(text)
    if code_block:
        try:
            parsed = json.loads(code_block.group(1).strip())
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, dict):
            return parsed

    brace_match = _BRACE_BLOCK.search(text)
    if brace_match:
        try:
            parsed = json.loads(brace_match.group(0))
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, dict):
            return parsed

    raise IntentParseError(f"无法从大模型回复中解析 JSON：{text[:200]}")


def truncate_log(log: str, max_chars: int = 12_000) -> str:
    """超长日志保留头尾，中间标注省略量。"""
    if len(log) <= max_chars:
        return log
    half = max_chars // 2
    omitted = len(log) - max_chars
    return f"{log[:half]}\n\n... [日志已截断，省略 {omitted} 字符] ...\n\n{log[-half:]}"


def format_duration(milliseconds: Optional[int]) -> str:
    """毫秒转成中文可读时长。"""
    if not milliseconds:
        return "未知"
    seconds = milliseconds // 1000
    if seconds < 60:
        return f"{seconds} 秒"
    minutes, secs = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes} 分 {secs} 秒"
    hours, mins = divmod(minutes, 60)
    return f"{hours} 小时 {mins} 分 {secs} 秒"


def build_result_emoji(result: str) -> str:
    return BUILD_RESULT_EMOJI.get(result, "❓")
