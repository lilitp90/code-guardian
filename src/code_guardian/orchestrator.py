"""Run the per-repository pipeline across many repositories, concurrently.

Scanning is **I/O-bound** (waiting on the Trivy subprocess, and later on git and
the GitHub API), so overlapping repositories collapses an N x slow sequential
run into roughly one scan's duration.

We use ``asyncio`` with a **bounded semaphore**:

* ``asyncio`` gives clean fan-out, cancellation, and timeouts, and mixes
  subprocess + network work naturally.
* The bound matters because Trivy is CPU/RAM-heavy. Unbounded fan-out across
  many repos would exhaust memory and thrash the host, making things *slower*.

The blocking pipeline (which uses ``subprocess.run``) is offloaded to a worker
thread via ``asyncio.to_thread``; threads are appropriate here because the work
is dominated by waiting on an external process, not Python CPU time. A native
async subprocess would also work; this keeps the adapter simple and is noted as
a trade-off in the README.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import Sequence

from code_guardian.core.analyzer import count_severities
from code_guardian.logging_setup import get_logger
from code_guardian.models import (
    RepoError,
    RepoOutcome,
    RunSummary,
    ScanReport,
)
from code_guardian.pipeline import scan_repository

logger = get_logger(__name__)


def default_concurrency() -> int:
    """A sensible default cap: a few parallel scans, bounded by CPU count."""
    return min(os.cpu_count() or 1, 4)


async def _run_one(
    repo: str,
    semaphore: asyncio.Semaphore,
    *,
    severities: str | None,
    enrich_popularity: bool,
) -> RepoOutcome:
    async with semaphore:
        try:
            return await asyncio.to_thread(
                scan_repository,
                repo,
                severities=severities,
                enrich_popularity=enrich_popularity,
            )
        except Exception as exc:  # last-resort guard: never let a task crash the run
            logger.exception("Unexpected error scanning %s", repo)
            return RepoError(repo=repo, stage="pipeline", reason=f"unexpected error: {exc}")


async def scan_all(
    repos: Sequence[str],
    *,
    concurrency: int | None = None,
    severities: str | None = None,
    enrich_popularity: bool = True,
) -> list[RepoOutcome]:
    """Scan all repositories with bounded concurrency, preserving input order."""
    limit = concurrency if concurrency and concurrency > 0 else default_concurrency()
    semaphore = asyncio.Semaphore(limit)
    logger.info("Scanning %d repository(ies) with concurrency=%d", len(repos), limit)

    tasks = [
        asyncio.create_task(
            _run_one(
                repo,
                semaphore,
                severities=severities,
                enrich_popularity=enrich_popularity,
            )
        )
        for repo in repos
    ]
    # gather preserves task order, so output stays deterministic regardless of
    # which scan finishes first. return_exceptions is a belt-and-braces guard;
    # _run_one already converts failures into RepoError.
    results = await asyncio.gather(*tasks, return_exceptions=True)

    outcomes: list[RepoOutcome] = []
    for repo, result in zip(repos, results, strict=True):
        if isinstance(result, BaseException):
            outcomes.append(RepoError(repo=repo, stage="pipeline", reason=str(result)))
        else:
            outcomes.append(result)
    return outcomes


def aggregate(outcomes: Sequence[RepoOutcome]) -> RunSummary:
    """Combine per-repo outcomes into a run-level summary."""
    reports = [o for o in outcomes if isinstance(o, ScanReport)]
    all_vulns = [v for r in reports for v in r.vulnerabilities]
    return RunSummary(
        succeeded=len(reports),
        failed=len(outcomes) - len(reports),
        counts=count_severities(all_vulns),
    )
