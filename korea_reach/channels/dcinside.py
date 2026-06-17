# -*- coding: utf-8 -*-
"""디시인사이드 — 검색/페이지를 Jina Reader로 읽기 (베스트에포트).

RSS가 없어 페이지를 Jina Reader로 읽습니다.
  - 통합검색(search.dcinside.com)은 서버 렌더링이라 결과 목록을 잘 가져옵니다.
  - 개별 게시글 페이지는 JS 렌더링 + 안티봇이라 본문이 비어 올 수 있습니다.
따라서 tier 2(베스트에포트)로 분류합니다.

디시 URL 형식 참고:
  데스크톱 일반:   https://gall.dcinside.com/board/view/?id=ID&no=NO
  데스크톱 마이너: https://gall.dcinside.com/mgallery/board/view/?id=ID&no=NO
  모바일(통일):    https://m.dcinside.com/board/ID/NO
"""

import re
import urllib.parse

from korea_reach.utils.jina import read_via_jina

from .base import Channel

#: 데스크톱 게시글 보기 URL에서 갤러리 ID와 글 번호를 뽑는 패턴.
_VIEW_RE = re.compile(r"dcinside\.com/(?:[a-z]+/)?board/view/?\?", re.I)


class DcinsideEmptyError(RuntimeError):
    """게시글 페이지가 비어/차단되어 본문을 가져오지 못했을 때."""


class DcinsideChannel(Channel):
    name = "dcinside"
    description = "디시인사이드 (커뮤니티, 베스트에포트)"
    backends = ["Jina Reader"]
    tier = 2

    def can_handle(self, url: str) -> bool:
        return "dcinside.com" in url.lower()

    def check(self, config=None):
        # Jina Reader 기반이라 로컬 의존성 없음. 항상 시도 가능하나 차단 가능성 있음.
        self.active_backend = self.backends[0]
        return "ok", "검색은 안정적, 개별 글 본문은 차단 시 실패 가능 (베스트에포트)"

    @staticmethod
    def to_mobile_url(url: str) -> str:
        """데스크톱 게시글 보기 URL을 모바일 형식으로 변환합니다.

        gall.dcinside.com/[mgallery|mini/]board/view/?id=ID&no=NO
            → m.dcinside.com/board/ID/NO
        변환 대상이 아니면(이미 모바일이거나 검색/목록 URL) 원본을 그대로 둡니다.
        """
        if "m.dcinside.com" in url:
            return url
        if not _VIEW_RE.search(url):
            return url  # 검색/목록/기타 — 손대지 않음
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        gid = (q.get("id") or [None])[0]
        no = (q.get("no") or [None])[0]
        if gid and no:
            return f"https://m.dcinside.com/board/{gid}/{no}"
        return url

    @staticmethod
    def search_url(query: str, posts_only: bool = True) -> str:
        """디시 통합검색 URL을 만듭니다.

        posts_only=True → 게시글 검색(post), False → 통합검색(combine).
        한글 인코딩은 read_via_jina(build_jina_url)에서 처리합니다.
        """
        kind = "post" if posts_only else "combine"
        return f"https://search.dcinside.com/{kind}/q/{query}"

    def search(self, query: str, limit: int = 20) -> list[dict]:
        """디시 게시글 검색 결과를 [{title, url, gallery}]로 반환합니다.

        게시글 검색(post) 페이지를 Jina로 읽고 글 보기 링크를 파싱합니다.
        """
        md = read_via_jina(self.search_url(query, posts_only=True))
        pairs = re.findall(
            r"\[([^\]]+)\]\((https?://(?:gall|m)\.dcinside\.com/[^)]*(?:view|no=)[^)\s]*)",
            md,
        )
        results, seen = [], set()
        for title, url in pairs:
            t = re.sub(r"\*\*|\\", "", title).strip()
            url = url.split("#")[0]
            if len(t) < 3 or url in seen:
                continue
            seen.add(url)
            g = re.search(r"[?&]id=([a-zA-Z0-9_]+)", url)
            results.append({"title": t, "url": url, "gallery": g.group(1) if g else None})
            if len(results) >= limit:
                break
        return results

    def read(self, url: str, backend: str = "auto", cdp_url: str = None) -> str:
        """디시 페이지를 읽어 텍스트를 반환합니다.

        backend:
          "jina"    — Jina Reader만 사용
          "browser" — 사용자 Chrome(CDP)만 사용
          "auto"    — Jina 먼저, 본문이 비면 브라우저가 가능할 때 에스컬레이션;
                      그래도 안 되면 DcinsideEmptyError.
        """
        if backend == "browser":
            from korea_reach.backends import read_via_browser
            # 데스크톱 URL이 JS 렌더링이라 모바일 형식이 가벼움.
            return read_via_browser(self.to_mobile_url(url), cdp_url=cdp_url)

        target = self.to_mobile_url(url)
        md = read_via_jina(target)
        is_view = _VIEW_RE.search(url) or "/board/" in target
        if is_view and ("페이지를 찾을 수 없습니다" in md or len(md.strip()) < 200):
            # auto: 사용자 브라우저로 한 번 더 시도
            if backend == "auto":
                from korea_reach.backends import browser_available, read_via_browser
                if browser_available():
                    return read_via_browser(target, cdp_url=cdp_url)
            raise DcinsideEmptyError(
                f"디시 게시글 본문을 가져오지 못했습니다(안티봇/삭제 추정): {url}\n"
                "사용자 Chrome 연동(backend='browser') 또는 링크 직접 열기를 시도하세요."
            )
        return md
