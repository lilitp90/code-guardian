"""The per-repository pipeline.

A single entry point, :func:`scan_repository`, handles both local paths and
remote git URLs:

* remote URL  -> ``trivy repo`` (Trivy clones it internally)
* local path  -> ``trivy fs``

Both then share the same parse -> analyze core. The function never raises for an
expected failure; it returns a :class:`RepoError` so the orchestrator can keep
going (fail-soft).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from code_guardian.adapters import git, popularity, trivy
from code_guardian.core import analyzer, parser
from code_guardian.logging_setup import get_logger
from code_guardian.models import RepoError, RepoOutcome, ScanReport

logger = get_logger(__name__)


def _build(
    raw: dict[str, Any],
    repo_name: str,
    repo_url: str | None,
) -> RepoOutcome:
    """Parse a raw Trivy report and assemble a :class:`ScanReport`."""
    try:
        packages, vulnerabilities, detected_url = parser.parse_report(raw)
    except parser.ParseError as exc:
        return RepoError(repo=repo_name, stage="parse", reason=str(exc))

    report = analyzer.build_report(repo_name, repo_url or detected_url, packages, vulnerabilities)
    logger.info(
        "Scanned %s: %d packages, %d vulnerabilities",
        repo_name,
        len(packages),
        len(vulnerabilities),
    )
    return report


def _scan_remote(target: str, *, scanners: str, severities: str | None) -> RepoOutcome:
    repo_name = git.repo_name_from_url(target)
    try:
        raw = trivy.scan_repo(target, scanners=scanners, severities=severities)
    except trivy.TrivyError as exc:
        return RepoError(repo=repo_name, stage="scan", reason=str(exc))
    return _build(raw, repo_name, target)


def _scan_local(target: str, *, scanners: str, severities: str | None) -> RepoOutcome:
    path = Path(target)
    repo_name = path.resolve().name or str(path.resolve())
    if not path.exists():
        return RepoError(repo=target, stage="acquire", reason="path does not exist")
    if not path.is_dir():
        return RepoError(repo=target, stage="acquire", reason="path is not a directory")
    try:
        raw = trivy.scan_filesystem(path, scanners=scanners, severities=severities)
    except trivy.TrivyError as exc:
        return RepoError(repo=repo_name, stage="scan", reason=str(exc))
    return _build(raw, repo_name, None)


def scan_repository(
    target: str,
    *,
    scanners: str = "vuln",
    severities: str | None = None,
    enrich_popularity: bool = True,
) -> RepoOutcome:
    """Scan one repository (local path or remote git URL) and return its outcome.

    On success, attempts to enrich the report with popularity via the provider
    registry (the matching host's adapter). Enrichment failures never fail the
    scan.
    """
    if git.is_remote_url(target):
        outcome = _scan_remote(target, scanners=scanners, severities=severities)
    else:
        outcome = _scan_local(target, scanners=scanners, severities=severities)

    if enrich_popularity and isinstance(outcome, ScanReport):
        outcome.popularity = popularity.fetch_popularity(outcome.repo_url)

    return outcome
