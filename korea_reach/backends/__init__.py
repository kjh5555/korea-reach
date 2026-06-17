# -*- coding: utf-8 -*-
"""Korea Reach 백엔드 — 채널이 콘텐츠를 가져오는 하위 수단.

기본은 Jina Reader(`utils/jina.py`)이고, 봇 차단으로 Jina가 막히는
사이트(에펨 등)를 위해 사용자 본인 브라우저 세션에 붙는 백엔드를 제공합니다.

  - cdp.py:     raw CDP로 사용자 Chrome에 직접 연결(검증된 경로)
  - browser.py: read_via_browser(raw CDP 우선, playwright 폴백)
"""

from .browser import (
    BrowserUnavailable,
    browser_available,
    read_via_browser,
)
from .cdp import (
    DEFAULT_CDP_URL,
    CDPUnavailable,
    cdp_available,
    cdp_eval,
    read_via_cdp,
)

__all__ = [
    "BrowserUnavailable",
    "browser_available",
    "read_via_browser",
    "CDPUnavailable",
    "cdp_available",
    "cdp_eval",
    "read_via_cdp",
    "DEFAULT_CDP_URL",
]
