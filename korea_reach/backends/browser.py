# -*- coding: utf-8 -*-
"""브라우저 세션 백엔드 — 사용자 본인 Chrome에 CDP로 붙어 페이지를 읽습니다.

배경:
  에펨코리아·더쿠 등은 데이터센터 IP(Jina Reader)를 봇으로 보고
  "보안 시스템 / HTTP 430 / CAPTCHA"로 차단합니다. 이 백엔드는 탐지를
  속이지 않습니다 — 대신 **사용자가 평소 쓰는 실제 Chrome**(본인 IP,
  로그인/CAPTCHA를 사람이 직접 통과한 세션)에 CDP로 연결해, 그 사람이
  보는 화면을 그대로 읽어옵니다. 즉 "봇이 사람 흉내"가 아니라 "사람의
  세션을 빌려 읽기"라 사이트의 접근통제와 충돌하지 않습니다.

사전 준비(사용자가 1회):
  Chrome을 원격 디버깅 포트로 실행하고, 막히던 사이트를 한 번 직접 열어
  CAPTCHA를 통과해 둡니다.

    # macOS 예시
    /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome \\
        --remote-debugging-port=9222 --user-data-dir="$HOME/.korea-reach/chrome"

설치:
  pip install "korea-reach[browser]"   # playwright
  playwright install chromium          # 또는 시스템 Chrome 사용
"""

from typing import Optional

from korea_reach.utils.jina import normalize_url  # 허용 스킴 검증 공유

#: 기본 CDP 엔드포인트(사용자가 --remote-debugging-port=9222로 실행 시)
DEFAULT_CDP_URL = "http://localhost:9222"


class BrowserUnavailable(RuntimeError):
    """playwright 미설치 또는 사용자 Chrome(CDP)에 연결 불가."""


def browser_available() -> bool:
    """브라우저 세션 백엔드를 쓸 수 있는지 확인합니다.

    우선순위: 사용자 Chrome(raw CDP)이 떠 있으면 그걸 씁니다(실제 사용자
    세션 — 검증된 경로). 없으면 playwright 설치 여부로 폴백 판정.
    """
    from .cdp import cdp_available
    if cdp_available():
        return True
    try:
        import playwright  # noqa: F401
        return True
    except Exception:
        return False


def read_via_browser(
    url: str,
    cdp_url: Optional[str] = None,
    wait_until: str = "domcontentloaded",
    timeout_ms: int = 30000,
    selector: Optional[str] = None,
) -> str:
    """사용자 Chrome(CDP)에 붙어 URL을 열고 본문 텍스트를 반환합니다.

    cdp_url:   사용자가 --remote-debugging-port로 띄운 엔드포인트
               (기본 http://localhost:9222 또는 config browser_cdp_url).
    selector:  지정 시 해당 요소가 나타날 때까지 대기(본문 로딩 보장).

    우리가 새로 연 page만 닫고, 사용자의 브라우저 자체는 닫지 않습니다.
    """
    safe_url = normalize_url(url)  # http(s)만 허용 (file:// 등 차단)
    cdp = cdp_url or DEFAULT_CDP_URL

    # 1순위: 사용자 Chrome(raw CDP). 실제 사용자 세션이라 가장 잘 통하고
    # playwright connect_over_cdp의 호환 문제도 없음(검증된 경로).
    from .cdp import cdp_available, read_via_cdp
    if cdp_available(cdp):
        return read_via_cdp(url, cdp_url=cdp)

    # 2순위: playwright(자체 실행/연결). 사용자 Chrome이 없을 때만.
    try:
        from playwright.sync_api import TimeoutError as PWTimeout
        from playwright.sync_api import sync_playwright
    except Exception as e:
        raise BrowserUnavailable(
            "사용자 Chrome(CDP)도 없고 playwright도 없습니다. 둘 중 하나:\n"
            "  A) Chrome을 원격 디버깅으로 실행: "
            "chrome --remote-debugging-port=9222 --user-data-dir=\"$HOME/.korea-reach/chrome\"\n"
            "  B) pip install \"korea-reach[browser]\""
        ) from e

    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.connect_over_cdp(cdp, timeout=timeout_ms)
            except Exception as e:
                raise BrowserUnavailable(
                    f"사용자 Chrome(CDP {cdp})에 연결할 수 없습니다. Chrome을 "
                    f"원격 디버깅으로 실행했는지 확인하세요:\n"
                    f"  chrome --remote-debugging-port=9222 "
                    f"--user-data-dir=\"$HOME/.korea-reach/chrome\"\n원인: {e}"
                ) from e

            # 사용자의 기존 컨텍스트(로그인·쿠키·CAPTCHA 통과 상태)를 재사용.
            ctx = browser.contexts[0] if browser.contexts else browser.new_context()
            page = ctx.new_page()
            try:
                # domcontentloaded로 빠르게 진입(챌린지 페이지에서 무한 대기 방지).
                try:
                    page.goto(safe_url, wait_until=wait_until, timeout=timeout_ms)
                except PWTimeout:
                    pass  # 부분 로드라도 아래에서 읽어본다
                # JS 렌더가 정착하도록 networkidle를 짧게(상한) 추가 대기.
                try:
                    page.wait_for_load_state("networkidle", timeout=5000)
                except PWTimeout:
                    pass
                if selector:
                    try:
                        page.wait_for_selector(selector, timeout=timeout_ms)
                    except PWTimeout:
                        pass
                # 읽기 쉬운 본문 텍스트(태그 제거). 차단 페이지면 짧게 나옴.
                text = page.inner_text("body")
            finally:
                page.close()  # 우리가 연 탭만 닫음 (브라우저는 유지)
            return text
    except BrowserUnavailable:
        raise
    except Exception as e:
        raise BrowserUnavailable(f"브라우저 읽기 실패: {e}") from e
