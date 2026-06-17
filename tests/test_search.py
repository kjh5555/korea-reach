# -*- coding: utf-8 -*-
"""통합검색(search_all) — 네트워크 없이 mock으로 검증."""

from korea_reach import search as S


class _FakeChannel:
    def __init__(self, name):
        self.name = name

    def search(self, keyword, limit=5, site=None, target=None, display=None, config=None, cdp_url=None):
        if self.name == "naver_search":
            return {"items": [
                {"title": "<b>아이폰</b> 리뷰 &amp; 후기", "link": "http://n/1", "description": "<b>설명</b>"},
            ]}
        return [{"title": f"{self.name} 글", "url": f"http://{self.name}/1", "board": "b"}]


def _patch(monkeypatch, *, naver_key, cdp):
    monkeypatch.setattr(S, "get_channel", lambda n: _FakeChannel(n))
    monkeypatch.setattr(S, "cdp_available", lambda *a, **k: cdp)

    class _Cfg:
        def is_configured(self, feat):
            return naver_key
    return _Cfg()


def test_strip_html():
    assert S._strip_html("<b>아이폰</b> &amp; 후기") == "아이폰 & 후기"


def test_normalize_naver_dict():
    raw = {"items": [{"title": "<b>제목</b>", "link": "http://x", "description": "<b>설명</b>"}]}
    out = S._normalize("naver_blog", raw)
    assert out == [{"source": "naver_blog", "title": "제목", "url": "http://x", "desc": "설명"}]


def test_normalize_list_passthrough():
    out = S._normalize("clien", [{"title": "T", "url": "U", "board": "park"}])
    assert out[0] == {"source": "clien", "title": "T", "url": "U", "board": "park"}


def test_search_all_skips_unavailable(monkeypatch):
    """네이버 키 없고 CDP 없으면 둘 다 skip, 나머지는 결과."""
    cfg = _patch(monkeypatch, naver_key=False, cdp=False)
    rep = S.search_all("아이폰", limit_per=3, config=cfg)
    assert "naver" in rep["skipped"] and "fmkorea" in rep["skipped"]
    assert set(rep["results"]) == {"clien", "ppomppu", "dcinside"}
    assert not rep["errors"]


def test_search_all_includes_naver_and_fmkorea_when_available(monkeypatch):
    cfg = _patch(monkeypatch, naver_key=True, cdp=True)
    rep = S.search_all("아이폰", limit_per=3, config=cfg, naver_targets=("blog",))
    assert "naver_blog" in rep["results"] and "fmkorea" in rep["results"]
    assert rep["skipped"] == {}
    # 네이버 결과가 통합 스키마로 정규화됐는지
    assert rep["results"]["naver_blog"][0]["title"] == "아이폰 리뷰 & 후기"


def test_search_all_sources_filter(monkeypatch):
    cfg = _patch(monkeypatch, naver_key=False, cdp=False)
    rep = S.search_all("아이폰", config=cfg, sources=["clien"])
    assert set(rep["results"]) == {"clien"}


def test_flatten(monkeypatch):
    cfg = _patch(monkeypatch, naver_key=False, cdp=False)
    rep = S.search_all("아이폰", limit_per=1, config=cfg)
    flat = S.flatten(rep)
    assert len(flat) == 3 and all("source" in r for r in flat)


def test_search_all_one_source_error_isolated(monkeypatch):
    """한 출처가 예외를 던져도 나머지 결과는 살아남고 errors에 기록된다."""
    cfg = _patch(monkeypatch, naver_key=False, cdp=False)

    def boom(n):
        ch = _FakeChannel(n)
        if n == "dcinside":
            def _raise(*a, **k):
                raise RuntimeError("탕")
            ch.search = _raise
        return ch
    monkeypatch.setattr(S, "get_channel", boom)
    rep = S.search_all("아이폰", config=cfg)
    assert "dcinside" in rep["errors"]
    assert "clien" in rep["results"]
