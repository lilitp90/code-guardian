"""Tests for severity tallying and critical-component detection."""

from __future__ import annotations

from code_guardian.core.analyzer import build_report, count_severities, critical_packages
from code_guardian.models import Package, Severity, Vulnerability


def _vuln(pkg: str, severity: Severity) -> Vulnerability:
    return Vulnerability(
        vulnerability_id=f"CVE-{pkg}-{severity.name}",
        pkg_name=pkg,
        installed_version="1.0",
        severity=severity,
    )


def test_count_severities_tallies_by_level() -> None:
    vulns = [
        _vuln("a", Severity.HIGH),
        _vuln("b", Severity.HIGH),
        _vuln("c", Severity.LOW),
    ]
    counts = count_severities(vulns)
    assert counts.get(Severity.HIGH) == 2
    assert counts.get(Severity.LOW) == 1
    assert counts.total == 3


def test_critical_packages_collects_only_critical() -> None:
    vulns = [
        _vuln("crit-pkg", Severity.CRITICAL),
        _vuln("high-pkg", Severity.HIGH),
        _vuln("crit-pkg", Severity.LOW),
    ]
    assert critical_packages(vulns) == {"crit-pkg"}


def test_build_report_wires_everything() -> None:
    packages = [Package(name="crit-pkg", version="1.0")]
    vulns = [_vuln("crit-pkg", Severity.CRITICAL)]
    report = build_report("myrepo", "https://example.com/x", packages, vulns)

    assert report.repo_name == "myrepo"
    assert report.repo_url == "https://example.com/x"
    assert report.counts.get(Severity.CRITICAL) == 1
    assert report.critical_packages == {"crit-pkg"}
