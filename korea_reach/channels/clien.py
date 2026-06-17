# -*- coding: utf-8 -*-
"""클리앙 — 국내 커뮤니티 중 RSS와 검색이 가장 잘 열려 있는 곳.

  - RSS: 전체글/게시판별 피드 구독
  - 검색: 통합검색이 서버 렌더링이라 결과 목록을 안정적으로 가져옵니다.
  - 개별 글 본문은 Jina Reader로 읽습니다.
"""

import re

from korea_reach.utils.jina import read_via_jina

from .base import Channel

#: 검색 결과 markdown에서 게시글 링크를 뽑는 패턴.
#: 예: https://www.clien.net/service/board/sold/19210556?... → board=sold, id=19210556
_POST_RE = re.compile(
    r"\[([^\]]+)\]\((https://www\.clien\.net/service/board/([a-z0-9_]+)/(\d+))"
)


class ClienChannel(Channel):
    name = "clien"
    description = "클리앙 (커뮤니티, 검색 가능)"
    backends = ["RSS + 검색", "Jina Reader"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        return "clien.net" in url.lower()

    def check(self, config=None):
        try:
            import feedparser  # noqa: F401
        except ImportError:
            self.active_backend = "Jina Reader"
            return "warn", (
                "feedparser 미설치 → 검색·본문은 Jina Reader로 가능, "
                "RSS 구독은 불가. 설치: pip install feedparser"
            )
        self.active_backend = self.backends[0]
        return "ok", "RSS 구독 + 통합검색 + 본문 읽기 가능"

    @staticmethod
    def search_url(query: str) -> str:
        """클리앙 통합검색 URL을 만듭니다(한글 인코딩은 read 시 처리)."""
        return f"https://www.clien.net/service/search?q={query}&sort=recency&isBoard=false"

    def search(self, query: str, limit: int = 20) -> list[dict]:
        """클리앙을 검색해 [{title, url, board}] 목록을 반환합니다.

        통합검색 페이지를 Jina Reader로 읽고 게시글 링크를 파싱합니다.
        """
        md = read_via_jina(self.search_url(query))
        results, seen = [], set()
        for m in _POST_RE.finditer(md):
            title = re.sub(r"\*\*|\\", "", m.group(1)).strip()
            url = m.group(2)
            board = m.group(3)
            if not title or len(title) < 2 or url in seen:
                continue
            seen.add(url)
            results.append({"title": title, "url": url, "board": board})
            if len(results) >= limit:
                break
        return results
