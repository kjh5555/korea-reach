# -*- coding: utf-8 -*-
"""보안 강화 항목 회귀 테스트 (스킴 allowlist + config 권한)."""

import stat
import sys

import pytest

from korea_reach.config import Config
from korea_reach.utils.jina import build_jina_url, normalize_url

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


def test_build_jina_url_encodes_korean():
    """한글 URL은 percent-encoding되어 ASCII-안전해야 한다(urllib 호환).

    회귀: 한글 경로 URL이 urllib에서 UnicodeEncodeError로 깨지던 버그.
    """
    out = build_jina_url("https://ko.wikipedia.org/wiki/대한민국")
    out.encode("ascii")  # 비ASCII가 남아 있으면 여기서 예외
    assert "%EB" in out  # '대' UTF-8 첫 바이트
    assert out.startswith("https://r.jina.ai/https://ko.wikipedia.org/wiki/")


def test_build_jina_url_preserves_structure():
    """쿼리스트링·슬래시 등 URL 구조 문자는 보존되어야 한다."""
    out = build_jina_url("https://m.blog.naver.com/id/123?from=rss")
    assert out == "https://r.jina.ai/https://m.blog.naver.com/id/123?from=rss"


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
