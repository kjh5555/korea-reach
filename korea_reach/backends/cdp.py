# -*- coding: utf-8 -*-
"""raw CDP(Chrome DevTools Protocol) 백엔드 — 사용자 Chrome에 직접 붙기.

playwright의 connect_over_cdp는 사용자가 직접 띄운 실제 Chrome과
호환되지 않습니다("Browser context management is not supported"). 그래서
페이지 레벨 CDP만 직접 사용합니다:

  1. http://<cdp>/json 에서 page 타깃의 webSocketDebuggerUrl 확보(없으면 생성)
  2. 그 WebSocket에 Origin 헤더 없이 연결(Chrome의 origin 차단 우회)
  3. Page.navigate + Runtime.evaluate 로 페이지를 열고 값을 추출

이 방식은 탐지를 속이지 않습니다 — 사용자가 로그인·CAPTCHA를 직접 통과한
실제 세션을 그대로 사용합니다.

사전 준비(사용자 1회):
    chrome --remote-debugging-port=9222 --user-data-dir="$HOME/.korea-reach/chrome"
"""

import json
import time
import urllib.request
from typing import Any, Optional

from korea_reach.utils.jina import normalize_url

#: 기본 CDP 엔드포인트
DEFAULT_CDP_URL = "http://localhost:9222"


class CDPUnavailable(RuntimeError):
    """websocket-client 미설치 또는 사용자 Chrome(CDP)에 연결 불가."""


def _http_json(url: str, method: str = "GET") -> Any:
    req = urllib.request.Request(url, method=method)
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read().decode("utf-8"))


def cdp_available(cdp_url: str = DEFAULT_CDP_URL) -> bool:
    """websocket-client가 있고 CDP 엔드포인트가 응답하는지 가볍게 확인."""
    try:
        import websocket  # noqa: F401
    except Exception:
        return False
    try:
        _http_json(cdp_url.rstrip("/") + "/json/version")
        return True
    except Exception:
        return False


def _ensure_page_ws(cdp_url: str) -> str:
    """page 타깃의 WebSocket URL을 반환합니다(없으면 빈 탭 생성)."""
    base = cdp_url.rstrip("/")
    pages = [t for t in _http_json(base + "/json") if t.get("type") == "page"]
    if not pages:
        # 사용자가 모든 탭을 닫았을 수 있음 — 빈 탭 하나 생성.
        _http_json(base + "/json/new?about:blank", method="PUT")
        time.sleep(1)
        pages = [t for t in _http_json(base + "/json") if t.get("type") == "page"]
    if not pages:
        raise CDPUnavailable("CDP page 타깃을 만들 수 없습니다.")
    return pages[0]["webSocketDebuggerUrl"]


class _Conn:
    """최소 CDP WebSocket 커맨드 래퍼."""

    def __init__(self, ws):
        self.ws = ws
        self._id = 0

    def cmd(self, method: str, params: Optional[dict] = None) -> dict:
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == mid:
                return m

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def _connect(cdp_url: str) -> _Conn:
    try:
        import websocket
    except Exception as e:
        raise CDPUnavailable(
            "websocket-client 미설치. 설치: pip install \"korea-reach[browser]\""
        ) from e
    try:
        ws_url = _ensure_page_ws(cdp_url)
    except Exception as e:
        raise CDPUnavailable(
            f"사용자 Chrome(CDP {cdp_url})에 연결할 수 없습니다. 원격 디버깅으로 "
            f"Chrome을 띄웠는지 확인하세요:\n"
            f"  chrome --remote-debugging-port=9222 "
            f"--user-data-dir=\"$HOME/.korea-reach/chrome\"\n원인: {e}"
        ) from e
    # suppress_origin: Chrome은 Origin 헤더가 있는 ws 연결을 403으로 막음.
    ws = websocket.create_connection(
        ws_url, max_size=None, suppress_origin=True, timeout=30
    )
    conn = _Conn(ws)
    conn.cmd("Page.enable")
    conn.cmd("Runtime.enable")
    return conn


def cdp_eval(
    url: str,
    expression: str,
    cdp_url: str = DEFAULT_CDP_URL,
    settle_ms: int = 4000,
    poll_s: float = 1.0,
    attempts: int = 10,
) -> Any:
    """url로 이동한 뒤 expression(JS)을 평가해 returnByValue 값을 반환합니다.

    값이 truthy가 될 때까지 attempts회 폴링합니다(JS 렌더 대기). 끝까지
    비면 마지막 값을 반환합니다.
    """
    safe = normalize_url(url)  # http(s)만 허용
    conn = _connect(cdp_url)
    try:
        conn.cmd("Page.navigate", {"url": safe})
        time.sleep(settle_ms / 1000.0)
        last = None
        for _ in range(attempts):
            r = conn.cmd(
                "Runtime.evaluate",
                {"expression": expression, "returnByValue": True, "awaitPromise": True},
            )
            last = r.get("result", {}).get("result", {}).get("value")
            if last:
                return last
            time.sleep(poll_s)
        return last
    finally:
        conn.close()


def read_via_cdp(url: str, cdp_url: str = DEFAULT_CDP_URL) -> str:
    """사용자 Chrome으로 url을 열어 본문 텍스트(body.innerText)를 반환합니다."""
    expr = "document.body ? document.body.innerText : ''"
    return cdp_eval(url, expr, cdp_url=cdp_url, settle_ms=4000, attempts=3) or ""
