"""Tests for the popularity provider registry (host dispatch).

The registry is the open/closed seam: it routes a repo URL to the first
provider that recognises it, and falls back to "unavailable" when none match.
We exercise the dispatch in isolation by swapping in fake providers, so these
tests don't touch the network.
"""

from __future__ import annotations

import pytest

from code_guardian.adapters import popularity
from code_guardian.adapters.popularity import PopularityProvider, fetch_popularity
from code_guardian.models import Popularity


def _provider(name: str, host: str, *, stars: int) -> PopularityProvider:
    return PopularityProvider(
        name=name,
        detect=lambda url: bool(url) and host in url,
        fetch=lambda url: Popularity(stars=stars, source=name, fetched_ok=True),
    )


def test_dispatch_routes_to_first_matching_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        popularity,
        "_PROVIDERS",
        (
            _provider("github", "github.com", stars=1),
            _provider("gitlab", "gitlab.com", stars=2),
        ),
    )

    gh = fetch_popularity("https://github.com/o/r")
    gl = fetch_popularity("https://gitlab.com/o/r")

    assert gh.source == "github" and gh.stars == 1
    assert gl.source == "gitlab" and gl.stars == 2


def test_dispatch_falls_back_when_no_provider_matches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        popularity,
        "_PROVIDERS",
        (_provider("github", "github.com", stars=1),),
    )

    # A local path / unsupported host matches nothing -> best-effort unavailable.
    result = fetch_popularity("/tmp/local-repo")

    assert result.fetched_ok is False
    assert result.stars is None


def test_default_registry_includes_github() -> None:
    # The shipped registry wires GitHub; a real GitHub URL is recognised and a
    # local path is not (no network call happens for the non-match).
    names = {p.name for p in popularity._PROVIDERS}
    assert "github" in names

    github_provider = next(p for p in popularity._PROVIDERS if p.name == "github")
    assert github_provider.detect("https://github.com/OWASP/NodeGoat") is True
    assert github_provider.detect("/tmp/local") is False
