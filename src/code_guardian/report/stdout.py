"""Render the concise human summary to stdout.

stdout is reserved for this report (logs go to stderr), so the output here is
deliberately compact and pipe-friendly. Colour is applied only when stdout is
an interactive terminal.
"""

from __future__ import annotations

import sys

from code_guardian.models import (
    RepoError,
    RepoOutcome,
    RunSummary,
    ScanReport,
    Severity,
    SeverityCounts,
)

_COLORS = {
    Severity.CRITICAL: "\033[95m",  # magenta
    Severity.HIGH: "\033[91m",  # red
    Severity.MEDIUM: "\033[93m",  # yellow
    Severity.LOW: "\033[94m",  # blue
    Severity.UNKNOWN: "\033[90m",  # grey
}
_RESET = "\033[0m"
_BOLD = "\033[1m"


def _use_color() -> bool:
    return sys.stdout.isatty()


def _format_counts(counts: SeverityCounts, color: bool) -> str:
    parts: list[str] = []
    for severity in (Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW):
        n = counts.get(severity)
        label = f"{severity.name} {n}"
        if color and n > 0:
            label = f"{_COLORS[severity]}{label}{_RESET}"
        parts.append(label)
    return "  ".join(parts)


def render_report(report: ScanReport, color: bool | None = None) -> str:
    """Build the one-block summary string for a successful scan."""
    use_color = _use_color() if color is None else color
    name = report.repo_name
    if use_color:
        name = f"{_BOLD}{name}{_RESET}"

    pop = report.popularity
    if pop and pop.fetched_ok:
        pop_str = f"  stars {pop.stars}  forks {pop.forks}"
    else:
        pop_str = ""

    counts_str = _format_counts(report.counts, use_color)
    total = report.counts.total
    return f"{name}{pop_str}\n  {counts_str}  (total {total})"


def render_error(error: RepoError, color: bool | None = None) -> str:
    """Build the summary string for a failed repository."""
    use_color = _use_color() if color is None else color
    label = error.repo
    prefix = "FAILED"
    if use_color:
        label = f"{_BOLD}{label}{_RESET}"
        prefix = f"{_COLORS[Severity.HIGH]}{prefix}{_RESET}"
    return f"{label}\n  {prefix} at {error.stage}: {error.reason}"


def print_outcome(outcome: RepoOutcome, color: bool | None = None) -> None:
    """Print a single repository's outcome to stdout."""
    if isinstance(outcome, ScanReport):
        print(render_report(outcome, color=color))
    else:
        print(render_error(outcome, color=color))


def render_summary(summary: RunSummary, color: bool | None = None) -> str:
    """Build the run-level aggregate line (only meaningful for multi-repo runs)."""
    use_color = _use_color() if color is None else color
    header = "Run summary"
    if use_color:
        header = f"{_BOLD}{header}{_RESET}"
    counts_str = _format_counts(summary.counts, use_color)
    return (
        f"{header}: {summary.succeeded} ok, {summary.failed} failed "
        f"of {summary.total_repos} repo(s)\n  {counts_str}  (total {summary.counts.total})"
    )


def print_summary(summary: RunSummary, color: bool | None = None) -> None:
    print(render_summary(summary, color=color))
