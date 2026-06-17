# -*- coding: utf-8 -*-
"""
채널 베이스 클래스 — 플랫폼 가용성 점검.

각 채널은 하나의 플랫폼(네이버 검색, 유튜브, 디시인사이드 등)을 나타내며
다음을 제공합니다:
  - can_handle(url) → 이 URL이 이 플랫폼에 속하는가?
  - check(config) → 상위 도구가 설치/설정되어 있는가?

설치 이후 에이전트는 상위 도구를 직접 호출합니다.

백엔드 라우팅 규칙:
  - `backends`는 순서가 있는 후보 목록입니다: backends[0]이 선호 백엔드,
    나머지는 폴백입니다. 플랫폼의 "백엔드 전환"이란 이 목록을 재정렬하는 것
    (혹은 사용자 오버라이드)이지 코드를 다시 쓰는 게 아닙니다.
  - check()는 지금 실제로 채널을 서비스하는 백엔드를 `self.active_backend`에
    설정해야 합니다(사용 가능한 게 없으면 None). shutil.which()만으로는
    health 증명이 안 됩니다 — 깨진 venv shim도 which()는 통과하지만 실행은
    못 합니다(korea_reach.probe 참고). 채널은 백엔드를 active로 선언하기 전에
    가벼운 명령을 실제로 실행해 봐야 합니다.
  - 사용자는 설정 키 `<channel>_backend`(또는 환경변수 `<CHANNEL>_BACKEND`)로
    백엔드를 강제할 수 있습니다; ordered_backends()가 이를 적용합니다.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Tuple


class Channel(ABC):
    """모든 채널의 베이스 클래스."""

    name: str = ""                    # 예: "naver_search"
    description: str = ""             # 예: "네이버 통합검색"
    backends: List[str] = []          # 순서 있는 후보 — backends[0] = 선호
    tier: int = 0                     # 0=설치 즉시, 1=무료 키/로그인 필요, 2=스크래핑/베스트에포트

    #: 현재 이 채널을 서비스하는 백엔드; check()가 설정, None = 사용 불가.
    active_backend: Optional[str] = None

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """이 채널이 이 URL을 처리할 수 있는지 확인합니다."""
        ...

    def ordered_backends(self, config=None) -> List[str]:
        """사용자 오버라이드를 반영한 probe 순서의 후보 백엔드.

        설정 키 `<channel>_backend`(환경변수 `<CHANNEL>_BACKEND`)는 지정한
        백엔드를 목록 맨 앞으로 옮깁니다; 알 수 없는 값은 무시되어 오래된
        오버라이드가 동작하는 백엔드를 가리는 일이 없습니다.
        """
        candidates = list(self.backends)
        override = config.get(f"{self.name}_backend") if config else None
        if override:
            for i, b in enumerate(candidates):
                if b == override or b.startswith(override):
                    candidates.insert(0, candidates.pop(i))
                    break
        return candidates

    def check(self, config=None) -> Tuple[str, str]:
        """
        이 채널의 상위 도구가 사용 가능한지 확인합니다.
        (status, message)를 반환하며 status는 'ok'/'warn'/'off'/'error'.

        외부 백엔드를 쓰는 서브클래스는 실제로 probe하고
        (korea_reach.probe.probe_command 참고) self.active_backend를
        설정해야 합니다.
        """
        self.active_backend = self.backends[0] if self.backends else "내장"
        return "ok", f"{'、'.join(self.backends) if self.backends else '내장'}"
