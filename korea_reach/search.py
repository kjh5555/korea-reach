# -*- coding: utf-8 -*-
"""통합검색 — 키워드 하나로 모든 검색 채널을 병렬 조회.

검색 가능한 채널을 동시에 호출해 `{source, title, url, ...}` 통합 스키마로
모읍니다. 사용 불가한 출처(네이버 키 없음, 에펨 Chrome 세션 없음)는
조용히 건너뛰지 않고 `skipped`에 사유와 함께 기록합니다.

반환 형식:
    {
      "keyword": "...",
      "results": { "clien": [ {source,title,url,...}, ... ], ... },
      "skipped": { "naver": "키 미설정", ... },
      "errors":  { "dcinside": "네트워크 오류 ...", ... },
    }
"""

import html
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from korea_reach.backends.cdp import DEFAULT_CDP_URL, cdp_available
from korea_reach.channels import get_channel
from korea_reach.config import Config

#: 검색을 지원하는 모든 출처 이름.
ALL_SOURCES = ("naver", "clien", "ppomppu", "dcinside", "fmkorea")


def _strip_html(s: str) -> str:
    """네이버 API title/description의 <b> 태그와 HTML 엔티티를 제거."""
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def _normalize(source: str, raw) -> list[dict]:
    """채널별 결과를 통합 스키마 [{source, title, url, ...}]로 변환."""
    out: list[dict] = []
    if isinstance(raw, dict) and "items" in raw:  # 네이버 검색 API
        for it in raw["items"]:
            out.append({
                "source": source,
                "title": _strip_html(it.get("title", "")),
                "url": it.get("link", ""),
                "desc": _strip_html(it.get("description", "")),
            })
    elif isinstance(raw, list):  # clien/ppomppu/dcinside/fmkorea
        for it in raw:
            base = {"source": source, "title": it.get("title", ""), "url": it.get("url", "")}
            base.update({k: v for k, v in it.items() if k not in ("title", "url")})
            out.append(base)
    return out


def _build_tasks(keyword, limit_per, config, cdp_url, naver_targets):
    """(tasks, skipped) 구성 — 사용 가능한 출처만 tasks에, 나머지는 skipped."""
    tasks, skipped = {}, {}

    # 네이버 (무료 키 필요) — target별로 별도 작업
    if config.is_configured("naver_search"):
        for tg in naver_targets:
            tasks[f"naver_{tg}"] = (
                lambda tg=tg: get_channel("naver_search").search(
                    keyword, target=tg, display=limit_per, config=config)
            )
    else:
        skipped["naver"] = (
            "네이버 키 미설정 — 사용자가 직접 발급해야 합니다(무료): "
            "https://developers.naver.com/apps/#/register 에서 애플리케이션 등록 후 "
            '저장: korea-reach configure naver-keys "CLIENT_ID CLIENT_SECRET"'
        )

    # 클리앙 / 뽐뿌 / 디시 — 설정 불필요
    tasks["clien"] = lambda: get_channel("clien").search(keyword, limit=limit_per)
    tasks["ppomppu"] = lambda: get_channel("community").search(
        keyword, site="ppomppu", limit=limit_per)
    tasks["dcinside"] = lambda: get_channel("dcinside").search(keyword, limit=limit_per)

    # 에펨 — 사용자 Chrome(CDP) 필요
    cdp = cdp_url or DEFAULT_CDP_URL
    if cdp_available(cdp):
        tasks["fmkorea"] = lambda: get_channel("fmkorea").search(
            keyword, limit=limit_per, cdp_url=cdp)
    else:
        skipped["fmkorea"] = (
            "사용자 Chrome(CDP) 미연결 — Chrome을 --remote-debugging-port=9222 로 실행하세요"
        )
    return tasks, skipped


def search_all(
    keyword: str,
    limit_per: int = 5,
    config: Optional[Config] = None,
    cdp_url: Optional[str] = None,
    sources: Optional[list] = None,
    naver_targets=("blog", "news"),
    timeout: int = 40,
) -> dict:
    """키워드로 모든 검색 채널을 병렬 조회해 통합 결과를 반환합니다.

    sources: 특정 출처만 조회하려면 이름 목록(예: ["clien","dcinside"]).
             naver는 "naver_blog"/"naver_news" 처럼 target까지 지정.
    """
    config = config or Config()
    tasks, skipped = _build_tasks(keyword, limit_per, config, cdp_url, naver_targets)

    if sources:
        wanted = set(sources)
        tasks = {k: v for k, v in tasks.items() if k in wanted or k.split("_")[0] in wanted}

    results, errors = {}, {}
    if tasks:
        with ThreadPoolExecutor(max_workers=min(8, len(tasks))) as ex:
            futs = {ex.submit(fn): name for name, fn in tasks.items()}
            for fut in as_completed(futs, timeout=timeout):
                name = futs[fut]
                try:
                    norm = _normalize(name, fut.result())
                    if norm:
                        results[name] = norm
                except Exception as e:  # noqa: BLE001 — 한 출처 실패가 전체를 막지 않게
                    errors[name] = f"{type(e).__name__}: {e}"

    return {"keyword": keyword, "results": results, "skipped": skipped, "errors": errors}


def flatten(report: dict) -> list[dict]:
    """search_all 결과를 출처 구분 없이 한 줄짜리 리스트로 펼칩니다."""
    out = []
    for items in report.get("results", {}).values():
        out.extend(items)
    return out
