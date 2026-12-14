from __future__ import annotations

import pytest

from devops_copilot.exceptions import IntentParseError
from devops_copilot.utils import (
    build_result_emoji,
    extract_json,
    format_duration,
    truncate_log,
)


@pytest.mark.parametrize(
    "text",
    [
        '{"action": "list_jobs"}',
        '```json\n{"action": "list_jobs"}\n```',
        '```\n{"action": "list_jobs"}\n```',
        '好的，结果如下：\n{"action": "list_jobs"}\n以上就是解析结果。',
    ],
)
def test_extract_json_variants(text: str) -> None:
    assert extract_json(text) == {"action": "list_jobs"}


def test_extract_json_rejects_garbage() -> None:
    with pytest.raises(IntentParseError):
        extract_json("完全不是 JSON")


def test_truncate_log_keeps_short_log() -> None:
    assert truncate_log("abc", 10) == "abc"


def test_truncate_log_keeps_head_and_tail() -> None:
    log = "A" * 500 + "B" * 500
    result = truncate_log(log, 200)
    assert result.startswith("A" * 100)
    assert result.endswith("B" * 100)
    assert "日志已截断" in result


@pytest.mark.parametrize(
    ("milliseconds", "expected"),
    [
        (None, "未知"),
        (0, "未知"),
        (45_000, "45 秒"),
        (125_000, "2 分 5 秒"),
        (3_725_000, "1 小时 2 分 5 秒"),
    ],
)
def test_format_duration(milliseconds, expected: str) -> None:
    assert format_duration(milliseconds) == expected


def test_build_result_emoji() -> None:
    assert build_result_emoji("SUCCESS") == "✅"
    assert build_result_emoji("WHATEVER") == "❓"
