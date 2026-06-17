# -*- coding: utf-8 -*-
"""Jina Reader(r.jina.ai)로 웹페이지를 Markdown으로 읽는 공유 헬퍼.

여러 채널(web/naver_blog/dcinside/community)이 같은 패턴을 쓰므로
한 곳에 모읍니다. 동시에 스킴 검증을 한 곳에서 강제합니다:
대상 URL은 반드시 http(s)여야 합니다 — file://, ftp://, gopher://,
data:// 등은 거부해 예기치 않은 로컬/내부 리소스 접근을 막습니다.

주: 실제 페치는 r.jina.ai 쪽에서 일어나고 urllib는 r.jina.ai 에만
접속하므로 로컬 SSRF/LFI는 구조적으로 불가능하지만, 호출자 실수로
엉뚱한 스킴을 흘려보내지 않도록 입력단에서 방어합니다.
"""

import urllib.parse
import urllib.request

_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"

#: 허용 스킴 — 명시적 allowlist.
_ALLOWED_SCHEMES = ("http", "https")


def normalize_url(url: str) -> str:
    """URL을 정규화하고 스킴을 검증합니다.

    - 스킴이 없으면 https:// 를 붙입니다.
    - 스킴이 있으면 http(s)만 허용하고, 그 외(file/ftp/data/…)는 거부합니다.

    ValueError: 허용되지 않은 스킴이거나 호스트가 비어 있을 때.
    """
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL이 비어 있습니다.")
    url = url.strip()

    parsed = urllib.parse.urlparse(url)
    if parsed.scheme:
        if parsed.scheme.lower() not in _ALLOWED_SCHEMES:
            raise ValueError(
                f"허용되지 않은 URL 스킴: {parsed.scheme!r} "
                f"(허용: {', '.join(_ALLOWED_SCHEMES)})"
            )
        if not parsed.netloc:
            raise ValueError(f"호스트가 없는 URL: {url!r}")
        return url

    # 스킴이 없으면 https로 보정한 뒤 호스트가 실제로 잡히는지 확인.
    candidate = "https://" + url
    if not urllib.parse.urlparse(candidate).netloc:
        raise ValueError(f"호스트를 해석할 수 없는 URL: {url!r}")
    return candidate


#: percent-encoding 시 보존할 URL 예약문자(구조를 깨지 않기 위함). 비ASCII만 %XX로.
_URI_SAFE = ":/?#[]@!$&'()*+,;=%~"


def build_jina_url(url: str) -> str:
    """검증된 대상 URL을 ASCII-안전한 Jina Reader URL로 변환합니다.

    한글 등 비ASCII가 들어간 URL(예: .../wiki/대한민국)은 urllib가
    ASCII로 인코딩하지 못해 UnicodeEncodeError를 냅니다. 대상 URL을
    IRI→URI(percent-encoding)로 바꿔 ASCII-안전하게 만듭니다. 이미
    인코딩된 %XX는 보존됩니다.
    """
    safe_url = normalize_url(url)
    encoded = urllib.parse.quote(safe_url, safe=_URI_SAFE)
    return f"https://r.jina.ai/{encoded}"


#: Jina 응답이 봇 차단/빈 페이지임을 시사하는 표지들.
_BLOCKED_MARKERS = (
    "보안 시스템",            # 에펨코리아 등
    "CAPTCHA",
    "returned error 430",     # 봇 차단 비표준 코드
    "페이지를 찾을 수 없습니다",  # 404/삭제
)


def looks_blocked(md: str) -> bool:
    """Jina가 가져온 Markdown이 차단/빈 응답으로 보이는지 판정합니다.

    너무 짧거나(본문 없음) 알려진 차단 표지가 있으면 True.
    browser 백엔드로 에스컬레이션할지 결정하는 데 씁니다.
    """
    if len(md.strip()) < 200:
        return True
    return any(m in md for m in _BLOCKED_MARKERS)


def read_via_jina(url: str, timeout: int = 30) -> str:
    """검증된 http(s) URL을 Jina Reader로 읽어 Markdown 전문을 반환합니다."""
    jina_url = build_jina_url(url)
    req = urllib.request.Request(
        jina_url, headers={"User-Agent": _UA, "Accept": "text/plain"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        # 비-UTF8 바이트가 섞여도 깨지지 않도록 replace.
        return resp.read().decode("utf-8", errors="replace")
