# -*- coding: utf-8 -*-
"""네이버 통합검색 — 네이버 검색 오픈 API.

블로그·뉴스·카페글·지식iN·웹문서·쇼핑 등을 한 번에 검색합니다.
무료, 일 25,000회. CLIENT_ID / CLIENT_SECRET 발급 필요:
  https://developers.naver.com/apps/#/register

설정:
  korea-reach configure naver-keys "CLIENT_ID CLIENT_SECRET"
"""

import json
import urllib.error
import urllib.parse
import urllib.request

from .base import Channel

#: 검색 대상별 엔드포인트 (네이버 검색 API)
_ENDPOINTS = {
    "blog": "https://openapi.naver.com/v1/search/blog.json",
    "news": "https://openapi.naver.com/v1/search/news.json",
    "cafearticle": "https://openapi.naver.com/v1/search/cafearticle.json",
    "kin": "https://openapi.naver.com/v1/search/kin.json",
    "webkr": "https://openapi.naver.com/v1/search/webkr.json",
    "shop": "https://openapi.naver.com/v1/search/shop.json",
}


class NaverSearchChannel(Channel):
    name = "naver_search"
    description = "네이버 통합검색 (블로그·뉴스·카페·지식iN·쇼핑)"
    backends = ["네이버 검색 API"]
    tier = 1

    def can_handle(self, url: str) -> bool:
        return False  # 검색 전용 채널

    def _creds(self, config):
        if not config:
            return None, None
        return config.get("naver_client_id"), config.get("naver_client_secret")

    def check(self, config=None):
        cid, secret = self._creds(config)
        if not cid or not secret:
            self.active_backend = None
            return "off", (
                "네이버 검색 API 키 미설정 — 사용자가 직접 발급해야 합니다(무료):\n"
                "  1) https://developers.naver.com/apps/#/register 에서 애플리케이션 등록\n"
                "     (사용 API: '검색' 선택 → Client ID/Secret 발급)\n"
                '  2) korea-reach configure naver-keys "CLIENT_ID CLIENT_SECRET"'
            )

        # 기본은 키 존재만 확인 — doctor를 실행할 때마다 네이버 API 쿼터를
        # 1회씩 소모하지 않기 위함입니다. 키 유효성은 실제 search() 호출
        # 시점에 검증됩니다. 실검증을 원하면 설정에서 켜세요:
        #   naver_verify_on_doctor: true  (또는 env NAVER_VERIFY_ON_DOCTOR=1)
        verify = config and config.get("naver_verify_on_doctor")
        if not verify:
            self.active_backend = self.backends[0]
            return "ok", "키 설정됨 — 블로그·뉴스·카페·지식iN·웹·쇼핑 검색 가능"

        # opt-in: 가벼운 실검색으로 유효성 확인 (쿼터 1회 소모)
        try:
            self.search("테스트", target="blog", display=1, config=config)
        except urllib.error.HTTPError as e:
            self.active_backend = None
            if e.code in (401, 403):
                return "error", "네이버 API 키가 유효하지 않습니다(401/403). 키를 다시 확인하세요."
            return "warn", f"네이버 API 응답 이상(HTTP {e.code}). 키는 설정됨."
        except Exception as e:
            self.active_backend = None
            return "warn", f"네이버 API 점검 실패(네트워크?): {e}"
        self.active_backend = self.backends[0]
        return "ok", "키 검증됨 — 블로그·뉴스·카페·지식iN·웹·쇼핑 검색 가능"

    def search(self, query: str, target: str = "blog", display: int = 10,
               start: int = 1, sort: str = "sim", config=None) -> dict:
        """네이버 검색 API를 호출해 결과 dict를 반환합니다.

        target: blog | news | cafearticle | kin | webkr | shop
        sort:   sim(정확도) | date(날짜순)
        """
        cid, secret = self._creds(config)
        if not cid or not secret:
            raise RuntimeError("네이버 API 키가 설정되지 않았습니다.")
        endpoint = _ENDPOINTS.get(target)
        if not endpoint:
            raise ValueError(f"알 수 없는 검색 대상: {target} (가능: {', '.join(_ENDPOINTS)})")

        params = urllib.parse.urlencode({
            "query": query, "display": display, "start": start, "sort": sort,
        })
        req = urllib.request.Request(
            f"{endpoint}?{params}",
            headers={
                "X-Naver-Client-Id": cid,
                "X-Naver-Client-Secret": secret,
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
