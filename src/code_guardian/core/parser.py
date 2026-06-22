"""Parse Trivy's JSON report into our domain models.

This module is deliberately *tolerant*: real Trivy output omits fields
(``FixedVersion`` is absent for ``affected`` findings, ``Vulnerabilities`` is
absent for clean targets, ``Locations`` may be missing). We use ``.get`` with
defaults everywhere so a missing key never raises.
"""

from __future__ import annotations

from typing import Any

from code_guardian.logging_setup import get_logger
from code_guardian.models import Package, Severity, Vulnerability

logger = get_logger(__name__)


class ParseError(ValueError):
    """Raised when the report is structurally unusable (e.g. not a JSON object)."""


def parse_report(raw: dict[str, Any]) -> tuple[list[Package], list[Vulnerability], str | None]:
    """Extract packages, vulnerabilities, and the repo URL from a Trivy report.

    Returns a tuple of (packages, vulnerabilities, repo_url). The caller
    (analyzer/pipeline) turns these into a :class:`ScanReport`.
    """
    if not isinstance(raw, dict):
        raise ParseError("Trivy report is not a JSON object")

    repo_url = _extract_repo_url(raw)

    packages: list[Package] = []
    vulnerabilities: list[Vulnerability] = []

    results = raw.get("Results")
    if not isinstance(results, list):
        logger.debug("Report has no 'Results' array; treating as empty")
        return packages, vulnerabilities, repo_url

    for result in results:
        if not isinstance(result, dict):
            continue
        packages.extend(_parse_packages(result.get("Packages")))
        vulnerabilities.extend(_parse_vulnerabilities(result.get("Vulnerabilities")))

    return packages, vulnerabilities, repo_url


def _extract_repo_url(raw: dict[str, Any]) -> str | None:
    metadata = raw.get("Metadata")
    if isinstance(metadata, dict):
        url = metadata.get("RepoURL")
        if isinstance(url, str) and url:
            return url
    return None


def _parse_packages(packages: Any) -> list[Package]:
    if not isinstance(packages, list):
        return []
    parsed: list[Package] = []
    for pkg in packages:
        if not isinstance(pkg, dict):
            continue
        name = pkg.get("Name")
        version = pkg.get("Version")
        if not name or not version:
            continue
        identifier = pkg.get("Identifier") or {}
        depends_on = pkg.get("DependsOn")
        parsed.append(
            Package(
                name=str(name),
                version=str(version),
                purl=identifier.get("PURL"),
                start_line=_first_start_line(pkg.get("Locations")),
                pkg_id=str(pkg["ID"]) if pkg.get("ID") else None,
                relationship=pkg.get("Relationship"),
                depends_on=tuple(d for d in depends_on if isinstance(d, str))
                if isinstance(depends_on, list)
                else (),
            )
        )
    return parsed


def _first_start_line(locations: Any) -> int | None:
    if isinstance(locations, list) and locations:
        first = locations[0]
        if isinstance(first, dict):
            line = first.get("StartLine")
            if isinstance(line, int):
                return line
    return None


def _parse_vulnerabilities(vulns: Any) -> list[Vulnerability]:
    if not isinstance(vulns, list):
        return []
    parsed: list[Vulnerability] = []
    for vuln in vulns:
        if not isinstance(vuln, dict):
            continue
        vuln_id = vuln.get("VulnerabilityID")
        pkg_name = vuln.get("PkgName")
        if not vuln_id or not pkg_name:
            continue
        parsed.append(
            Vulnerability(
                vulnerability_id=str(vuln_id),
                pkg_name=str(pkg_name),
                installed_version=str(vuln.get("InstalledVersion") or "unknown"),
                severity=Severity.from_trivy(vuln.get("Severity")),
                fixed_version=vuln.get("FixedVersion"),
                title=vuln.get("Title"),
                primary_url=vuln.get("PrimaryURL"),
                status=vuln.get("Status"),
            )
        )
    return parsed
