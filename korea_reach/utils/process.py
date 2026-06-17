# -*- coding: utf-8 -*-
"""크로스플랫폼 텍스트 처리를 위한 subprocess 헬퍼."""

from __future__ import annotations

import os
from collections.abc import Mapping

UTF8_ENV = {
    "PYTHONUTF8": "1",
    "PYTHONIOENCODING": "utf-8",
}


def utf8_subprocess_env(base: Mapping[str, str] | None = None) -> dict[str, str]:
    """Python 자식 프로세스를 UTF-8 모드로 강제하는 환경을 반환합니다."""
    env = dict(base or os.environ)
    env.update(UTF8_ENV)
    return env
