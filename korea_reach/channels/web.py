# -*- coding: utf-8 -*-
"""Web — Jina Reader로 임의의 웹페이지 읽기. 항상 사용 가능."""

from korea_reach.utils.jina import read_via_jina

from .base import Channel


class WebChannel(Channel):
    name = "web"
    description = "임의의 웹페이지"
    backends = ["Jina Reader"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        return True  # 폴백 — 모든 URL 처리

    def check(self, config=None):
        # 항상 사용 가능한 폴백 채널: 로컬 명령 없음, 네트워크 probe도 하지 않음
        # (doctor에 이미 네트워크 치는 채널이 여럿) — 무비용 유지.
        self.active_backend = self.backends[0]
        return "ok", "Jina Reader로 임의 웹페이지 읽기 (curl https://r.jina.ai/URL)"

    def read(self, url: str) -> str:
        """Jina Reader로 웹페이지를 읽어 Markdown 전문을 반환합니다."""
        return read_via_jina(url)
