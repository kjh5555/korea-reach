# -*- coding: utf-8 -*-
"""에펨 채널 + raw CDP 백엔드 — 네트워크/브라우저 없이 검증 가능한 동작."""

import pytest

from korea_reach.channels import get_channel
from korea_reach.channels.fmkorea import FmkoreaChannel


def test_fmkorea_registered():
    ch = get_channel("fmkorea")
    assert ch is not None and ch.name == "fmkorea" and ch.tier == 2


@pytest.mark.parametrize("url,ok", [
    ("https://www.fmkorea.com/9952238020", True),
    ("https://m.fmkorea.com/123", True),
    ("https://www.clien.net/x", False),
])
def test_fmkorea_can_handle(url, ok):
    assert FmkoreaChannel().can_handle(url) is ok


def test_fmkorea_post_regex():
    from korea_reach.channels.fmkorea import _POST_RE
    m = _POST_RE.search("https://www.fmkorea.com/9966406961?foo=bar")
    assert m and m.group(1) == "9966406961"


def test_fmkorea_check_off_without_cdp(monkeypatch, tmp_path):
    """CDP 미연결이면 off + 안내 메시지."""
    monkeypatch.setattr("korea_reach.backends.cdp.cdp_available", lambda *a, **k: False)
    status, msg = FmkoreaChannel().check(None)
    assert status == "off" and "remote-debugging" in msg


def test_fmkorea_search_parses_results(monkeypatch):
    """cdp_eval가 준 JSON을 [{title,url}]로 파싱하고 중복 글번호를 제거한다."""
    import json
    fake = json.dumps([
        {"t": "아이폰이 갤럭시보다 좋은점 - 디지털", "h": "https://www.fmkorea.com/9952238020"},
        {"t": "중복(같은 글)", "h": "https://www.fmkorea.com/9952238020#comment"},
        {"t": "다른 글", "h": "https://www.fmkorea.com/3915213090"},
        {"t": "광고 외부링크", "h": "https://ad.example.com/x"},
    ])
    monkeypatch.setattr("korea_reach.backends.cdp.cdp_eval", lambda *a, **k: fake)
    out = FmkoreaChannel().search("아이폰", limit=10)
    assert [r["url"] for r in out] == [
        "https://www.fmkorea.com/9952238020",
        "https://www.fmkorea.com/3915213090",
    ]
    assert out[0]["title"].startswith("아이폰이 갤럭시보다")


def test_cdp_available_returns_bool():
    from korea_reach.backends.cdp import cdp_available
    assert isinstance(cdp_available("http://127.0.0.1:59998"), bool)


def test_cdp_eval_rejects_bad_scheme():
    from korea_reach.backends.cdp import cdp_eval
    with pytest.raises(ValueError):
        cdp_eval("file:///etc/passwd", "1")
