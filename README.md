# Korea Reach

> AI 에이전트(Claude Code, Cursor 등)에게 **한국 인터넷을 읽는 눈**을 달아줍니다.
> [Agent Reach](https://github.com/Panniantong/Agent-Reach)의 설계를 참고해 한국 플랫폼 중심으로 재구성한 프로젝트입니다.

Korea Reach는 콘텐츠를 직접 가져오지 않습니다. 플랫폼별 상위 도구(yt-dlp, gh CLI,
네이버 검색 API, Jina Reader)의 **선택·설치·진단·라우팅**만 담당하는 "능력 레이어"입니다.
설치 후 에이전트는 상위 도구를 직접 호출합니다.

## 빠른 시작

```bash
pip install -e .
korea-reach install       # 시스템 의존성 설치 + 채널 진단
korea-reach doctor        # 채널별 상태 확인
```

## 채널 구성

### Tier 0 — 설치 즉시 사용 (zero-config)
| 채널 | 백엔드 | 설명 |
|------|--------|------|
| `web` | Jina Reader | 임의의 웹페이지 (폴백) |
| `youtube` | yt-dlp | 한국 채널 자막/검색 |
| `github` | gh CLI | 저장소·코드·이슈·PR |
| `rss` | feedparser | 범용 RSS/Atom |
| `naver_blog` | RSS + Jina | 네이버 블로그 |
| `devblog` | RSS + Jina | velog·티스토리·브런치 |
| `clien` | RSS + Jina | 클리앙 |

### Tier 1 — 무료 키 필요
| 채널 | 백엔드 | 설명 |
|------|--------|------|
| `naver_search` | 네이버 검색 API | 블로그·뉴스·카페·지식iN·웹·쇼핑 통합검색 |

네이버 검색을 켜려면 무료 키를 발급하세요:
```bash
# https://developers.naver.com/apps/#/register 에서 CLIENT_ID/SECRET 발급
korea-reach configure naver-keys "CLIENT_ID CLIENT_SECRET"
```

### Tier 2 — 스크래핑 / 베스트에포트
| 채널 | 백엔드 | 설명 |
|------|--------|------|
| `dcinside` | Jina Reader | 디시인사이드 (통합검색 + 글 읽기) |
| `community` | Jina Reader | 더쿠·에펨코리아·인벤·뽐뿌 (읽기) + 뽐뿌 검색 |

> ⚠️ Tier 2는 사이트 봇 차단에 따라 실패할 수 있습니다. `doctor`가 가용성을 표시합니다.

### 키워드 검색 가능 채널 정리
| 채널 | 검색 메서드 | 비고 |
|------|------------|------|
| `naver_search` | `.search(q, target=...)` | 블로그·뉴스·카페·지식iN·웹·쇼핑 (무료 키) |
| `clien` | `.search(q)` | 통합검색, 서버 렌더링 ✅ |
| `community` | `.search(q, site="ppomppu")` | 뽐뿌만 지원. 에펨·더쿠·인벤은 차단 |
| `dcinside` | `.search_url(q)` + `read()` | 통합검색, 베스트에포트 |
| `github` | `gh search ...` | 상위 도구 |
| `youtube` | `yt-dlp "ytsearch10:q"` | 상위 도구 |

## 명령어

| 명령 | 설명 |
|------|------|
| `korea-reach install` | 시스템 의존성 설치 + 진단 |
| `korea-reach doctor` | 채널 상태 점검 (`--json` 지원) |
| `korea-reach configure <key> <value>` | 키 저장 (`naver-keys`, `github-token`, `proxy`) |
| `korea-reach skill --install` | 에이전트 스킬(SKILL.md)을 `~/.claude/skills/` 등에 설치 |
| `korea-reach uninstall` | 설정·토큰 제거 |

> 참고: `doctor`는 기본적으로 네이버 검색 키의 **존재만** 확인합니다(쿼터 미소모).
> 매번 실제 호출로 키 유효성까지 검증하려면 `~/.korea-reach/config.yaml`에
> `naver_verify_on_doctor: true`를 추가하세요.

## 설정·보안

- 자격증명은 로컬 `~/.korea-reach/config.yaml` 에 **권한 600**으로 저장됩니다.
- 작업 디렉터리에는 토큰을 저장하지 않습니다.

## 제외된 것

원본 Agent Reach 대비 다음을 걷어냈습니다:
- **중국 플랫폼**: Bilibili, 샤오훙슈, 쉐치우, 샤오위저우
- **해외 SNS**: Twitter/X, Reddit, LinkedIn (한국 전용 방침)

## 브라우저 세션 백엔드 (선택, 차단 사이트용)

에펨코리아·더쿠처럼 데이터센터 IP(Jina)를 봇으로 보고 **보안 시스템/CAPTCHA**로
막는 사이트는, **사용자 본인 Chrome 세션**에 CDP로 붙어 읽습니다. 탐지를 우회·무력화하는
게 아니라, 사람이 직접 로그인·CAPTCHA를 통과한 실제 세션을 그대로 읽는 정공법입니다.

설치:
```bash
pip install "korea-reach[browser]"
playwright install chromium
```

사용 (1회): 평소 쓰는 Chrome을 원격 디버깅으로 띄우고, 막히던 사이트를 직접 한 번 열어 둡니다.
```bash
# macOS 예시
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
    --remote-debugging-port=9222 --user-data-dir="$HOME/.korea-reach/chrome"
```
그 다음 read에서 브라우저 백엔드를 지정:
```python
from korea_reach.channels import get_channel
# backend: "jina"(기본) | "browser"(강제) | "auto"(차단 시 자동 승격)
get_channel("community").read("https://www.fmkorea.com/12345", backend="browser")
```
> ⚠️ 사이트에 따라 본인 브라우저(비헤드리스·로그인·신뢰 IP)라도 차단이 강할 수 있습니다.
> 가장 확실한 우회는 여전히 **네이버 검색**입니다.

## 향후 (Tier 3, 현재 제외)

블라인드·쿠팡·당근마켓·네이버 카페는 인증/봇차단이 강해 이번 버전에서 제외했습니다.
쿠키 기반 접근이 필요해 별도 설계가 필요합니다.

## 크레딧 / 원본 출처

이 프로젝트는 [**Agent Reach**](https://github.com/Panniantong/Agent-Reach)(© 2025 Agent Eyes, MIT)를
참고·각색한 **파생 프로젝트**입니다. 핵심 아키텍처("능력 레이어", 채널/probe/doctor 구조)와
일부 모듈(`probe.py`, `config.py`, `channels/base.py`, `doctor.py`)은 원본을 한국어로
번역·각색했습니다. 원저작자에게 감사드립니다.

## 라이선스

MIT. 원본 Agent Reach(MIT)의 저작권 표시를 [`LICENSE`](LICENSE)에 보존했습니다.
