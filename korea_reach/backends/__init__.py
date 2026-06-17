# -*- coding: utf-8 -*-
"""Korea Reach 백엔드 — 채널이 콘텐츠를 가져오는 하위 수단.

기본은 Jina Reader(`utils/jina.py`)이고, 봇 차단으로 Jina가 막히는
사이트(에펨·더쿠 등)를 위해 사용자 본인 브라우저 세션에 붙는
browser 백엔드를 선택적으로 제공합니다.
"""

from .browser import (
    BrowserUnavailable,
    browser_available,
    read_via_browser,
)

__all__ = ["BrowserUnavailable", "browser_available", "read_via_browser"]
