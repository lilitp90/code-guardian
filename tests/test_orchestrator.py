"""Tests for the concurrent orchestrator and run aggregation."""

from __future__ import annotations

import pytest

from code_guardian import orchestrator
from code_guardian.core.analyzer import build_report
from code_guardian.models import (
    Package,
    RepoError,
    RepoOutcome,
    ScanReport,
    Severity,
    Vulnerability,
)
from code_guardian.orchestrator import aggregate, default_concurrency, scan_all


def _report(name: str, severity: Severity = Severity.HIGH) -> ScanReport:
    return build_report(
        name,
        None,
        [Package(name="p", version="1.0")],
        [Vulnerability("CVE", "p", "1.0", severity)],
    )


def test_default_concurrency_is_bounded() -> None:
    assert 1 <= default_concurrency() <= 4


async def test_scan_all_preserves_order_and_is_fail_soft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake(target: str, **kwargs: object) -> RepoOutcome:
        if target == "bad":
            return RepoError(repo="bad", stage="scan", reason="nope")
        return _report(target)

    monkeypatch.setattr(orchestrator, "scan_repository", fake)
    outcomes = await scan_all(["a", "bad", "b"], concurrency=2, enrich_popularity=False)

    assert [getattr(o, "repo_name", None) or getattr(o, "repo", None) for o in outcomes] == [
        "a",
        "bad",
        "b",
    ]
    assert isinstance(outcomes[1], RepoError)


async def test_scan_all_converts_unexpected_exception_to_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(target: str, **kwargs: object) -> RepoOutcome:
        raise RuntimeError("kaboom")

    monkeypatch.setattr(orchestrator, "scan_repository", boom)
    outcomes = await scan_all(["x"], enrich_popularity=False)
    assert isinstance(outcomes[0], RepoError)
    assert outcomes[0].stage == "pipeline"


def test_aggregate_combines_counts() -> None:
    outcomes: list[RepoOutcome] = [
        _report("a", Severity.HIGH),
        _report("b", Severity.CRITICAL),
        RepoError(repo="c", stage="scan", reason="x"),
    ]
    summary = aggregate(outcomes)
    assert summary.succeeded == 2
    assert summary.failed == 1
    assert summary.total_repos == 3
    assert summary.counts.get(Severity.HIGH) == 1
    assert summary.counts.get(Severity.CRITICAL) == 1
