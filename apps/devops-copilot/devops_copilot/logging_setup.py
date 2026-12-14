"""日志初始化（Streamlit 每次 rerun 都会重新执行脚本，因此需要幂等）。"""

from __future__ import annotations

import logging

_CONFIGURED = False
_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)-28s | %(message)s"


def configure_logging(level: str = "INFO") -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return

    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(_FORMAT))

    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.addHandler(handler)

    # 第三方库的噪声降一档
    for noisy in ("urllib3", "httpx", "openai", "jenkins"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True
