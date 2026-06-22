"""Adapter for fetching repository popularity from the public GitHub API.

Uses only the standard library (``urllib``) to keep the dependency surface
small. Every failure path (non-GitHub URL, network error, rate limit, bad JSON)
degrades to ``Popularity(fetched_ok=False)`` rather than raising: popularity is
enrichment, never a reason to fail a scan.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request

from code_guardian.logging_setup import get_logger
from code_guardian.models import Popularity

logger = get_logger(__name__)

_API_ROOT = "https://api.github.com/repos"

# Matches owner/repo in github.com URLs, both https and scp-like git@ forms.
_GITHUB_RE = re.compile(
    r"github\.com[:/]+(?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?/?$",
    re.IGNORECASE,
)


def owner_repo_from_url(url: str | None) -> tuple[str, str] | None:
    """Extract ``(owner, repo)`` from a GitHub URL, or ``None`` if not GitHub."""
    if not url:
        return None
    match = _GITHUB_RE.search(url.strip())
    if not match:
        return None
    return match.group("owner"), match.group("repo")


def fetch_popularity(
    url: str | None,
    *,
    timeout: float = 10.0,
) -> Popularity:
    """Fetch stars/forks for a GitHub URL. Never raises; fails soft."""
    parsed = owner_repo_from_url(url)
    if parsed is None:
        logger.debug("Not a GitHub URL, skipping popularity: %r", url)
        return Popularity(fetched_ok=False)
    owner, repo = parsed

    request = urllib.request.Request(f"{_API_ROOT}/{owner}/{repo}")
    request.add_header("Accept", "application/vnd.github+json")
    request.add_header("User-Agent", "code-guardian")

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # 403 with rate-limit headers is the common one when unauthenticated.
        logger.warning("GitHub API HTTP %s for %s/%s: %s", exc.code, owner, repo, exc.reason)
        return Popularity(fetched_ok=False)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        logger.warning("GitHub API unreachable for %s/%s: %s", owner, repo, exc)
        return Popularity(fetched_ok=False)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.warning("GitHub API returned unparseable data for %s/%s: %s", owner, repo, exc)
        return Popularity(fetched_ok=False)

    stars = payload.get("stargazers_count")
    forks = payload.get("forks_count")
    return Popularity(
        stars=stars if isinstance(stars, int) else None,
        forks=forks if isinstance(forks, int) else None,
        source="github",
        fetched_ok=True,
    )
