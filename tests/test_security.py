# -*- coding: utf-8 -*-
"""보안 강화 항목 회귀 테스트 (스킴 allowlist + config 권한)."""

import stat
import sys

import pytest

from korea_reach.config import Config
from korea_reach.utils.jina import normalize_url

# ── L3: URL 스킴 allowlist ──────────────────────────────

@pytest.mark.parametrize("bad", [
    "file:///etc/passwd",
    "ftp://internal/secret",
    "gopher://10.0.0.1",
    "data:text/html,<script>",
    "  ",
    "",
])
def test_normalize_url_rejects_dangerous_schemes(bad):
    with pytest.raises(ValueError):
        normalize_url(bad)


@pytest.mark.parametrize("good,expected", [
    ("https://blog.naver.com/x", "https://blog.naver.com/x"),
    ("http://example.com", "http://example.com"),
    ("example.com/path", "https://example.com/path"),  # 스킴 없으면 https 보정
])
def test_normalize_url_accepts_http(good, expected):
    assert normalize_url(good) == expected


def test_normalize_url_scheme_case_insensitive():
    # FILE:// 처럼 대문자 스킴도 거부되어야 한다.
    with pytest.raises(ValueError):
        normalize_url("FILE:///etc/passwd")


# ── L1/L2: config 파일·디렉터리 권한 ────────────────────

@pytest.mark.skipif(sys.platform == "win32", reason="POSIX 권한 전용")
def test_config_file_is_0600(tmp_path):
    cfg = Config(config_path=tmp_path / "sub" / "config.yaml")
    cfg.set("github_token", "secret")
    mode = (tmp_path / "sub" / "config.yaml").stat().st_mode
    # 그룹/기타 사용자 읽기 권한이 없어야 한다.
    assert not (mode & (stat.S_IRGRP | stat.S_IROTH | stat.S_IWGRP | stat.S_IWOTH))


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX 권한 전용")
def test_config_dir_is_0700(tmp_path):
    cfg_dir = tmp_path / "kr"
    Config(config_path=cfg_dir / "config.yaml")
    mode = cfg_dir.stat().st_mode
    assert not (mode & (stat.S_IRGRP | stat.S_IROTH | stat.S_IXGRP | stat.S_IXOTH))


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX 권한 전용")
def test_config_tightens_preexisting_wide_perms(tmp_path):
    # 넓은 권한(0644)으로 미리 존재하던 파일도 save 후 0600으로 좁혀져야 한다.
    path = tmp_path / "config.yaml"
    path.write_text("github_token: old\n")
    path.chmod(0o644)
    cfg = Config(config_path=path)
    cfg.set("github_token", "new")
    mode = path.stat().st_mode
    assert not (mode & (stat.S_IRGRP | stat.S_IROTH))
