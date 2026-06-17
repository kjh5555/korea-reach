# -*- coding: utf-8 -*-
"""Korea Reach 설정 관리.

설정은 ~/.korea-reach/config.yaml 에 저장됩니다.
최초 사용 시 디렉터리를 자동 생성합니다.
"""

import os
from pathlib import Path
from typing import Any, Optional

import yaml


class Config:
    """Korea Reach 설정을 관리합니다."""

    CONFIG_DIR = Path.home() / ".korea-reach"
    CONFIG_FILE = CONFIG_DIR / "config.yaml"

    # 기능 → 필요한 설정 키
    FEATURE_REQUIREMENTS = {
        "naver_search": ["naver_client_id", "naver_client_secret"],
        "github_token": ["github_token"],
    }

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = Path(config_path) if config_path else self.CONFIG_FILE
        self.config_dir = self.config_path.parent
        self.data: dict = {}
        self._ensure_dir()
        self.load()

    def _ensure_dir(self):
        """설정 디렉터리가 없으면 생성합니다(소유자 전용 0700).

        자격증명이 담기는 디렉터리이므로 다른 사용자가 탐색할 수 없도록
        0700으로 강제합니다. mkdir의 mode는 umask에 깎이고 생성 시에만
        적용되므로, 생성 후 chmod로 기존 디렉터리까지 좁힙니다.
        """
        self.config_dir.mkdir(parents=True, exist_ok=True)
        # Windows 등 POSIX 권한이 의미 없는 환경에서는 조용히 무시.
        try:
            self.config_dir.chmod(0o700)
        except OSError:
            pass

    def load(self):
        """YAML 파일에서 설정을 읽어옵니다."""
        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                self.data = yaml.safe_load(f) or {}
        else:
            self.data = {}

    def save(self):
        """설정을 YAML 파일에 저장합니다."""
        self._ensure_dir()
        # 자격증명이 잠깐이라도 다른 사용자에게 노출되지 않도록
        # 처음부터 0o600 권한으로 파일을 생성합니다.
        try:
            import stat
            fd = os.open(
                str(self.config_path),
                os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
                stat.S_IRUSR | stat.S_IWUSR,  # 0o600
            )
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                yaml.dump(self.data, f, default_flow_style=False, allow_unicode=True)
        except OSError:
            # Windows 등 os.open 플래그가 완전히 지원되지 않는 환경 대비.
            with open(self.config_path, "w", encoding="utf-8") as f:
                yaml.dump(self.data, f, default_flow_style=False, allow_unicode=True)
        # os.open의 mode는 파일을 새로 만들 때만 적용됩니다. 기존 파일이
        # 더 넓은 권한(예: 0644)으로 있었다면 위 쓰기로는 좁혀지지 않으므로,
        # 매 저장마다 chmod로 0o600을 보장합니다.
        try:
            os.chmod(self.config_path, 0o600)
        except OSError:
            pass

    def get(self, key: str, default: Any = None) -> Any:
        """설정 값을 가져옵니다. 환경변수(대문자)도 함께 확인합니다."""
        if key in self.data:
            return self.data[key]
        env_val = os.environ.get(key.upper())
        if env_val:
            return env_val
        return default

    def set(self, key: str, value: Any):
        """설정 값을 저장합니다."""
        self.data[key] = value
        self.save()

    def delete(self, key: str):
        """설정 키를 삭제합니다."""
        self.data.pop(key, None)
        self.save()

    def is_configured(self, feature: str) -> bool:
        """해당 기능에 필요한 설정이 모두 있는지 확인합니다."""
        required = self.FEATURE_REQUIREMENTS.get(feature, [])
        return all(self.get(k) for k in required)

    def get_configured_features(self) -> dict:
        """모든 선택 기능의 설정 상태를 반환합니다."""
        return {
            feature: self.is_configured(feature)
            for feature in self.FEATURE_REQUIREMENTS
        }

    def to_dict(self) -> dict:
        """설정을 dict로 반환합니다 (민감 값은 마스킹)."""
        masked = {}
        for k, v in self.data.items():
            if any(s in k.lower() for s in ("key", "token", "secret", "password", "proxy")):
                masked[k] = f"{str(v)[:8]}..." if v else None
            else:
                masked[k] = v
        return masked
