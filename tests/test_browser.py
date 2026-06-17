# -*- coding: utf-8 -*-
"""브라우저 백엔드 — 네트워크/브라우저 없이도 검증 가능한 동작."""

import pytest

from korea_reach.backends.browser import (
    BrowserUnavailable,
    browser_available,
    read_via_browser,
)


def test_browser_available_returns_bool():
    assert isinstance(browser_available(), bool)


def test_read_via_browser_rejects_bad_scheme():
    """연결 전에 스킴 검증으로 file:// 등을 거부해야 한다."""
    with pytest.raises(ValueError):
        read_via_browser("file:///etc/passwd")


def test_read_via_browser_unreachable_cdp_raises():
    """닫힌 CDP 포트면 명확한 BrowserUnavailable을 던져야 한다."""
    pytest.importorskip("playwright")
    with pytest.raises(BrowserUnavailable):
        # 사용하지 않는 포트로 짧은 타임아웃
        read_via_browser("https://example.com",
                         cdp_url="http://127.0.0.1:59999", timeout_ms=1500)


def test_community_browser_backend_routing(monkeypatch):
    """community.read(backend='browser')는 read_via_browser로 위임해야 한다."""
    from korea_reach.channels import get_channel

    called = {}

    def _fake(url, cdp_url=None):
        called["url"] = url
        return "BROWSER_OK"

    monkeypatch.setattr("korea_reach.backends.read_via_browser", _fake)
    out = get_channel("community").read("https://www.fmkorea.com/123", backend="browser")
    assert out == "BROWSER_OK"
    assert called["url"] == "https://www.fmkorea.com/123"


def test_auto_escalation_when_blocked(monkeypatch):
    """auto: Jina가 차단으로 보이고 브라우저 가능하면 에스컬레이션."""
    from korea_reach.channels import get_channel

    monkeypatch.setattr("korea_reach.channels.community.read_via_jina",
                        lambda url: "에펨코리아 보안 시스템")  # 차단 표지
    monkeypatch.setattr("korea_reach.backends.browser_available", lambda: True)
    monkeypatch.setattr("korea_reach.backends.read_via_browser",
                        lambda url, cdp_url=None: "BROWSER_CONTENT")
    out = get_channel("community").read("https://www.fmkorea.com/123", backend="auto")
    assert out == "BROWSER_CONTENT"


def test_auto_no_escalation_when_ok(monkeypatch):
    """auto: Jina 결과가 정상이면 브라우저로 안 넘어간다."""
    from korea_reach.channels import get_channel

    good = "정상 본문 " * 50
    monkeypatch.setattr("korea_reach.channels.community.read_via_jina", lambda url: good)

    def _boom(*a, **k):
        raise AssertionError("정상인데 브라우저로 에스컬레이션하면 안 된다")

    monkeypatch.setattr("korea_reach.backends.read_via_browser", _boom)
    out = get_channel("community").read("https://theqoo.net/123", backend="auto")
    assert out == good
