"""Popularity provider registry — the seam for supporting new hosts.

The pipeline asks this module for a repository's popularity; it deliberately
does **not** know about any specific host. Each provider pairs a *detector*
(does this URL belong to me?) with a *fetcher* (go get its stars/forks).

To support a new host (e.g. GitLab):

1. add an adapter module exposing a detector and a ``fetch_popularity`` (mirror
   ``adapters/github.py``), then
2. append one :class:`PopularityProvider` entry to ``_PROVIDERS`` below.

No change to the pipeline or to the other providers is required — the dispatch
is open for extension, closed for modification (open/closed principle).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from code_guardian.adapters import github
from code_guardian.logging_setup import get_logger
from code_guardian.models import Popularity

logger = get_logger(__name__)

# A detector returns True when the URL belongs to its host; a fetcher returns
# that host's popularity (and, per Constitution III, never raises — it fails
# soft to ``Popularity(fetched_ok=False)``).
Detector = Callable[[str | None], bool]
Fetcher = Callable[[str | None], Popularity]


@dataclass(frozen=True, slots=True)
class PopularityProvider:
    """One pluggable popularity source: a name, a URL detector, and a fetcher."""

    name: str
    detect: Detector
    fetch: Fetcher


def _is_github(url: str | None) -> bool:
    return github.owner_repo_from_url(url) is not None


# The registry. Adding a host is a one-line append here plus its adapter module.
_PROVIDERS: tuple[PopularityProvider, ...] = (
    PopularityProvider(name="github", detect=_is_github, fetch=github.fetch_popularity),
)


def fetch_popularity(url: str | None) -> Popularity:
    """Return popularity from the first provider that recognises ``url``.

    Falls back to ``Popularity(fetched_ok=False)`` when no provider matches
    (e.g. local paths or unsupported hosts) — enrichment is best-effort.
    """
    for provider in _PROVIDERS:
        if provider.detect(url):
            logger.debug("Popularity provider %r matched %r", provider.name, url)
            return provider.fetch(url)
    logger.debug("No popularity provider matched %r", url)
    return Popularity(fetched_ok=False)
