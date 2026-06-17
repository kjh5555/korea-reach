# -*- coding: utf-8 -*-
"""환경 health 체커 — 채널이 직접 동작합니다.

각 채널이 자신을 점검하는 방법을 알고 있습니다. Doctor는 결과를 모읍니다.
"""

from typing import Dict

from korea_reach.channels import get_all_channels
from korea_reach.config import Config


def check_all(config: Config) -> Dict[str, dict]:
    """모든 채널을 점검하고 상태 dict를 반환합니다.

    채널 하나가 오작동해도 전체 리포트가 무너지면 안 되므로,
    채널별 예외는 status="error"로 격하됩니다.
    """
    results = {}
    for ch in get_all_channels():
        try:
            status, message = ch.check(config)
            active = getattr(ch, "active_backend", None)
        except Exception as e:  # noqa: BLE001 — doctor는 어떤 채널 예외에도 살아남아야 함
            # 채널은 레지스트리 싱글턴: 이전 점검의 stale active_backend가
            # 에러 결과로 새어나오지 않도록 합니다.
            status, message, active = "error", f"점검 중 예외: {e}", None
        results[ch.name] = {
            "status": status,
            "name": ch.description,
            "message": message,
            "tier": ch.tier,
            "backends": ch.backends,
            "active_backend": active,
        }
    return results


def _name_msg(r: dict, escape) -> str:
    """채널 한 줄을 렌더링; 선택지가 있으면 현재 백엔드를 표시."""
    text = f"[bold]{escape(r['name'])}[/bold] — {escape(r['message'])}"
    active = r.get("active_backend")
    if active and len(r.get("backends", [])) > 1:
        text += f" [dim](현재 백엔드: {escape(active)})[/dim]"
    return text


def format_report(results: Dict[str, dict]) -> str:
    """결과를 읽기 쉬운 텍스트 리포트로 포맷팅(Rich 마크업 포함)."""
    try:
        from rich.markup import escape
    except ImportError:
        def escape(x):
            return x

    lines = []
    lines.append("[bold cyan]Korea Reach 상태[/bold cyan]")
    lines.append("[cyan]" + "=" * 40 + "[/cyan]")
    lines.append("범례: [green]✅[/green] 사용 가능  [yellow][!][/yellow] 설치됨·설정/로그인 필요  [red][X][/red] 미설치")

    ok_count = sum(1 for r in results.values() if r["status"] == "ok")
    total = len(results)

    # Tier 0 — 설치 즉시
    lines.append("")
    lines.append("[bold]✅ 설치 즉시 사용:[/bold]")
    for key, r in results.items():
        if r["tier"] == 0:
            name_msg = _name_msg(r, escape)
            if r["status"] == "ok":
                lines.append(f"  [green]✅[/green] {name_msg}")
            elif r["status"] == "warn":
                lines.append(f"  [yellow][!][/yellow]  {name_msg}")
            elif r["status"] in ("off", "error"):
                lines.append(f"  [red][X][/red]  {name_msg}")

    # Tier 1 — 무료 키 / 로그인 필요
    tier1 = {k: r for k, r in results.items() if r["tier"] == 1}
    tier1_active = {k: r for k, r in tier1.items() if r["status"] == "ok"}
    tier1_inactive = {k: r for k, r in tier1.items() if r["status"] != "ok"}
    if tier1_active:
        lines.append("")
        lines.append("[bold]선택 채널 (설정됨):[/bold]")
        for key, r in tier1_active.items():
            lines.append(f"  [green]✅[/green] {_name_msg(r, escape)}")

    # Tier 2 — 스크래핑 / 베스트에포트
    tier2 = {k: r for k, r in results.items() if r["tier"] == 2}
    tier2_active = {k: r for k, r in tier2.items() if r["status"] == "ok"}
    tier2_inactive = {k: r for k, r in tier2.items() if r["status"] != "ok"}
    if tier2_active:
        lines.append("")
        lines.append("[bold]커뮤니티/스크래핑 채널 (베스트에포트):[/bold]")
        for key, r in tier2_active.items():
            lines.append(f"  [green]✅[/green] {_name_msg(r, escape)}")

    lines.append("")
    status_color = "green" if ok_count == total else ("yellow" if ok_count > 0 else "red")
    lines.append(f"상태: [{status_color}]{ok_count}/{total}[/{status_color}] 개 채널 사용 가능")

    # 비활성 선택 채널은 한 줄로 요약
    all_inactive = list(tier1_inactive.values()) + list(tier2_inactive.values())
    if all_inactive:
        names = [r["name"] for r in all_inactive]
        lines.append(
            f"아직 {len(names)}개 선택 채널을 더 켤 수 있습니다 ({'、'.join(names)}). "
            "에이전트에게 「XXX 설정해줘」라고 말하세요."
        )

    # 브라우저 세션 백엔드(선택) 가용성 — 차단 사이트용
    try:
        from korea_reach.backends import browser_available
        lines.append("")
        if browser_available():
            lines.append("[dim]브라우저 백엔드(Playwright): ✅ 설치됨 — 차단 사이트에 backend='browser' 사용 가능[/dim]")
        else:
            lines.append("[dim]브라우저 백엔드(Playwright): 미설치(선택) — 에펨/더쿠 등 차단 사이트가 필요하면 "
                         "pip install \"korea-reach[browser]\"[/dim]")
    except Exception:
        pass

    # 보안 점검: 설정 파일 권한 (Unix 한정)
    import stat
    import sys

    config_path = Config.CONFIG_DIR / "config.yaml"
    if config_path.exists() and sys.platform != "win32":
        try:
            mode = config_path.stat().st_mode
            if mode & (stat.S_IRGRP | stat.S_IROTH):
                lines.append("")
                lines.append(
                    "[bold red][!]  보안 경고: config.yaml 권한이 너무 넓습니다(다른 사용자가 읽을 수 있음)[/bold red]"
                )
                lines.append("   수정: chmod 600 ~/.korea-reach/config.yaml")
        except OSError:
            pass

    return "\n".join(lines)
