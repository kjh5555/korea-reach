# -*- coding: utf-8 -*-
"""디시인사이드 — 모바일 페이지를 Jina Reader로 읽기 (베스트에포트).

RSS가 없어 모바일 페이지(m.dcinside.com)를 Jina Reader로 읽습니다.
갤러리 목록/개별 글 모두 가능하나, 사이트 차단에 따라 불안정할 수 있어
tier 2(베스트에포트)로 분류합니다.
"""

from korea_reach.utils.jina import read_via_jina

from .base import Channel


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
        return "ok", "모바일 페이지를 Jina Reader로 읽기 (차단 시 실패 가능)"

    def read(self, url: str) -> str:
        """디시 모바일 페이지를 Jina Reader로 읽어 Markdown을 반환합니다."""
        mobile = url.replace("//gall.dcinside.com", "//m.dcinside.com") \
                    .replace("//www.dcinside.com", "//m.dcinside.com")
        return read_via_jina(mobile)
