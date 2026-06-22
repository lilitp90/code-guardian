"""Command-line interface for Code Guardian.

Wires the pipeline to argument parsing and maps outcomes to exit codes so the
tool is usable as a CI gate. Uses the standard library ``argparse`` to keep the
dependency surface minimal (see README "Dependencies").
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Sequence
from pathlib import Path

from code_guardian import __version__
from code_guardian.adapters import trivy
from code_guardian.core import depgraph
from code_guardian.logging_setup import configure_logging, get_logger
from code_guardian.models import ScanReport, Severity
from code_guardian.orchestrator import aggregate, default_concurrency, scan_all
from code_guardian.report.stdout import print_outcome, print_summary
from code_guardian.report.writer import safe_filename, write_report

logger = get_logger(__name__)

# Exit codes (documented in README).
EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2
EXIT_ALL_FAILED = 3

_SEVERITY_CHOICES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="code-guardian",
        description="Scan one or more repositories with Trivy and report findings.",
    )
    parser.add_argument(
        "repos",
        nargs="+",
        metavar="REPO",
        help="repository to scan: a local path or a remote git URL",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        metavar="DIR",
        default="reports",
        help="directory for per-repository result files (default: ./reports)",
    )
    parser.add_argument(
        "--no-graph",
        action="store_true",
        help="do not render the Graphviz dependency graph",
    )
    parser.add_argument(
        "-c",
        "--concurrency",
        type=int,
        metavar="N",
        default=default_concurrency(),
        help="max repositories scanned in parallel (default: %(default)s)",
    )
    parser.add_argument(
        "-s",
        "--severity",
        metavar="LIST",
        help="comma-separated severities to include, e.g. CRITICAL,HIGH",
    )
    parser.add_argument(
        "--fail-on",
        metavar="SEV",
        choices=_SEVERITY_CHOICES,
        help="exit with code 1 if any finding is at or above this severity",
    )
    parser.add_argument(
        "--no-popularity",
        action="store_true",
        help="skip the GitHub stars/forks lookup",
    )
    parser.add_argument(
        "--log-level",
        default="info",
        choices=["debug", "info", "warn", "error"],
        help="logging verbosity (logs go to stderr)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _exceeds_threshold(report: ScanReport, threshold: Severity) -> bool:
    return any(
        severity >= threshold and count > 0
        for severity, count in report.counts.counts.items()
    )


def run(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    configure_logging(args.log_level)

    try:
        version = trivy.preflight()
        logger.debug("Using %s", version)
    except trivy.TrivyNotFoundError as exc:
        logger.error("%s", exc)
        return EXIT_USAGE
    except trivy.TrivyError as exc:
        logger.error("Trivy preflight failed: %s", exc)
        return EXIT_USAGE

    output_dir = Path(args.output_dir)
    outcomes = asyncio.run(
        scan_all(
            args.repos,
            concurrency=args.concurrency,
            severities=args.severity,
            enrich_popularity=not args.no_popularity,
        )
    )

    for outcome in outcomes:
        if isinstance(outcome, ScanReport):
            graph_path = None
            if not args.no_graph:
                try:
                    _, rendered = depgraph.write_graph(
                        outcome,
                        output_dir,
                        file_stem=safe_filename(outcome.repo_name),
                    )
                    graph_path = rendered
                except OSError as exc:
                    logger.error("Could not write graph for %s: %s", outcome.repo_name, exc)
            try:
                write_report(outcome, output_dir, graph_path=graph_path)
            except OSError as exc:
                logger.error("Could not write result file for %s: %s", outcome.repo_name, exc)
        print_outcome(outcome)

    reports = [o for o in outcomes if isinstance(o, ScanReport)]
    # Only show the aggregate line when it adds information (multiple repos).
    if len(outcomes) > 1:
        print_summary(aggregate(outcomes))

    if not reports:
        logger.error("All %d repository scan(s) failed", len(outcomes))
        return EXIT_ALL_FAILED

    if args.fail_on:
        threshold = Severity[args.fail_on]
        if any(_exceeds_threshold(r, threshold) for r in reports):
            logger.info("Findings at or above %s detected; failing as requested", args.fail_on)
            return EXIT_FINDINGS

    return EXIT_OK


def main() -> None:
    sys.exit(run())


if __name__ == "__main__":
    main()
