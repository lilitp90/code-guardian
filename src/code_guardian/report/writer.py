"""Write a per-repository result file.

The result file is the durable, machine-readable artifact for one scan. JSON is
the primary format (easy to diff, test, and feed to other tools). The schema is
a stable, flattened view of :class:`ScanReport` rather than a dump of Trivy's
raw output, so downstream consumers depend on *our* contract, not Trivy's.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from code_guardian.logging_setup import get_logger
from code_guardian.models import Package, ScanReport, Severity, Vulnerability

logger = get_logger(__name__)

SCHEMA_VERSION = 1

_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def safe_filename(name: str) -> str:
    """Turn a repo name into a safe file stem.

    Replaces anything outside ``[A-Za-z0-9._-]`` with ``-`` and strips leading
    dots/dashes so the result can never become a hidden file or a path-traversal
    stem like ``..`` (defensive: repo names are external input).
    """
    cleaned = _SAFE_NAME.sub("-", name).strip("-.")
    return cleaned or "report"


def _vuln_to_dict(vuln: Vulnerability) -> dict[str, Any]:
    return {
        "id": vuln.vulnerability_id,
        "package": vuln.pkg_name,
        "installed_version": vuln.installed_version,
        "fixed_version": vuln.fixed_version,
        "severity": str(vuln.severity),
        "status": vuln.status,
        "title": vuln.title,
        "primary_url": vuln.primary_url,
    }


def _package_to_dict(pkg: Package, critical: bool) -> dict[str, Any]:
    return {
        "name": pkg.name,
        "version": pkg.version,
        "purl": pkg.purl,
        "line": pkg.start_line,
        "has_critical": critical,
    }


def report_to_dict(report: ScanReport, graph_path: Path | None = None) -> dict[str, Any]:
    """Serialize a :class:`ScanReport` to a JSON-ready dict (the file schema)."""
    counts = {sev.name: report.counts.get(sev) for sev in Severity if sev is not Severity.UNKNOWN}
    counts["UNKNOWN"] = report.counts.get(Severity.UNKNOWN)
    counts["total"] = report.counts.total

    popularity: dict[str, Any] | None = None
    if report.popularity is not None:
        popularity = {
            "stars": report.popularity.stars,
            "forks": report.popularity.forks,
            "source": report.popularity.source,
            "fetched_ok": report.popularity.fetched_ok,
        }

    # Sort vulnerabilities most-severe-first for a stable, readable file.
    vulns_sorted = sorted(
        report.vulnerabilities,
        key=lambda v: (-int(v.severity), v.pkg_name, v.vulnerability_id),
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "repository": {"name": report.repo_name, "url": report.repo_url},
        "popularity": popularity,
        "severity_counts": counts,
        "critical_packages": sorted(report.critical_packages),
        "dependency_graph": str(graph_path) if graph_path else None,
        "vulnerabilities": [_vuln_to_dict(v) for v in vulns_sorted],
        "packages": [
            _package_to_dict(p, p.name in report.critical_packages)
            for p in sorted(report.packages, key=lambda p: p.name.lower())
        ],
    }


def write_report(report: ScanReport, output_dir: Path, graph_path: Path | None = None) -> Path:
    """Write the report as JSON into ``output_dir`` and return the file path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{safe_filename(report.repo_name)}.json"
    payload = report_to_dict(report, graph_path)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Wrote result file: %s", path)
    return path
