# -*- coding: utf-8 -*-
"""
Korea Reach — 설치 / 진단 / 설정 도구.

Korea Reach는 AI 에이전트가 한국 플랫폼의 상위 도구(yt-dlp, gh CLI,
네이버 검색 API, Jina Reader 등)를 설치·설정하도록 돕습니다. 설치 이후
에이전트는 상위 도구를 직접 호출합니다 — 래퍼 레이어는 없습니다.

사용 예:
    from korea_reach.doctor import check_all, format_report
    from korea_reach.config import Config

    config = Config()
    results = check_all(config)
    print(format_report(results))
"""

from typing import Dict, Optional

from korea_reach.config import Config


class KoreaReach:
    """AI 에이전트에게 한국 인터넷을 읽는 눈을 달아줍니다.

    이 클래스는 health-check 기능을 제공합니다.
    읽기/검색은 상위 도구를 직접 사용하세요 (SKILL.md 참고).
    """

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()

    def doctor(self) -> Dict[str, dict]:
        """모든 채널의 가용성을 점검합니다."""
        from korea_reach.doctor import check_all
        return check_all(self.config)

    def doctor_report(self) -> str:
        """포맷팅된 health 리포트를 반환합니다."""
        from korea_reach.doctor import check_all, format_report
        return format_report(check_all(self.config))
