# -*- coding: utf-8 -*-
"""채널 계약 + 라우팅 기본 검증."""

import pytest

from korea_reach.channels import ALL_CHANNELS, get_all_channels, get_channel
from korea_reach.config import Config


def test_all_channels_have_required_attrs():
    """모든 채널이 name/description/tier/can_handle 계약을 만족해야 한다."""
    for ch in ALL_CHANNELS:
        assert ch.name, f"채널에 name 없음: {ch}"
        assert ch.description, f"{ch.name}: description 없음"
        assert ch.tier in (0, 1, 2), f"{ch.name}: tier 비정상 {ch.tier}"
        assert hasattr(ch, "can_handle")


def test_channel_names_unique():
    names = [ch.name for ch in ALL_CHANNELS]
    assert len(names) == len(set(names)), "채널 name 중복"


@pytest.mark.parametrize("url,expected", [
    ("https://blog.naver.com/somebody/12345", "naver_blog"),
    ("https://velog.io/@dev/post", "devblog"),
    ("https://www.clien.net/service/board/news", "clien"),
    ("https://gall.dcinside.com/board/lists?id=programming", "dcinside"),
    ("https://www.fmkorea.com/12345", "community"),
    ("https://github.com/torvalds/linux", "github"),
    ("https://www.youtube.com/watch?v=abc", "youtube"),
])
def test_routing(url, expected):
    """URL이 의도한 채널에 라우팅되어야 한다 (web 폴백 제외)."""
    matched = [ch.name for ch in ALL_CHANNELS
               if ch.name != "web" and ch.can_handle(url)]
    assert expected in matched, f"{url} → {matched}, 기대: {expected}"


@pytest.mark.parametrize("desktop,mobile", [
    # 일반 갤러리
    ("https://gall.dcinside.com/board/view/?id=neostock&no=1414399",
     "https://m.dcinside.com/board/neostock/1414399"),
    # 마이너 갤러리
    ("https://gall.dcinside.com/mgallery/board/view/?id=kospi&no=3942752",
     "https://m.dcinside.com/board/kospi/3942752"),
])
def test_dcinside_mobile_url_conversion(desktop, mobile):
    """데스크톱 게시글 URL이 올바른 모바일 형식으로 변환되어야 한다(회귀)."""
    from korea_reach.channels.dcinside import DcinsideChannel
    assert DcinsideChannel.to_mobile_url(desktop) == mobile


def test_dcinside_search_url():
    from korea_reach.channels.dcinside import DcinsideChannel
    assert DcinsideChannel.search_url("푸드나무") == "https://search.dcinside.com/post/q/푸드나무"
    assert "combine" in DcinsideChannel.search_url("푸드나무", posts_only=False)


def test_dcinside_non_view_url_untouched():
    """검색/목록 URL은 변환하지 않아야 한다."""
    from korea_reach.channels.dcinside import DcinsideChannel
    u = "https://search.dcinside.com/post/q/푸드나무"
    assert DcinsideChannel.to_mobile_url(u) == u


def test_clien_search_url():
    from korea_reach.channels.clien import ClienChannel
    u = ClienChannel.search_url("아이폰")
    assert u.startswith("https://www.clien.net/service/search?q=아이폰")


def test_community_search_url_ppomppu():
    from korea_reach.channels.community import CommunityChannel
    u = CommunityChannel.search_url("아이폰", site="ppomppu")
    assert "ppomppu.co.kr/search_bbs.php" in u and "아이폰" in u


@pytest.mark.parametrize("site", ["theqoo", "fmkorea", "inven"])
def test_community_search_blocked_sites_raise(site):
    """차단 사이트 검색은 명확한 예외를 던져야 한다."""
    from korea_reach.channels.community import (
        CommunityChannel,
        CommunitySearchUnsupported,
    )
    with pytest.raises(CommunitySearchUnsupported):
        CommunityChannel.search_url("아이폰", site=site)


def test_community_search_unknown_site_raises():
    from korea_reach.channels.community import CommunityChannel
    with pytest.raises(ValueError):
        CommunityChannel.search_url("아이폰", site="nonexistent")


def test_web_is_fallback():
    """web 채널은 모든 URL을 처리하는 폴백이어야 한다."""
    web = get_channel("web")
    assert web.can_handle("https://anything.example.com")


def test_doctor_runs(tmp_path):
    """doctor가 모든 채널을 예외 없이 점검하고 결과를 반환해야 한다."""
    from korea_reach.doctor import check_all, format_report
    config = Config(config_path=tmp_path / "config.yaml")
    results = check_all(config)
    assert len(results) == len(get_all_channels())
    for name, r in results.items():
        assert r["status"] in ("ok", "warn", "off", "error")
    # 리포트 렌더링도 깨지지 않아야 함
    assert "Korea Reach" in format_report(results)


def test_naver_search_off_without_keys(tmp_path):
    """키 없으면 naver_search는 off 상태여야 한다."""
    config = Config(config_path=tmp_path / "config.yaml")
    status, msg = get_channel("naver_search").check(config)
    assert status == "off"


def test_naver_search_ok_with_keys_no_network(tmp_path, monkeypatch):
    """키가 있으면 네트워크 호출 없이 ok 여야 한다(쿼터 미소모).

    search()가 호출되면 즉시 실패시켜, check()가 네트워크를 타지 않음을 증명.
    """
    from korea_reach.channels.naver_search import NaverSearchChannel

    config = Config(config_path=tmp_path / "config.yaml")
    config.set("naver_client_id", "id")
    config.set("naver_client_secret", "secret")

    ch = NaverSearchChannel()

    def _boom(*a, **k):
        raise AssertionError("check()가 네트워크(search)를 호출하면 안 된다")

    monkeypatch.setattr(ch, "search", _boom)
    status, msg = ch.check(config)
    assert status == "ok"


def test_naver_search_verify_opt_in_calls_search(tmp_path, monkeypatch):
    """naver_verify_on_doctor=true 면 실검증(search)을 호출해야 한다."""
    from korea_reach.channels.naver_search import NaverSearchChannel

    config = Config(config_path=tmp_path / "config.yaml")
    config.set("naver_client_id", "id")
    config.set("naver_client_secret", "secret")
    config.set("naver_verify_on_doctor", True)

    ch = NaverSearchChannel()
    called = {"n": 0}

    def _fake_search(*a, **k):
        called["n"] += 1
        return {"items": []}

    monkeypatch.setattr(ch, "search", _fake_search)
    status, msg = ch.check(config)
    assert status == "ok"
    assert called["n"] == 1
