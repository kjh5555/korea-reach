# -*- coding: utf-8 -*-
"""GitHub — gh CLI 사용 가능 여부 점검."""

from korea_reach.probe import probe_command

from .base import Channel


class GitHubChannel(Channel):
    name = "github"
    description = "GitHub 저장소와 코드"
    backends = ["gh CLI"]
    tier = 0

    def can_handle(self, url: str) -> bool:
        from urllib.parse import urlparse
        return "github.com" in urlparse(url).netloc.lower()

    def check(self, config=None):
        # gh auth status를 실제로 실행해 probe. 미로그인 시 rc!=0은 정상 업무 상태(warn).
        probe = probe_command("gh", ["auth", "status"], timeout=10, package="gh")
        if probe.status == "missing":
            self.active_backend = None
            return "warn", "gh CLI 미설치. 설치: https://cli.github.com"
        if probe.status == "broken":
            self.active_backend = None
            return "error", (
                "gh 명령은 있으나 실행 불가 — 설치 손상. 재설치로 해결:\n"
                "  brew reinstall gh\n"
                "또는 https://cli.github.com 에서 gh CLI 재설치"
            )
        if probe.status == "timeout":
            self.active_backend = "gh CLI"
            return "warn", "gh CLI 상태 점검 시간 초과. gh auth status 로 확인하세요"
        if probe.ok:
            self.active_backend = "gh CLI"
            return "ok", "완전 사용 가능 (읽기, 검색, Fork, Issue, PR 등)"
        # rc != 0: gh는 살아있으나 미인증 (gh auth status의 정상 업무 상태)
        self.active_backend = "gh CLI"
        return "warn", "gh CLI 설치됨, 미인증. gh auth login 으로 전체 기능 해제"
