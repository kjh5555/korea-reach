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

    def read(self, url: str) -> str:
        """디시 페이지를 Jina Reader로 읽어 Markdown을 반환합니다.

        게시글 본문이 안티봇/JS 렌더링으로 비어 오면 DcinsideEmptyError를
        던져, 호출자가 빈 결과를 성공으로 오인하지 않게 합니다.
        """
        target = self.to_mobile_url(url)
        md = read_via_jina(target)
        # 게시글(view) 요청인데 응답이 비거나 404 안내면 명시적 실패 처리.
        if _VIEW_RE.search(url) or "/board/" in target:
            if "페이지를 찾을 수 없습니다" in md or len(md.strip()) < 200:
                raise DcinsideEmptyError(
                    f"디시 게시글 본문을 가져오지 못했습니다(안티봇/삭제 추정): {url}\n"
                    "검색 결과의 링크를 직접 열어 확인하세요."
                )
        return md
