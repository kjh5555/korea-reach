# -*- coding: utf-8 -*-
"""한국 커뮤니티 묶음 — 더쿠 / 에펨코리아 / 인벤 / 뽐뿌 (베스트에포트).

전용 API가 없어 Jina Reader로 페이지 본문을 읽습니다. 사이트별 봇 차단
강도가 달라 불안정할 수 있어 tier 2(베스트에포트)로 분류합니다.
"""

from korea_reach.utils.jina import read_via_jina

from .base import Channel

#: 도메인 → 사람이 읽는 이름
_SITES = {
    "theqoo.net": "더쿠",
    "fmkorea.com": "에펨코리아",
    "inven.co.kr": "인벤",
    "ppomppu.co.kr": "뽐뿌",
}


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
        return "ok", "더쿠·에펨·인벤·뽐뿌를 Jina Reader로 읽기 (차단 시 실패 가능)"

    def read(self, url: str) -> str:
        """커뮤니티 페이지를 Jina Reader로 읽어 Markdown을 반환합니다."""
        return read_via_jina(url)
