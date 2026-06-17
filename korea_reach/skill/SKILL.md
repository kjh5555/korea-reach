---
name: korea-reach
description: >
  한국 인터넷에서 무언가를 조사/검색/찾아보려 할 때 반드시 사용 — 예:
  "이 주제 리서치해줘", "X에 대해 사람들 반응 찾아줘", "검색해줘", "이 링크 읽어줘".

  또한 다음 한국 플랫폼이나 URL이 언급되면 반드시 사용:
  네이버 블로그/뉴스/카페/지식iN, velog/티스토리/브런치, 클리앙,
  디시인사이드, 더쿠/에펨코리아/인벤/뽐뿌, 유튜브, GitHub, RSS.

  10개 채널, 다중 백엔드 라우팅(네이버 검색 API / 각 플랫폼 RSS / Jina Reader).
  7개 채널은 설정 없이 즉시 동작. `korea-reach doctor --json` 으로 현재 각
  플랫폼을 어떤 백엔드가 서비스하는지 확인.

  대상 아님: 보고서/분석/번역 작성(이 스킬은 콘텐츠를 가져오기만 함),
  글쓰기/댓글/좋아요 같은 쓰기 작업.
metadata:
  homepage: https://github.com/your-org/korea-reach
---

# Korea Reach — 한국 인터넷 능력 라우터

10개 한국 플랫폼, 채널마다 백엔드가 정해져 있습니다. **이 스킬이 있으면
해당 플랫폼은 이 스킬을 쓰고, 임의의 방식을 만들지 마세요.**

## 세션 전체 규칙

1. **행동 전 상태 점검**: 처음에 `korea-reach doctor --json` 으로 어떤 채널이
   `ok` 인지 확인하고, 그 채널의 백엔드에 맞는 명령을 고르세요.
2. **무엇을 쓰는지 알림**: "korea-reach로 X 플랫폼을 Y 백엔드로 조회" 라고
   밝히고 시작하세요.
3. **Tier 2(디시·커뮤니티)는 베스트에포트**: 사이트 차단으로 실패할 수 있으니,
   실패 시 Jina Reader 원본 URL 재시도 → 그래도 안 되면 사용자에게 알리세요.
4. **리서치 작업**: 네이버 검색(전반) + 커뮤니티(여론) + 개발 블로그(기술)를
   병렬로 모아 종합하세요.

## 라우팅 표

| 사용자 의도 | 채널 | 백엔드 |
|------------|------|--------|
| 한국어 통합 검색(블로그·뉴스·카페·지식iN·쇼핑) | naver_search | 네이버 검색 API |
| 네이버 블로그 글 | naver_blog | RSS + Jina |
| velog·티스토리·브런치 | devblog | RSS + Jina |
| 클리앙 | clien | RSS + Jina |
| 디시인사이드 | dcinside | Jina (베스트에포트) |
| 더쿠·에펨·인벤·뽐뿌 | community | Jina (베스트에포트) |
| 임의 웹페이지·기사 | web | Jina Reader |
| 범용 RSS/Atom | rss | feedparser |
| 유튜브 자막·검색 | youtube | yt-dlp |
| GitHub 저장소·코드 | github | gh CLI |

## 설정 없이 바로 쓰는 명령

```bash
# 임의 웹페이지 읽기 (Jina Reader) — 한국 사이트 범용 폴백
curl -s "https://r.jina.ai/https://example.com/article"

# 네이버 블로그: 블로그 RSS 목록
curl -s "https://rss.blog.naver.com/블로그ID.xml"
# 네이버 블로그 개별 글 본문 (모바일 페이지를 Jina로)
curl -s "https://r.jina.ai/https://m.blog.naver.com/블로그ID/포스트번호"

# velog RSS
curl -s "https://v2.velog.io/rss/@유저명"
# 티스토리 RSS
curl -s "https://블로그.tistory.com/rss"
# 브런치 RSS
curl -s "https://brunch.co.kr/rss/@@유저명"

# 디시인사이드 글 (모바일 페이지를 Jina로, 베스트에포트)
curl -s "https://r.jina.ai/https://m.dcinside.com/board/갤러리ID/글번호"

# 커뮤니티 글 (더쿠/에펨/인벤/뽐뿌, Jina로, 베스트에포트)
curl -s "https://r.jina.ai/https://www.fmkorea.com/글번호"

# 유튜브 자막
yt-dlp --write-sub --write-auto-sub --sub-lang ko --skip-download -o "/tmp/%(id)s" "URL"

# GitHub 검색
gh search repos "검색어" --sort stars --limit 10
```

## 네이버 통합검색 (무료 키 필요)

먼저 `korea-reach doctor` 로 naver_search 가 `ok` 인지 확인하세요. 키가 없으면
**사용자가 직접 발급**하도록 안내하세요(Korea Reach가 키를 제공하지 않음):
```bash
# 1) https://developers.naver.com/apps/#/register 에서 앱 등록 (사용 API: '검색')
# 2) korea-reach configure naver-keys "CLIENT_ID CLIENT_SECRET"
```
> 에이전트는 키를 대신 발급할 수 없습니다. 사용자에게 위 링크로 발급을 요청하세요.

설치된 라이브러리로 검색(가장 간단):
```bash
python3 -c "
from korea_reach.channels.naver_search import NaverSearchChannel
from korea_reach.config import Config
import json
r = NaverSearchChannel().search('검색어', target='blog', display=10, config=Config())
print(json.dumps(r, ensure_ascii=False, indent=2))
"
# target: blog | news | cafearticle | kin | webkr | shop
# sort:   sim(정확도) | date(최신순)
```

또는 직접 API 호출:
```bash
curl -s "https://openapi.naver.com/v1/search/blog.json?query=검색어&display=10" \
  -H "X-Naver-Client-Id: $CLIENT_ID" \
  -H "X-Naver-Client-Secret: $CLIENT_SECRET"
```

## 통합검색 (권장) — 키워드 하나로 모든 채널

대부분의 "OO 검색해줘"는 이거 하나면 됩니다. 검색 가능한 모든 채널
(네이버·클리앙·뽐뿌·디시·에펨)을 병렬 조회합니다. 사용 불가 출처는
`skipped`에 사유가 표시되니, 그걸 사용자에게 안내하세요(네이버 키, 에펨 Chrome).

```bash
korea-reach search "검색어" --limit 5
korea-reach search "검색어" --source clien --source dcinside   # 특정 출처만
korea-reach search "검색어" --json                              # 구조화 출력
```
```python
python3 -c "
from korea_reach.search import search_all
import json
print(json.dumps(search_all('검색어', limit_per=5), ensure_ascii=False, indent=2))
"
```

## 개별 채널 키워드 검색 (라이브러리)

```bash
# 클리앙 통합검색 (서버 렌더링, 안정적)
python3 -c "
from korea_reach.channels import get_channel
import json
print(json.dumps(get_channel('clien').search('검색어', limit=10), ensure_ascii=False, indent=2))
"

# 뽐뿌 검색 (community 채널, 뽐뿌만 지원)
python3 -c "
from korea_reach.channels import get_channel
import json
print(json.dumps(get_channel('community').search('검색어', site='ppomppu', limit=10), ensure_ascii=False, indent=2))
"

# 디시인사이드 통합검색 (베스트에포트)
python3 -c "
from korea_reach.channels.dcinside import DcinsideChannel
from korea_reach.channels import get_channel
print(get_channel('web').read(DcinsideChannel.search_url('검색어')))
"
```

각 메서드는 `[{title, url, board}]` 목록을 반환합니다. **더쿠·인벤
검색은 JS 렌더링/봇 차단으로 지원하지 않습니다** — 글 URL 직접 읽기만
되거나, 네이버 검색으로 우회하세요.

## 에펨코리아 (사용자 Chrome 세션 필요)

에펨은 데이터센터 IP를 보안시스템/CAPTCHA로 막으므로, **사용자 본인 Chrome**에
붙어 접근합니다. 먼저 `korea-reach doctor`로 `fmkorea`가 `ok`인지 확인하세요.
`off`면 사용자에게 Chrome을 원격 디버깅으로 띄워 달라고 안내하세요:

```bash
pip install "korea-reach[browser]"
open -na "Google Chrome" --args \
    --remote-debugging-port=9222 --user-data-dir="$HOME/.korea-reach/chrome"
```

그 다음 검색→읽기 (둘 다 로그인 불필요):
```python
python3 -c "
from korea_reach.channels import get_channel
import json
fm = get_channel('fmkorea')
res = fm.search('검색어', limit=10)            # Google site:fmkorea.com로 글 발견
print(json.dumps(res, ensure_ascii=False, indent=2))
print(fm.read(res[0]['url']))                   # 본인 세션으로 본문 추출
"
```
> 에펨 내부 검색창은 로그인 필요 → Google site-search로 우회합니다. 탐지를 속이는
> 게 아니라 사람이 통과한 실제 세션을 읽는 방식입니다.

## 환경 점검

```bash
# 채널 가용성 + 각 플랫폼을 서비스하는 백엔드
korea-reach doctor --json
```

## 작업공간 규칙

**에이전트 작업 디렉터리에 파일을 만들지 마세요.** 임시 출력은 `/tmp/`,
영속 데이터는 `~/.korea-reach/` 를 쓰세요. 자격증명은
`~/.korea-reach/config.yaml`(권한 600)에만 저장됩니다.

## 채널 설정

설정이 필요한 채널은 다음으로 점검·설정하세요:
```bash
korea-reach doctor          # 무엇이 켜졌는지 확인
korea-reach configure ...   # 키 저장 (naver-keys / github-token / proxy)
```
