"""Tests for the domain models, focused on the ordered Severity enum."""

from __future__ import annotations

from code_guardian.models import Severity, SeverityCounts


def test_severity_is_ordered_worst_highest() -> None:
    assert Severity.CRITICAL > Severity.HIGH > Severity.MEDIUM > Severity.LOW > Severity.UNKNOWN
    assert max(Severity.LOW, Severity.CRITICAL, Severity.MEDIUM) is Severity.CRITICAL


def test_from_trivy_maps_known_values_case_insensitively() -> None:
    assert Severity.from_trivy("CRITICAL") is Severity.CRITICAL
    assert Severity.from_trivy(" high ") is Severity.HIGH
    assert Severity.from_trivy("medium") is Severity.MEDIUM


def test_from_trivy_is_tolerant_of_unknown_and_none() -> None:
    assert Severity.from_trivy(None) is Severity.UNKNOWN
    assert Severity.from_trivy("") is Severity.UNKNOWN
    assert Severity.from_trivy("NOT_A_SEVERITY") is Severity.UNKNOWN


def test_severity_str_is_the_name() -> None:
    assert str(Severity.HIGH) == "HIGH"


def test_severity_counts_total_and_get() -> None:
    counts = SeverityCounts(counts={Severity.HIGH: 2, Severity.LOW: 1})
    assert counts.total == 3
    assert counts.get(Severity.HIGH) == 2
    assert counts.get(Severity.CRITICAL) == 0
