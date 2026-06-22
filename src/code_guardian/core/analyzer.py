"""Analyze parsed findings: tally severities and flag critical components."""

from __future__ import annotations

from code_guardian.models import (
    Package,
    ScanReport,
    Severity,
    SeverityCounts,
    Vulnerability,
)


def count_severities(vulnerabilities: list[Vulnerability]) -> SeverityCounts:
    """Tally findings by severity."""
    counts: dict[Severity, int] = {}
    for vuln in vulnerabilities:
        counts[vuln.severity] = counts.get(vuln.severity, 0) + 1
    return SeverityCounts(counts=counts)


def critical_packages(vulnerabilities: list[Vulnerability]) -> set[str]:
    """Names of packages that have at least one CRITICAL finding.

    These are the components the dependency graph will highlight.
    """
    return {
        vuln.pkg_name
        for vuln in vulnerabilities
        if vuln.severity is Severity.CRITICAL
    }


def build_report(
    repo_name: str,
    repo_url: str | None,
    packages: list[Package],
    vulnerabilities: list[Vulnerability],
) -> ScanReport:
    """Assemble a :class:`ScanReport` from parsed parts."""
    return ScanReport(
        repo_name=repo_name,
        repo_url=repo_url,
        packages=packages,
        vulnerabilities=vulnerabilities,
        counts=count_severities(vulnerabilities),
        critical_packages=critical_packages(vulnerabilities),
    )
