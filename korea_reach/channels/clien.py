# -*- coding: utf-8 -*-
"""클리앙 — 국내 커뮤니티 중 RSS가 가장 잘 열려 있는 곳.

전체글 RSS: https://feeds.feedburner.com/clien  (또는 게시판별 RSS)
개별 글 본문은 Jina Reader로 읽습니다.
"""

from .base import Channel


class ClienChannel(Channel):
    name = "clien"
    description = "클리앙 (커뮤니티)"
    backends = ["RSS", "Jina Reader"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        return "clien.net" in url.lower()

    def check(self, config=None):
        try:
            import feedparser  # noqa: F401
        except ImportError:
            self.active_backend = "Jina Reader"
            return "warn", (
                "feedparser 미설치 → 본문은 Jina Reader로 읽기 가능, "
                "RSS 구독은 불가. 설치: pip install feedparser"
            )
        self.active_backend = self.backends[0]
        return "ok", "클리앙 RSS 구독 + Jina Reader 본문 읽기 가능"
