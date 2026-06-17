# -*- coding: utf-8 -*-
"""네이버 블로그 — 블로그별 RSS + Jina Reader 본문 읽기.

네이버 블로그는 블로그 단위로 RSS를 제공합니다:
  https://rss.blog.naver.com/{블로그ID}.xml
개별 포스트 본문은 모바일 페이지(m.blog.naver.com)를 Jina Reader로 읽습니다.
"""

import re

from korea_reach.utils.jina import read_via_jina

from .base import Channel


class NaverBlogChannel(Channel):
    name = "naver_blog"
    description = "네이버 블로그"
    backends = ["RSS (rss.blog.naver.com)", "Jina Reader"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        return "blog.naver.com" in url.lower()

    def check(self, config=None):
        # RSS는 feedparser, 본문은 Jina Reader. feedparser 가용성에 묶임.
        try:
            import feedparser  # noqa: F401
        except ImportError:
            self.active_backend = "Jina Reader"
            return "warn", (
                "feedparser 미설치 → 본문은 Jina Reader로 읽기 가능, "
                "RSS 구독은 불가. 설치: pip install feedparser"
            )
        self.active_backend = self.backends[0]
        return "ok", "블로그 RSS 구독 + Jina Reader 본문 읽기 가능"

    @staticmethod
    def blog_id(url: str) -> str | None:
        """네이버 블로그 URL에서 블로그 ID를 추출합니다."""
        m = re.search(r"blog\.naver\.com/([A-Za-z0-9_-]+)", url)
        return m.group(1) if m else None

    @classmethod
    def rss_url(cls, url_or_id: str) -> str:
        """블로그 ID 또는 URL을 RSS 피드 URL로 변환합니다."""
        bid = cls.blog_id(url_or_id) or url_or_id
        return f"https://rss.blog.naver.com/{bid}.xml"

    def read(self, url: str) -> str:
        """모바일 포스트를 Jina Reader로 읽어 Markdown 전문을 반환합니다."""
        mobile = url.replace("blog.naver.com", "m.blog.naver.com")
        return read_via_jina(mobile)
