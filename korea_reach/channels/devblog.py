# -*- coding: utf-8 -*-
"""개발 블로그 — velog / 티스토리 / 브런치.

세 플랫폼 모두 RSS를 제공해 안정적으로 접근됩니다:
  - velog:    https://v2.velog.io/rss/@{유저}   (또는 GraphQL API)
  - 티스토리:  https://{블로그}.tistory.com/rss
  - 브런치:    https://brunch.co.kr/rss/@@{유저}
개별 글 본문은 Jina Reader로 읽습니다.
"""

import re

from .base import Channel


class DevBlogChannel(Channel):
    name = "devblog"
    description = "개발 블로그 (velog / 티스토리 / 브런치)"
    backends = ["RSS", "Jina Reader"]
    tier = 0

    _HOSTS = ("velog.io", "tistory.com", "brunch.co.kr")

    def can_handle(self, url: str) -> bool:
        u = url.lower()
        return any(h in u for h in self._HOSTS)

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
        return "ok", "velog/티스토리/브런치 RSS + Jina Reader 본문 읽기 가능"

    @staticmethod
    def rss_url(url: str) -> str | None:
        """플랫폼별 RSS 피드 URL을 추론합니다."""
        u = url.lower()
        if "velog.io" in u:
            m = re.search(r"velog\.io/@([^/\s]+)", url)
            return f"https://v2.velog.io/rss/@{m.group(1)}" if m else None
        if "tistory.com" in u:
            m = re.search(r"https?://([^/]+\.tistory\.com)", url)
            return f"https://{m.group(1)}/rss" if m else None
        if "brunch.co.kr" in u:
            m = re.search(r"brunch\.co\.kr/@+([^/\s]+)", url)
            return f"https://brunch.co.kr/rss/@@{m.group(1)}" if m else None
        return None
