"""Tests for GitHub popularity parsing and fail-soft behaviour.

No real network calls are made; the urlopen layer is monkeypatched.
"""

from __future__ import annotations

import io
import json
import urllib.error
from typing import Any

import pytest

from code_guardian.adapters import github
from code_guardian.adapters.github import fetch_popularity, owner_repo_from_url


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://github.com/OWASP/NodeGoat", ("OWASP", "NodeGoat")),
        ("https://github.com/OWASP/NodeGoat.git", ("OWASP", "NodeGoat")),
        ("git@github.com:OWASP/NodeGoat.git", ("OWASP", "NodeGoat")),
        ("https://github.com/OWASP/NodeGoat/", ("OWASP", "NodeGoat")),
    ],
)
def test_owner_repo_parsing(url: str, expected: tuple[str, str]) -> None:
    assert owner_repo_from_url(url) == expected


@pytest.mark.parametrize("url", [None, "", "https://gitlab.com/x/y", "/tmp/local"])
def test_owner_repo_none_for_non_github(url: str | None) -> None:
    assert owner_repo_from_url(url) is None


def test_non_github_url_fails_soft() -> None:
    pop = fetch_popularity("https://gitlab.com/x/y")
    assert pop.fetched_ok is False
    assert pop.stars is None


def test_successful_fetch(monkeypatch: pytest.MonkeyPatch) -> None:
    body = json.dumps({"stargazers_count": 2100, "forks_count": 1800}).encode()

    class _Resp(io.BytesIO):
        def __enter__(self) -> _Resp:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    def fake_urlopen(req: Any, timeout: float = 0) -> _Resp:  # noqa: ARG001
        return _Resp(body)

    monkeypatch.setattr(github.urllib.request, "urlopen", fake_urlopen)
    pop = fetch_popularity("https://github.com/OWASP/NodeGoat")
    assert pop.fetched_ok is True
    assert pop.stars == 2100
    assert pop.forks == 1800


def test_http_error_fails_soft(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_urlopen(req: Any, timeout: float = 0) -> Any:  # noqa: ARG001
        raise urllib.error.HTTPError("u", 403, "rate limited", {}, None)  # type: ignore[arg-type]

    monkeypatch.setattr(github.urllib.request, "urlopen", fake_urlopen)
    pop = fetch_popularity("https://github.com/OWASP/NodeGoat")
    assert pop.fetched_ok is False


def test_network_error_fails_soft(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_urlopen(req: Any, timeout: float = 0) -> Any:  # noqa: ARG001
        raise urllib.error.URLError("no network")

    monkeypatch.setattr(github.urllib.request, "urlopen", fake_urlopen)
    pop = fetch_popularity("https://github.com/OWASP/NodeGoat")
    assert pop.fetched_ok is False
