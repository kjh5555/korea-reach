# -*- coding: utf-8 -*-
"""RSS — feedparser 사용 가능 여부 점검 (범용 RSS/Atom 구독원)."""

from .base import Channel


class RSSChannel(Channel):
    name = "rss"
    description = "RSS/Atom 구독원"
    backends = ["feedparser"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        return any(x in url.lower() for x in ["/feed", "/rss", ".xml", "atom"])

    def check(self, config=None):
        try:
            import feedparser  # noqa: F401
        except ImportError:
            self.active_backend = None
            return "off", "feedparser 미설치. 설치: pip install feedparser"
        except Exception as e:
            self.active_backend = None
            return "error", f"feedparser 임포트 실패: {e}\n수정: pip install --force-reinstall feedparser"
        self.active_backend = self.backends[0]
        return "ok", "RSS/Atom 피드 읽기 가능"
