# -*- coding: utf-8 -*-
"""한국 커뮤니티 묶음 — 더쿠 / 에펨코리아 / 인벤 / 뽐뿌 (베스트에포트).

전용 API가 없어 Jina Reader로 페이지 본문을 읽습니다. 사이트별 봇 차단
강도가 달라 tier 2(베스트에포트)로 분류합니다.

검색 지원 현황(실측 기준):
  - 뽐뿌: 통합검색 서버 렌더링 → search() 지원 ✅
  - 에펨코리아 / 더쿠 / 인벤: 검색 결과가 JS 렌더링/봇 차단되어
    Jina로는 빈 결과 → search() 미지원(명확한 에러로 안내)
"""

import re

from korea_reach.utils.jina import looks_blocked, read_via_jina

from .base import Channel

#: 도메인 → 사람이 읽는 이름
_SITES = {
    "theqoo.net": "더쿠",
    "fmkorea.com": "에펨코리아",
    "inven.co.kr": "인벤",
    "ppomppu.co.kr": "뽐뿌",
}

#: 검색 가능한 사이트 → 검색 URL 빌더(서버 렌더링 확인됨)
_SEARCHABLE = {
    "ppomppu": lambda q: f"https://www.ppomppu.co.kr/search_bbs.php?search_type=sub_memo&keyword={q}",
}

#: 검색이 차단/JS 렌더링이라 지원하지 않는 사이트
_SEARCH_BLOCKED = {"theqoo": "더쿠", "fmkorea": "에펨코리아", "inven": "인벤"}

#: 뽐뿌 검색 결과에서 게시글 링크를 뽑는 패턴.
_PPOMPPU_RE = re.compile(
    r"\[([^\]]+)\]\((https://www\.ppomppu\.co\.kr/zboard/view\.php\?id=([a-z0-9_]+)&no=(\d+))"
)


class CommunitySearchUnsupported(RuntimeError):
    """검색이 차단/미지원인 커뮤니티에 search()를 호출했을 때."""


class CommunityChannel(Channel):
    name = "community"
    description = "한국 커뮤니티 (더쿠·에펨·인벤·뽐뿌, 베스트에포트)"
    backends = ["Jina Reader"]
    tier = 2

    def can_handle(self, url: str) -> bool:
        u = url.lower()
        return any(domain in u for domain in _SITES)

    def check(self, config=None):
        self.active_backend = self.backends[0]
        return "ok", "읽기: 4사이트 / 검색: 뽐뿌만 지원 (Jina, 차단 시 실패 가능)"

    def read(self, url: str, backend: str = "auto", cdp_url: str = None) -> str:
        """커뮤니티 페이지를 읽어 텍스트를 반환합니다.

        backend:
          "jina"    — Jina Reader만 사용
          "browser" — 사용자 Chrome(CDP)만 사용 (에펨·더쿠 등 차단 사이트용)
          "auto"    — Jina 먼저, 차단으로 보이고 브라우저가 가능하면 에스컬레이션
        """
        if backend == "browser":
            from korea_reach.backends import read_via_browser
            return read_via_browser(url, cdp_url=cdp_url)

        md = read_via_jina(url)
        if backend == "auto" and looks_blocked(md):
            from korea_reach.backends import browser_available, read_via_browser
            if browser_available():
                return read_via_browser(url, cdp_url=cdp_url)
        return md

    @staticmethod
    def search_url(query: str, site: str = "ppomppu") -> str:
        """검색 가능한 사이트의 검색 URL을 만듭니다."""
        if site in _SEARCH_BLOCKED:
            raise CommunitySearchUnsupported(
                f"{_SEARCH_BLOCKED[site]} 검색은 JS 렌더링/봇 차단으로 지원하지 않습니다. "
                "뽐뿌(ppomppu) 검색 또는 네이버 검색을 이용하세요."
            )
        builder = _SEARCHABLE.get(site)
        if not builder:
            raise ValueError(f"알 수 없는 사이트: {site} (검색 가능: {', '.join(_SEARCHABLE)})")
        return builder(query)

    def search(self, query: str, site: str = "ppomppu", limit: int = 20) -> list[dict]:
        """커뮤니티를 검색해 [{title, url, board}] 목록을 반환합니다.

        현재 뽐뿌만 지원합니다. 차단 사이트는 CommunitySearchUnsupported.
        """
        url = self.search_url(query, site=site)  # 차단 사이트면 여기서 예외
        md = read_via_jina(url)
        results, seen = [], set()
        for m in _PPOMPPU_RE.finditer(md):
            title = re.sub(r"\*\*|\\", "", m.group(1)).strip()
            href = m.group(2)
            board = m.group(3)
            if not title or href in seen:
                continue
            seen.add(href)
            results.append({"title": title, "url": href, "board": board})
            if len(results) >= limit:
                break
        return results
