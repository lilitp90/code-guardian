"""Tests for CLI wiring and exit codes (the CI-gate contract).

Trivy and the orchestrator are monkeypatched so no scanning actually happens.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from code_guardian import cli
from code_guardian.adapters import trivy
from code_guardian.cli import (
    EXIT_ALL_FAILED,
    EXIT_FINDINGS,
    EXIT_OK,
    EXIT_USAGE,
    _exceeds_threshold,
    run,
)
from code_guardian.core.analyzer import build_report
from code_guardian.models import (
    Package,
    RepoError,
    RepoOutcome,
    ScanReport,
    Severity,
    Vulnerability,
)


def _report(name: str, severity: Severity) -> ScanReport:
    return build_report(
        name,
        None,
        [Package(name="p", version="1.0")],
        [Vulnerability("CVE", "p", "1.0", severity)],
    )


def _patch_scan(monkeypatch: pytest.MonkeyPatch, outcomes: list[RepoOutcome]) -> None:
    monkeypatch.setattr(trivy, "preflight", lambda: "Trivy 0.71.1")

    async def fake_scan_all(repos: Sequence[str], **kwargs: object) -> list[RepoOutcome]:
        return outcomes

    monkeypatch.setattr(cli, "scan_all", fake_scan_all)


def test_exceeds_threshold() -> None:
    report = _report("r", Severity.HIGH)
    assert _exceeds_threshold(report, Severity.HIGH) is True
    assert _exceeds_threshold(report, Severity.CRITICAL) is False


def test_trivy_missing_returns_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing() -> str:
        raise trivy.TrivyNotFoundError("nope")

    monkeypatch.setattr(trivy, "preflight", missing)
    assert run(["/tmp/x", "--no-graph", "--no-popularity"]) == EXIT_USAGE


def test_all_failed_returns_three(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_scan(monkeypatch, [RepoError(repo="x", stage="scan", reason="boom")])
    assert run(["x", "--no-graph", "--no-popularity"]) == EXIT_ALL_FAILED


def test_clean_run_returns_ok(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _patch_scan(monkeypatch, [_report("r", Severity.LOW)])
    assert run(["r", "-o", str(tmp_path), "--no-graph", "--no-popularity"]) == EXIT_OK


def test_fail_on_triggers_findings_exit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _patch_scan(monkeypatch, [_report("r", Severity.HIGH)])
    rc = run(["r", "-o", str(tmp_path), "--no-graph", "--no-popularity", "--fail-on", "HIGH"])
    assert rc == EXIT_FINDINGS


def test_fail_on_below_threshold_is_ok(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _patch_scan(monkeypatch, [_report("r", Severity.LOW)])
    rc = run(["r", "-o", str(tmp_path), "--no-graph", "--no-popularity", "--fail-on", "HIGH"])
    assert rc == EXIT_OK
