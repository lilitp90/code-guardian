"""Tests for the tolerant Trivy JSON parser."""

from __future__ import annotations

import pytest

from code_guardian.core.parser import ParseError, parse_report
from code_guardian.models import Severity


def test_parses_packages_and_vulnerabilities() -> None:
    raw = {
        "Metadata": {"RepoURL": "https://github.com/OWASP/NodeGoat.git"},
        "Results": [
            {
                "Target": "requirements.txt",
                "Packages": [
                    {
                        "Name": "pyyaml",
                        "Version": "5.3",
                        "Identifier": {"PURL": "pkg:pypi/pyyaml@5.3", "UID": "abc"},
                        "Locations": [{"StartLine": 35}],
                    }
                ],
                "Vulnerabilities": [
                    {
                        "VulnerabilityID": "CVE-2020-1747",
                        "PkgName": "pyyaml",
                        "InstalledVersion": "5.3",
                        "FixedVersion": "5.3.1",
                        "Severity": "CRITICAL",
                        "Title": "yaml load",
                    }
                ],
            }
        ],
    }
    packages, vulns, repo_url = parse_report(raw)

    assert repo_url == "https://github.com/OWASP/NodeGoat.git"
    assert len(packages) == 1
    assert packages[0].name == "pyyaml"
    assert packages[0].purl == "pkg:pypi/pyyaml@5.3"
    assert packages[0].start_line == 35
    assert len(vulns) == 1
    assert vulns[0].severity is Severity.CRITICAL
    assert vulns[0].fixed_version == "5.3.1"


def test_clean_report_has_no_vulnerabilities() -> None:
    raw = {
        "Results": [
            {"Target": "requirements.txt", "Packages": [{"Name": "openpyxl", "Version": "3.1.5"}]}
        ]
    }
    packages, vulns, repo_url = parse_report(raw)
    assert len(packages) == 1
    assert vulns == []
    assert repo_url is None


def test_missing_fixed_version_and_locations_do_not_raise() -> None:
    raw = {
        "Results": [
            {
                "Packages": [{"Name": "foo", "Version": "1.0"}],
                "Vulnerabilities": [
                    {
                        "VulnerabilityID": "CVE-1",
                        "PkgName": "foo",
                        "InstalledVersion": "1.0",
                        "Severity": "HIGH",
                        "Status": "affected",
                    }
                ],
            }
        ]
    }
    packages, vulns, _ = parse_report(raw)
    assert packages[0].start_line is None
    assert vulns[0].fixed_version is None
    assert vulns[0].status == "affected"


def test_skips_malformed_entries() -> None:
    raw = {
        "Results": [
            "not a dict",
            {"Packages": [{"Name": "ok", "Version": "1"}, {"Version": "no-name"}, "bad"]},
        ]
    }
    packages, vulns, _ = parse_report(raw)
    assert [p.name for p in packages] == ["ok"]
    assert vulns == []


def test_missing_results_array_is_empty() -> None:
    packages, vulns, repo_url = parse_report({"SchemaVersion": 2})
    assert packages == []
    assert vulns == []
    assert repo_url is None


def test_non_object_report_raises() -> None:
    with pytest.raises(ParseError):
        parse_report(["not", "an", "object"])  # type: ignore[arg-type]
