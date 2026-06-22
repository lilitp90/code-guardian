"""Build and render the dependency graph with Graphviz.

The brief requires "a dependency graph rendered with Graphviz (components with
CRITICAL findings highlighted)".

The graph adapts to the data Trivy provides:

* **Transitive tree** -- when Trivy reports ``DependsOn``/``Relationship`` data
  (lockfile ecosystems such as ``package-lock.json`` or ``poetry.lock``), we
  draw real ``component -> component`` edges down to each vulnerable package,
  including the clean ancestors on the path, so a reader sees *why* a vulnerable
  transitive dependency is present.
* **Hub-and-spoke** -- a flat manifest such as ``requirements.txt`` emits no
  edges, so we fall back to a ``repository -> component`` graph rather than
  fabricating relationships the source file cannot support.

Both colour each component by its worst severity (CRITICAL emphasised).

We hand-write the DOT source (no extra Python dependency) and shell out to the
``dot`` binary to render. If ``dot`` is unavailable, the ``.dot`` source is
still written -- it remains useful and can be rendered elsewhere -- so a missing
Graphviz binary degrades gracefully rather than failing the run.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from code_guardian.logging_setup import get_logger
from code_guardian.models import ScanReport, Severity

logger = get_logger(__name__)

# Fill / font colours per severity. CRITICAL is the strongest highlight.
_FILL = {
    Severity.CRITICAL: "#b30000",
    Severity.HIGH: "#e34a33",
    Severity.MEDIUM: "#fdae61",
    Severity.LOW: "#fee08b",
    Severity.UNKNOWN: "#cccccc",
}
_FONT = {
    Severity.CRITICAL: "white",
    Severity.HIGH: "white",
    Severity.MEDIUM: "black",
    Severity.LOW: "black",
    Severity.UNKNOWN: "black",
}
_CLEAN_FILL = "#f0f0f0"


def _escape(text: str) -> str:
    """Escape a string for use inside a DOT double-quoted label."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _worst_by_package(report: ScanReport) -> dict[str, Severity]:
    worst: dict[str, Severity] = {}
    for vuln in report.vulnerabilities:
        current = worst.get(vuln.pkg_name)
        if current is None or vuln.severity > current:
            worst[vuln.pkg_name] = vuln.severity
    return worst


def _count_by_package(report: ScanReport) -> dict[str, int]:
    counts: dict[str, int] = {}
    for vuln in report.vulnerabilities:
        counts[vuln.pkg_name] = counts.get(vuln.pkg_name, 0) + 1
    return counts


def _graph_header(report: ScanReport) -> list[str]:
    root = _escape(report.repo_name)
    return [
        "digraph code_guardian {",
        "  rankdir=LR;",
        '  node [shape=box, style="rounded,filled", fontname="Helvetica"];',
        '  edge [color="#999999"];',
        f'  "__root__" [label="{root}", shape=folder, fillcolor="#4575b4", '
        'fontcolor="white"];',
    ]


def _clean_node_lines() -> list[str]:
    # No vulnerable components: make the "clean" result explicit rather than
    # rendering a lone, ambiguous repo node.
    return [
        '  "__clean__" [label="No vulnerabilities found", shape=note, '
        'fillcolor="#1a9850", fontcolor="white"];',
        '  "__root__" -> "__clean__";',
    ]


def _node_line(
    node_id: str, name: str, version: str, severity: Severity, *, vulnerable: bool, count: int
) -> str:
    fill = _FILL[severity] if vulnerable else _CLEAN_FILL
    font = _FONT[severity] if vulnerable else "black"
    label_lines = [f"{name} {version}".strip()]
    if vulnerable:
        label_lines.append(f"{severity.name} - {count} finding(s)")
    label = "\\n".join(_escape(line) for line in label_lines)
    pen = ', penwidth=2, color="#000000"' if severity is Severity.CRITICAL else ""
    nid = _escape(node_id)
    return f'  "{nid}" [label="{label}", fillcolor="{fill}", fontcolor="{font}"{pen}];'


def build_dot(report: ScanReport, *, include_all: bool = False) -> str:
    """Build Graphviz DOT source for the report.

    When Trivy supplies dependency relationships (lockfile ecosystems such as
    ``package-lock.json`` or ``poetry.lock``), a **true transitive graph** is
    drawn: ``repository -> direct deps -> ... -> vulnerable components``. For
    flat manifests with no edges (e.g. ``requirements.txt``) we fall back to a
    ``repository -> component`` hub-and-spoke graph. By default only vulnerable
    components are drawn (in tree mode, plus their paths back to the root, so the
    graph shows *why* each is present); ``include_all=True`` adds clean packages.
    """
    has_edges = any(p.depends_on for p in report.packages) and any(
        p.pkg_id for p in report.packages
    )
    if has_edges:
        return _build_dot_tree(report, include_all=include_all)
    return _build_dot_hub(report, include_all=include_all)


def _build_dot_hub(report: ScanReport, *, include_all: bool = False) -> str:
    """Hub-and-spoke graph used when no dependency edges are available."""
    worst = _worst_by_package(report)
    counts = _count_by_package(report)
    versions = {p.name: p.version for p in report.packages}

    lines = _graph_header(report)
    names = sorted(versions, key=str.lower) if include_all else sorted(worst, key=str.lower)
    for name in names:
        severity = worst.get(name, Severity.UNKNOWN)
        is_vulnerable = name in worst
        lines.append(
            _node_line(
                name,
                name,
                versions.get(name, ""),
                severity,
                vulnerable=is_vulnerable,
                count=counts.get(name, 0),
            )
        )
        lines.append(f'  "__root__" -> "{_escape(name)}";')

    if not worst:
        lines.extend(_clean_node_lines())

    lines.append("}")
    return "\n".join(lines) + "\n"


def _build_dot_tree(report: ScanReport, *, include_all: bool = False) -> str:
    """Transitive graph built from Trivy's ``DependsOn``/``Relationship`` data."""
    worst = _worst_by_package(report)
    counts = _count_by_package(report)
    by_id = {p.pkg_id: p for p in report.packages if p.pkg_id}

    # Forward edges, restricted to packages we actually know about.
    forward = {pid: [c for c in pkg.depends_on if c in by_id] for pid, pkg in by_id.items()}

    if include_all:
        shown = set(by_id)
    else:
        # Show vulnerable packages plus every ancestor on a path back to the
        # root, so the graph answers "why is this vulnerable component here?".
        reverse: dict[str, set[str]] = {}
        for pid, children in forward.items():
            for child in children:
                reverse.setdefault(child, set()).add(pid)
        shown = set()
        stack = [pid for pid, pkg in by_id.items() if pkg.name in worst]
        while stack:
            cur = stack.pop()
            if cur in shown:
                continue
            shown.add(cur)
            stack.extend(reverse.get(cur, ()))

    lines = _graph_header(report)

    if not shown:
        lines.extend(_clean_node_lines())
        lines.append("}")
        return "\n".join(lines) + "\n"

    for pid in sorted(shown, key=str.lower):
        pkg = by_id[pid]
        is_vulnerable = pkg.name in worst
        severity = worst.get(pkg.name, Severity.UNKNOWN)
        lines.append(
            _node_line(
                pid,
                pkg.name,
                pkg.version,
                severity,
                vulnerable=is_vulnerable,
                count=counts.get(pkg.name, 0),
            )
        )

    # Which shown nodes already have a shown parent (an incoming edge)?
    has_parent: set[str] = set()
    for pid in shown:
        for child in forward.get(pid, ()):
            if child in shown:
                has_parent.add(child)

    # repository -> top-level nodes: direct deps, plus any node lacking a shown
    # parent, so nothing is left disconnected from the root.
    for pid in sorted(shown, key=str.lower):
        if by_id[pid].relationship == "direct" or pid not in has_parent:
            lines.append(f'  "__root__" -> "{_escape(pid)}";')

    # component -> component edges
    for pid in sorted(shown, key=str.lower):
        for child in forward.get(pid, ()):
            if child in shown:
                lines.append(f'  "{_escape(pid)}" -> "{_escape(child)}";')

    lines.append("}")
    return "\n".join(lines) + "\n"


def render(
    dot_source: str, output_stem: Path, *, fmt: str = "svg", timeout: float = 60.0
) -> Path | None:
    """Render DOT to an image via the ``dot`` binary.

    Returns the rendered file path, or ``None`` if Graphviz is unavailable or
    rendering fails. The caller is expected to have written the ``.dot`` source
    already, so a ``None`` return still leaves a usable artifact.
    """
    if shutil.which("dot") is None:
        logger.warning("Graphviz 'dot' binary not found; skipping image render (.dot kept)")
        return None

    out_path = output_stem.with_suffix(f".{fmt}")
    cmd = ["dot", f"-T{fmt}", "-o", str(out_path)]
    try:
        proc = subprocess.run(
            cmd,
            input=dot_source,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        logger.warning("Graphviz render failed: %s", exc)
        return None
    if proc.returncode != 0:
        logger.warning("Graphviz exited %d: %s", proc.returncode, proc.stderr.strip())
        return None
    return out_path


def write_graph(
    report: ScanReport,
    output_dir: Path,
    *,
    fmt: str = "svg",
    include_all: bool = False,
    file_stem: str | None = None,
) -> tuple[Path, Path | None]:
    """Write the ``.dot`` source and (if possible) a rendered image.

    Returns ``(dot_path, rendered_path_or_None)``.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = output_dir / (file_stem or report.repo_name)
    dot_path = stem.with_suffix(".dot")
    dot_source = build_dot(report, include_all=include_all)
    dot_path.write_text(dot_source, encoding="utf-8")
    rendered = render(dot_source, stem, fmt=fmt)
    logger.info("Wrote dependency graph: %s%s", dot_path, f" (+ {rendered})" if rendered else "")
    return dot_path, rendered
