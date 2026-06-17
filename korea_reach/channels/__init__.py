# -*- coding: utf-8 -*-
"""채널 레지스트리 — doctor 점검을 위해 지원 플랫폼을 모두 나열합니다."""

from typing import List, Optional

from .base import Channel
from .clien import ClienChannel
from .community import CommunityChannel
from .dcinside import DcinsideChannel
from .devblog import DevBlogChannel
from .fmkorea import FmkoreaChannel
from .github import GitHubChannel
from .naver_blog import NaverBlogChannel
from .naver_search import NaverSearchChannel
from .rss import RSSChannel

# 모든 채널 임포트
from .web import WebChannel
from .youtube import YouTubeChannel

ALL_CHANNELS: List[Channel] = [
    # Tier 0 — 설치 즉시 사용
    GitHubChannel(),
    YouTubeChannel(),
    NaverBlogChannel(),
    DevBlogChannel(),
    ClienChannel(),
    RSSChannel(),
    WebChannel(),
    # Tier 1 — 무료 키 필요
    NaverSearchChannel(),
    # Tier 2 — 스크래핑 / 베스트에포트
    DcinsideChannel(),
    CommunityChannel(),
    FmkoreaChannel(),
]


def get_channel(name: str) -> Optional[Channel]:
    """이름으로 채널을 가져옵니다."""
    for ch in ALL_CHANNELS:
        if ch.name == name:
            return ch
    return None


def get_all_channels() -> List[Channel]:
    """등록된 모든 채널을 가져옵니다."""
    return ALL_CHANNELS


__all__ = [
    "Channel",
    "ALL_CHANNELS",
    "get_channel", "get_all_channels",
]
