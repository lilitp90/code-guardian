"""Tests for Graphviz DOT generation and graceful degradation."""

from __future__ import annotations

from pathlib import Path

import pytest

from code_guardian.core import depgraph
from code_guardian.core.analyzer import build_report
from code_guardian.models import Package, ScanReport, Severity, Vulnerability


def _report() -> ScanReport:
    packages = [
        Package(name="ecdsa", version="0.18.0"),
        Package(name="cryptography", version="41.0.0"),
        Package(name="safe-pkg", version="1.0"),
    ]
    vulns = [
        Vulnerability("CVE-1", "ecdsa", "0.18.0", Severity.CRITICAL),
        Vulnerability("CVE-2", "cryptography", "41.0.0", Severity.MEDIUM),
    ]
    return build_report("demo", None, packages, vulns)


def test_build_dot_highlights_vulnerable_only_by_default() -> None:
    dot = depgraph.build_dot(_report())
    assert dot.startswith("digraph code_guardian {")
    assert '"__root__"' in dot
    assert '"ecdsa"' in dot
    assert '"cryptography"' in dot
    # Clean package omitted unless include_all.
    assert '"safe-pkg"' not in dot


def test_build_dot_include_all_adds_clean_packages() -> None:
    dot = depgraph.build_dot(_report(), include_all=True)
    assert '"safe-pkg"' in dot


def test_critical_node_gets_heavy_border() -> None:
    dot = depgraph.build_dot(_report())
    # The CRITICAL fill colour and penwidth emphasis must appear on the graph.
    assert depgraph._FILL[Severity.CRITICAL] in dot
    assert "penwidth=2" in dot


def test_transitive_tree_when_depends_on_present() -> None:
    # alembic (clean, direct) -> Mako (vulnerable, indirect): the graph should
    # show the path to the vulnerable component, not a flat hub-and-spoke.
    packages = [
        Package(name="alembic", version="1.13.0", pkg_id="alembic@1.13.0",
                relationship="direct", depends_on=("Mako@1.3.0",)),
        Package(name="Mako", version="1.3.0", pkg_id="Mako@1.3.0", relationship="indirect"),
    ]
    vulns = [Vulnerability("CVE-9", "Mako", "1.3.0", Severity.HIGH)]
    dot = build_report("demo", None, packages, vulns)
    out = depgraph.build_dot(dot)
    # Real component -> component edge, and the clean ancestor is included.
    assert '"alembic@1.13.0" -> "Mako@1.3.0";' in out
    assert '"__root__" -> "alembic@1.13.0";' in out
    assert '"Mako@1.3.0"' in out


def test_escaping_quotes_in_names() -> None:
    report = build_report(
        'weird"name', None, [Package(name='pkg"x', version="1.0")],
        [Vulnerability("CVE-3", 'pkg"x', "1.0", Severity.HIGH)],
    )
    dot = depgraph.build_dot(report)
    assert '\\"' in dot


def test_write_graph_degrades_without_dot_binary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(depgraph.shutil, "which", lambda _: None)
    dot_path, rendered = depgraph.write_graph(_report(), tmp_path)
    assert dot_path.exists()
    assert dot_path.suffix == ".dot"
    assert rendered is None  # no image when dot is unavailable


def test_render_returns_none_when_dot_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(depgraph.shutil, "which", lambda _: None)
    assert depgraph.render("digraph {}", tmp_path / "g") is None
