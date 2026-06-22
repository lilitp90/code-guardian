"""Tests for the git URL classification helpers."""

from __future__ import annotations

import pytest

from code_guardian.adapters.git import is_remote_url, repo_name_from_url


@pytest.mark.parametrize(
    "target",
    [
        "https://github.com/OWASP/NodeGoat",
        "http://example.com/x.git",
        "git@github.com:OWASP/NodeGoat.git",
        "ssh://git@host/org/repo.git",
        "org/repo.git",
    ],
)
def test_remote_urls_detected(target: str) -> None:
    assert is_remote_url(target) is True


@pytest.mark.parametrize(
    "target",
    ["/tmp/uwscan", "./local/path", "relative/dir", "."],
)
def test_local_paths_not_remote(target: str) -> None:
    assert is_remote_url(target) is False


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://github.com/OWASP/NodeGoat.git", "NodeGoat"),
        ("https://github.com/OWASP/NodeGoat", "NodeGoat"),
        ("git@github.com:OWASP/NodeGoat.git", "NodeGoat"),
        ("https://github.com/OWASP/NodeGoat/", "NodeGoat"),
    ],
)
def test_repo_name_from_url(url: str, expected: str) -> None:
    assert repo_name_from_url(url) == expected
