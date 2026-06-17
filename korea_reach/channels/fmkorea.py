# -*- coding: utf-8 -*-
"""에펨코리아 — 사용자 Chrome 세션(raw CDP)으로 검색/읽기.

에펨은 데이터센터 IP(Jina)를 "보안 시스템 / HTTP 430 / CAPTCHA"로 막습니다.
대신 사용자 본인 Chrome 세션에 붙어 접근합니다(탐지 우회가 아니라 사람이
직접 통과한 실제 세션 사용).

  - 검색: 에펨 내부 키워드 검색은 로그인이 필요하므로, 대신 Google
    `site:fmkorea.com {키워드}`로 공개 글 URL을 발견합니다(로그인 불필요).
  - 읽기: 발견한 숫자형 글 URL(예: fmkorea.com/9966406961)을 세션으로
    읽습니다(로그인 불필요).

사전 준비(사용자 1회):
    chrome --remote-debugging-port=9222 --user-data-dir="$HOME/.korea-reach/chrome"
"""

import json
import re
import urllib.parse

from .base import Channel

#: Google 결과에서 에펨 글 URL을 추출하는 패턴(숫자형 글번호).
_POST_RE = re.compile(r"fmkorea\.com/(\d{6,})")


class FmkoreaChannel(Channel):
    name = "fmkorea"
    description = "에펨코리아 (사용자 Chrome 세션, 로그인 불필요)"
    backends = ["사용자 Chrome (CDP)"]
    tier = 2

    def can_handle(self, url: str) -> bool:
        return "fmkorea.com" in url.lower()

    def check(self, config=None):
        from korea_reach.backends.cdp import cdp_available
        cdp_url = (config.get("browser_cdp_url") if config else None)
        if cdp_available(cdp_url or "http://localhost:9222"):
            self.active_backend = self.backends[0]
            return "ok", "사용자 Chrome 세션 연결됨 — 검색/읽기 가능"
        self.active_backend = None
        return "off", (
            "사용자 Chrome을 원격 디버깅으로 띄워야 합니다(에펨은 데이터센터 IP 차단):\n"
            "  chrome --remote-debugging-port=9222 "
            "--user-data-dir=\"$HOME/.korea-reach/chrome\"\n"
            "그리고: pip install \"korea-reach[browser]\""
        )

    def search(self, keyword: str, limit: int = 10, cdp_url: str = None) -> list[dict]:
        """Google site-search로 에펨 글을 찾아 [{title, url}] 목록을 반환합니다.

        에펨 내부 검색(로그인 필요) 대신, Google이 인덱싱한 공개 글을 씁니다.
        """
        from korea_reach.backends.cdp import DEFAULT_CDP_URL, cdp_eval
        q = urllib.parse.quote(f"site:fmkorea.com {keyword}")
        url = f"https://www.google.com/search?q={q}&num=20"
        # 결과 앵커(제목 첫 줄 + href) 추출 JS
        expr = (
            r"JSON.stringify([...document.querySelectorAll('a')]"
            r".map(a=>({t:(a.innerText||'').split('\n')[0].trim(), h:a.href}))"
            r".filter(x=>/fmkorea\.com\/\d{6,}/.test(x.h)))"
        )
        val = cdp_eval(url, expr, cdp_url=cdp_url or DEFAULT_CDP_URL,
                       settle_ms=3500, attempts=8)
        arr = json.loads(val) if val else []
        seen, out = set(), []
        for it in arr:
            m = _POST_RE.search(it.get("h", ""))
            if not m:
                continue
            srl = m.group(1)
            if srl in seen:
                continue
            seen.add(srl)
            title = (it.get("t") or "").strip() or "(제목 없음)"
            out.append({"title": title[:80], "url": f"https://www.fmkorea.com/{srl}"})
            if len(out) >= limit:
                break
        return out

    #: 글 본문만 깔끔히 추출하는 JS(네비/광고 제거). 제목 + 메타 + 본문.
    _EXTRACT_JS = (
        r"(()=>{"
        r"const pick=s=>{const e=document.querySelector(s);return e?e.innerText.trim():'';};"
        r"const title=pick('.rd_hd .np_18px_span')||pick('.rd_hd h1')||document.title;"
        r"const meta=pick('.rd_hd .date')||pick('.btm_area .side')||'';"
        r"const body=pick('.xe_content')||pick('article .rd_body')||pick('article')||'';"
        r"return (title?('# '+title+'\n'):'')+(meta?(meta+'\n\n'):'')+body;"
        r"})()"
    )

    def read(self, url: str, cdp_url: str = None, clean: bool = True) -> str:
        """에펨 글을 사용자 Chrome 세션으로 읽어 본문 텍스트를 반환합니다.

        clean=True(기본): 제목+본문만 추출(네비/광고 제거).
        clean=False: 페이지 전체 텍스트.
        """
        from korea_reach.backends.cdp import DEFAULT_CDP_URL, cdp_eval, read_via_cdp
        cdp = cdp_url or DEFAULT_CDP_URL
        if not clean:
            return read_via_cdp(url, cdp_url=cdp)
        text = cdp_eval(url, self._EXTRACT_JS, cdp_url=cdp, settle_ms=4000, attempts=3)
        # 본문 추출이 비면 전체 텍스트로 폴백.
        if not text or len(text.strip()) < 10:
            return read_via_cdp(url, cdp_url=cdp)
        return text
