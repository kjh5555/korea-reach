# -*- coding: utf-8 -*-
"""상위 명령어를 가볍게 실제 실행해 보는 probe.

shutil.which() 만으로는 구분되지 않는 세 가지 실패 모드를 구분합니다:
  - missing: 명령어가 PATH에 없음
  - broken: 명령어는 있으나 실행 불가 — 시스템 파이썬 업그레이드 후
    venv shebang이 깨진 경우가 대표적(pipx/uv tool 설치가 이렇게 깨짐:
    which()는 shim을 찾지만 exec가 shim 자신을 가리키며 실패)
  - timeout/error: 명령어는 실행되나 비정상 동작

채널은 check() 안에서 probe_command()를 사용해 단순 파일 존재가 아니라
실제 health를 doctor에 보고합니다.
"""

import shutil
import subprocess
from dataclasses import dataclass
from typing import Optional, Sequence

from korea_reach.utils.process import utf8_subprocess_env

#: 셸이 "있지만 실행 불가" / "없음"에 쓰는 종료 코드.
_BROKEN_EXIT_CODES = (126, 127)


@dataclass
class ProbeResult:
    status: str  # "ok" | "missing" | "broken" | "timeout" | "error"
    output: str = ""
    hint: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def reinstall_hint(package: str) -> str:
    """깨진(stale-venv) CLI 설치를 위한 처방."""
    return (
        f"명령어는 있으나 실행할 수 없습니다 — 보통 시스템 파이썬 업그레이드 후 "
        f"venv 인터프리터가 사라진 경우입니다. 재설치로 해결됩니다:\n"
        f"  uv tool install --force {package}\n"
        f"또는: pipx reinstall {package}"
    )


def probe_command(
    cmd: str,
    args: Sequence[str] = ("--version",),
    timeout: int = 10,
    retries: int = 0,
    package: Optional[str] = None,
) -> ProbeResult:
    """`cmd *args`를 실제 실행하고 결과를 분류합니다.

    부수효과 없는(version/status) health probe 전용입니다: retries는
    동일 명령을 백오프 없이 재실행하므로 비멱등 명령에는 쓰지 마세요.

    package: 깨진 설치 처방에 쓸 pip/pipx 패키지명(기본값은 cmd).
    """
    path = shutil.which(cmd)
    if not path:
        return ProbeResult("missing")

    last: Optional[ProbeResult] = None
    for _ in range(retries + 1):
        last = _run_once(path, args, timeout, package or cmd)
        if last.ok:
            return last
        # missing/broken은 재시도로 낫지 않음 — 일시적(timeout/error)만 재시도 가치
        if last.status in ("missing", "broken"):
            return last
    return last


def _run_once(path: str, args: Sequence[str], timeout: int, package: str) -> ProbeResult:
    try:
        r = subprocess.run(
            [path, *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=utf8_subprocess_env(),
        )
    except FileNotFoundError:
        return ProbeResult("broken", hint=reinstall_hint(package))
    except OSError:
        return ProbeResult("broken", hint=reinstall_hint(package))
    except subprocess.TimeoutExpired:
        return ProbeResult("timeout", hint=f"`{path}` 응답 시간 초과(>{timeout}s)")

    if r.returncode in _BROKEN_EXIT_CODES:
        return ProbeResult("broken", hint=reinstall_hint(package))

    output = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        return ProbeResult("error", output=output.strip())
    return ProbeResult("ok", output=output.strip())
