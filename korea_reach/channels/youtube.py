# -*- coding: utf-8 -*-
"""YouTube — yt-dlp 사용 가능 여부 점검 (한국 채널 자막/검색)."""

from korea_reach.probe import probe_command

from .base import Channel


class YouTubeChannel(Channel):
    name = "youtube"
    description = "YouTube 영상과 자막"
    backends = ["yt-dlp"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        u = url.lower()
        return "youtube.com" in u or "youtu.be" in u

    def check(self, config=None):
        probe = probe_command("yt-dlp", ["--version"], timeout=10, package="yt-dlp")
        if probe.status == "missing":
            self.active_backend = None
            return "off", "yt-dlp 미설치. 설치: pip install yt-dlp"
        if probe.status == "broken":
            self.active_backend = None
            return "error", (
                "yt-dlp 명령은 있으나 실행 불가. 재설치:\n"
                "  pip install --force-reinstall yt-dlp"
            )
        if not probe.ok:
            self.active_backend = None
            return "error", f"yt-dlp 실행 이상: {probe.hint or probe.output or probe.status}"
        self.active_backend = self.backends[0]
        return "ok", "자막 추출 / 영상 검색 가능 (yt-dlp)"
