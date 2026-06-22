"""Tests for the JSON result-file writer."""

from __future__ import annotations

import json
from pathlib import Path

from code_guardian.core.analyzer import build_report
from code_guardian.models import Package, Popularity, ScanReport, Severity, Vulnerability
from code_guardian.report.writer import report_to_dict, safe_filename, write_report


def _report() -> ScanReport:
    packages = [
        Package(name="Mako", version="1.3.10", start_line=43),
        Package(name="ecdsa", version="0.18.0"),
    ]
    vulns = [
        Vulnerability("CVE-A", "Mako", "1.3.10", Severity.HIGH, fixed_version="1.3.11"),
        Vulnerability("CVE-B", "ecdsa", "0.18.0", Severity.CRITICAL),
    ]
    report = build_report("uwscan", None, packages, vulns)
    report.popularity = Popularity(stars=10, forks=2, fetched_ok=True)
    return report


def test_safe_filename_sanitizes() -> None:
    assert safe_filename("OWASP/NodeGoat") == "OWASP-NodeGoat"
    assert safe_filename("../etc/passwd") == "etc-passwd"
    assert safe_filename("") == "report"


def test_report_to_dict_schema_and_sorting() -> None:
    payload = report_to_dict(_report(), graph_path=Path("reports/uwscan.svg"))
    assert payload["schema_version"] == 1
    assert payload["repository"]["name"] == "uwscan"
    assert payload["popularity"]["stars"] == 10
    assert payload["dependency_graph"] == "reports/uwscan.svg"
    assert payload["severity_counts"]["total"] == 2
    assert payload["critical_packages"] == ["ecdsa"]
    # Most-severe-first: CRITICAL ecdsa before HIGH Mako.
    assert [v["package"] for v in payload["vulnerabilities"]] == ["ecdsa", "Mako"]
    # Packages sorted alphabetically (case-insensitive); critical flag set.
    assert [p["name"] for p in payload["packages"]] == ["ecdsa", "Mako"]
    assert payload["packages"][0]["has_critical"] is True


def test_write_report_roundtrips(tmp_path: Path) -> None:
    path = write_report(_report(), tmp_path)
    assert path.exists()
    loaded = json.loads(path.read_text())
    assert loaded["repository"]["name"] == "uwscan"
    assert path.name == "uwscan.json"


def test_no_popularity_serializes_null() -> None:
    report = build_report("x", None, [], [])
    payload = report_to_dict(report)
    assert payload["popularity"] is None
    assert payload["dependency_graph"] is None
