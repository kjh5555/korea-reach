# -*- coding: utf-8 -*-
"""
Korea Reach CLI — 설치 / 진단 / 설정 도구.

사용 예:
    korea-reach install --env=auto
    korea-reach doctor
    korea-reach configure naver-keys "CLIENT_ID CLIENT_SECRET"
    korea-reach configure github-token ghp_xxx
"""

import argparse
import json
import os
import sys

from korea_reach import __version__


def _configure_logging(verbose: bool = False):
    """--verbose가 아니면 loguru 출력을 억제합니다."""
    try:
        from loguru import logger
    except ImportError:
        return
    logger.remove()
    if verbose:
        logger.add(sys.stderr, level="INFO")


def main():
    parser = argparse.ArgumentParser(
        prog="korea-reach",
        description="AI 에이전트에게 한국 인터넷을 읽는 눈을 달아줍니다",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="디버그 로그 표시")
    parser.add_argument("--version", action="version", version=f"Korea Reach v{__version__}")
    sub = parser.add_subparsers(dest="command", help="사용 가능한 명령")

    # ── install ──
    p_install = sub.add_parser("install", help="시스템 의존성 설치 + 진단")
    p_install.add_argument("--env", choices=["local", "server", "auto"], default="auto",
                           help="환경: local, server, 또는 자동 감지")
    p_install.add_argument("--safe", action="store_true",
                           help="안전 모드: 자동 시스템 변경 없이 필요한 것만 안내")
    p_install.add_argument("--dry-run", action="store_true",
                           help="아무 것도 변경하지 않고 수행할 작업만 표시")

    # ── configure ──
    p_conf = sub.add_parser("configure", help="설정 값 저장")
    p_conf.add_argument("key", nargs="?", default=None,
                        choices=["proxy", "github-token", "naver-keys"],
                        help="설정할 항목")
    p_conf.add_argument("value", nargs="*", help="저장할 값")

    # ── doctor ──
    p_doctor = sub.add_parser("doctor", help="채널 가용성 점검")
    p_doctor.add_argument("--json", action="store_true",
                          help="텍스트 리포트 대신 기계가 읽는 JSON 출력")

    # ── search ──
    p_search = sub.add_parser("search", help="키워드로 모든 채널 통합검색")
    p_search.add_argument("keyword", help="검색할 키워드")
    p_search.add_argument("--limit", type=int, default=5, help="출처별 결과 수 (기본 5)")
    p_search.add_argument("--source", action="append", default=None,
                          help="특정 출처만 (반복 가능: --source clien --source dcinside)")
    p_search.add_argument("--json", action="store_true", help="JSON 출력")

    # ── uninstall ──
    p_uninstall = sub.add_parser("uninstall", help="Korea Reach 설정과 토큰 제거")
    p_uninstall.add_argument("--dry-run", action="store_true",
                             help="제거 대상만 표시하고 실제로는 변경하지 않음")

    # ── skill ──
    p_skill = sub.add_parser("skill", help="에이전트 스킬(SKILL.md) 설치/제거")
    g_skill = p_skill.add_mutually_exclusive_group(required=True)
    g_skill.add_argument("--install", action="store_true",
                         help="SKILL.md를 에이전트 스킬 디렉터리에 설치")
    g_skill.add_argument("--uninstall", action="store_true",
                         help="설치된 SKILL.md 제거")

    sub.add_parser("version", help="버전 표시")

    args = parser.parse_args()
    _configure_logging(getattr(args, "verbose", False))

    if not args.command:
        parser.print_help()
        sys.exit(0)

    if args.command == "version":
        print(f"Korea Reach v{__version__}")
    elif args.command == "doctor":
        _cmd_doctor(args)
    elif args.command == "search":
        _cmd_search(args)
    elif args.command == "install":
        _cmd_install(args)
    elif args.command == "configure":
        _cmd_configure(args)
    elif args.command == "uninstall":
        _cmd_uninstall(args)
    elif args.command == "skill":
        _cmd_skill(args)


# ── 명령 핸들러 ────────────────────────────────


def _detect_environment() -> str:
    """로컬 PC인지 서버인지 자동 감지."""
    indicators = 0
    if os.environ.get("SSH_CONNECTION") or os.environ.get("SSH_CLIENT"):
        indicators += 2
    if os.path.exists("/.dockerenv") or os.path.exists("/run/.containerenv"):
        indicators += 2
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY") \
            and sys.platform.startswith("linux"):
        indicators += 1
    return "server" if indicators >= 2 else "local"


def _cmd_install(args):
    """시스템 의존성을 설치하고 채널을 점검합니다."""
    import shutil
    import subprocess

    from korea_reach.config import Config
    from korea_reach.doctor import check_all, format_report

    dry_run = args.dry_run
    safe_mode = args.safe

    config = Config()
    print()
    print("Korea Reach 설치 프로그램")
    print("=" * 40)

    os.makedirs(os.path.expanduser("~/.korea-reach/tools"), exist_ok=True)

    env = args.env if args.env != "auto" else _detect_environment()
    print(f"환경: {'서버/VPS' if env == 'server' else '로컬 컴퓨터'} (자동 감지)")
    print()

    if dry_run:
        print("DRY RUN — 수행할 작업만 표시(변경 없음)")
    if safe_mode:
        print("SAFE MODE — 자동 시스템 변경 생략")

    # ── 시스템 의존성 점검 ──
    print()
    print("시스템 의존성 점검 중...")
    deps = [
        ("gh", "GitHub CLI", "brew install gh  (또는 https://cli.github.com)"),
        ("yt-dlp", "YouTube 다운로더", "pip install yt-dlp"),
    ]
    for cmd, label, hint in deps:
        if shutil.which(cmd):
            print(f"  ✅ {label} 설치됨")
        elif dry_run or safe_mode:
            print(f"  -- {label} 없음 → 설치: {hint}")
        else:
            print(f"  -- {label} 없음. 설치: {hint}")

    # yt-dlp는 pip 의존성이라 자동 설치 시도(안전 모드 제외)
    if not shutil.which("yt-dlp") and not dry_run and not safe_mode:
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "yt-dlp"],
                           capture_output=True, timeout=180)
            if shutil.which("yt-dlp"):
                print("  ✅ yt-dlp 설치됨")
        except Exception:
            print("  [!] yt-dlp 자동 설치 실패. 수동: pip install yt-dlp")

    # ── 채널 점검 ──
    if not dry_run:
        print()
        print("채널 점검 중...")
        results = check_all(config)
        ok = sum(1 for r in results.values() if r["status"] == "ok")
        total = len(results)
        print()
        print(format_report(results))
        print()
        print(f"✅ 설치 완료! {ok}/{total} 개 채널 사용 가능.")
        print()
        print("네이버 검색을 켜려면 키를 직접 발급받으세요(무료, Korea Reach가 제공하지 않음):")
        print("  1) https://developers.naver.com/apps/#/register 에서 앱 등록 (사용 API: '검색')")
        print("  2) korea-reach configure naver-keys \"CLIENT_ID CLIENT_SECRET\"")
    else:
        print()
        print("Dry run 완료. 변경된 것은 없습니다.")


def _cmd_configure(args):
    """설정 값을 저장합니다."""
    from korea_reach.config import Config

    config = Config()

    if not args.key:
        print("사용법: korea-reach configure <key> <value>")
        print("  사용 가능: proxy, github-token, naver-keys")
        return

    value = " ".join(args.value) if args.value else ""
    if not value:
        print(f"{args.key} 값이 필요합니다.")
        return

    if args.key == "proxy":
        config.set("proxy", value)
        print("✅ 프록시 저장됨 (에이전트가 제한된 네트워크에서 HTTP(S)_PROXY로 사용)")

    elif args.key == "github-token":
        config.set("github_token", value)
        print("✅ GitHub 토큰 저장됨!")

    elif args.key == "naver-keys":
        parts = value.split()
        if len(parts) != 2:
            print("[X] CLIENT_ID와 CLIENT_SECRET 두 값이 필요합니다.")
            print("   키는 직접 발급받으세요(무료): https://developers.naver.com/apps/#/register")
            print('   사용법: korea-reach configure naver-keys "CLIENT_ID CLIENT_SECRET"')
            return
        config.set("naver_client_id", parts[0])
        config.set("naver_client_secret", parts[1])
        print("✅ 네이버 검색 API 키 저장됨!")
        print("   확인: korea-reach doctor")


def _cmd_search(args):
    """키워드로 모든 채널을 통합검색해 출처별로 출력합니다."""
    from korea_reach.search import search_all

    report = search_all(args.keyword, limit_per=args.limit, sources=args.source)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    try:
        from rich import print as rprint
    except ImportError:
        rprint = print

    total = sum(len(v) for v in report["results"].values())
    rprint(f"[bold cyan]통합검색: '{report['keyword']}'[/bold cyan] — {total}건")
    for src, items in report["results"].items():
        rprint(f"\n[bold]── {src} ({len(items)}) ──[/bold]")
        for it in items:
            title = it.get("title", "")[:60]
            rprint(f"  • {title}")
            rprint(f"    [dim]{it.get('url','')}[/dim]")
    if report["skipped"]:
        rprint("\n[yellow]건너뜀:[/yellow]")
        for src, why in report["skipped"].items():
            rprint(f"  - {src}: {why}")
    if report["errors"]:
        rprint("\n[red]오류:[/red]")
        for src, why in report["errors"].items():
            rprint(f"  - {src}: {why}")


def _cmd_doctor(args=None):
    from korea_reach.config import Config
    from korea_reach.doctor import check_all, format_report
    try:
        from rich import print as rprint
    except ImportError:
        rprint = print

    config = Config()
    results = check_all(config)

    if args is not None and getattr(args, "json", False):
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return

    rprint(format_report(results))


#: 에이전트별 스킬 디렉터리(존재하는 곳에 모두 설치). 우선순위: .agents > claude
_SKILL_DIRS = [
    ("~/.agents/skills", "Agent"),
    ("~/.claude/skills", "Claude Code"),
]


def _skill_source() -> str:
    """패키지에 동봉된 SKILL.md 내용을 읽어옵니다(editable 설치 폴백 포함)."""
    try:
        import importlib.resources as ir
        return ir.files("korea_reach").joinpath("skill", "SKILL.md").read_text(encoding="utf-8")
    except Exception:
        from pathlib import Path
        return (Path(__file__).resolve().parent / "skill" / "SKILL.md").read_text(encoding="utf-8")


def _cmd_skill(args):
    """SKILL.md를 에이전트 스킬 디렉터리에 설치/제거합니다."""
    import shutil

    if args.uninstall:
        removed = False
        for d, label in _SKILL_DIRS:
            target = os.path.join(os.path.expanduser(d), "korea-reach")
            if os.path.isdir(target):
                try:
                    if os.path.islink(target):
                        os.unlink(target)
                    else:
                        shutil.rmtree(target)
                    print(f"  {label} 스킬 제거됨: {target}")
                    removed = True
                except Exception as e:
                    print(f"  {target} 제거 실패: {e}")
        if not removed:
            print("  설치된 스킬이 없습니다.")
        return

    # --install
    try:
        skill_md = _skill_source()
    except Exception as e:
        print(f"[X] SKILL.md를 읽을 수 없습니다: {e}")
        return

    installed = False
    for d, label in _SKILL_DIRS:
        base = os.path.expanduser(d)
        # 에이전트 스킬 루트가 이미 있는 곳에만 설치(없으면 건너뜀)
        if not os.path.isdir(base):
            continue
        target = os.path.join(base, "korea-reach")
        try:
            os.makedirs(target, exist_ok=True)
            with open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(skill_md)
            print(f"  {label} 스킬 설치됨: {target}")
            installed = True
        except Exception as e:
            print(f"  {label} 스킬 설치 실패: {e}")

    if not installed:
        # 알려진 스킬 루트가 없으면 ~/.agents/skills 에 기본 생성
        target = os.path.expanduser("~/.agents/skills/korea-reach")
        try:
            os.makedirs(target, exist_ok=True)
            with open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(skill_md)
            print(f"  스킬 설치됨: {target}")
        except Exception as e:
            print(f"  [X] 스킬 설치 실패: {e}")
            print("  팁: ~/.claude/skills/ 또는 ~/.agents/skills/ 를 먼저 만드세요.")


def _cmd_uninstall(args):
    """Korea Reach 설정과 토큰을 제거합니다."""
    import shutil

    dry_run = args.dry_run
    print()
    print("Korea Reach 제거 프로그램")
    print("=" * 40)

    config_dir = os.path.expanduser("~/.korea-reach")
    if os.path.isdir(config_dir):
        if dry_run:
            print(f"[dry-run] 설정 디렉터리 제거 예정: {config_dir}")
            print("          (config.yaml 의 모든 토큰/키 포함)")
        else:
            try:
                shutil.rmtree(config_dir)
                print(f"  설정 디렉터리 제거됨: {config_dir}")
            except Exception as e:
                print(f"  {config_dir} 제거 실패: {e}")
    else:
        print(f"  설정 디렉터리 없음(이미 깨끗함): {config_dir}")

    print()
    if dry_run:
        print("Dry run 완료. 변경된 것은 없습니다.")
    else:
        print("선택: Korea Reach 패키지 자체 제거 → pip uninstall korea-reach")


if __name__ == "__main__":
    main()
