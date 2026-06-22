"""Adapter around the Trivy CLI.

This is the only module that knows how to invoke the ``trivy`` binary. It
supports two targets that share one execution/parse path:

* ``scan_filesystem`` -> ``trivy fs`` for a local directory.
* ``scan_repo`` -> ``trivy repo`` for a remote URL, letting **Trivy clone it**.

Letting Trivy clone remotes keeps Code Guardian a thin wrapper around the
engine (we don't reimplement git). The trade-off, noted in the README, is that
a clone failure surfaces as a Trivy error rather than a distinct "acquire"
stage.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from code_guardian.logging_setup import get_logger

logger = get_logger(__name__)


class TrivyError(RuntimeError):
    """Raised when Trivy is missing, fails, times out, or emits bad JSON."""


class TrivyNotFoundError(TrivyError):
    """Raised specifically when the ``trivy`` binary is not on PATH."""


# Directories that are never project source: scanning them only produces noise
# (e.g. setuptools test fixtures inside a virtualenv). See README.
DEFAULT_SKIP_DIRS: tuple[str, ...] = ("venv", ".venv", "node_modules", ".git")

# Upper bound on the Trivy JSON we will load into memory. Real reports are tens
# of MB at most; this guard turns a pathological multi-GB output into a clear,
# per-repo failure instead of an out-of-memory crash that takes down the run.
# See README "Large Trivy outputs".
DEFAULT_MAX_OUTPUT_BYTES: int = 512 * 1024 * 1024


def preflight() -> str:
    """Ensure Trivy is available and return its version.

    Called once at startup so we fail fast with a clear message rather than
    discovering the problem mid-scan.
    """
    if shutil.which("trivy") is None:
        raise TrivyNotFoundError(
            "The 'trivy' binary was not found on PATH. Install it "
            "(e.g. 'brew install trivy') or run Code Guardian via Docker."
        )
    try:
        proc = subprocess.run(
            ["trivy", "--version"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
    except (subprocess.SubprocessError, OSError) as exc:  # pragma: no cover - defensive
        raise TrivyError(f"Failed to run 'trivy --version': {exc}") from exc
    version_line = proc.stdout.splitlines()[0] if proc.stdout else "unknown"
    logger.debug("Trivy preflight ok: %s", version_line)
    return version_line


def _run_trivy(
    cmd: list[str],
    output_path: Path,
    *,
    timeout: float,
    what: str,
    max_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
) -> dict[str, Any]:
    """Run a Trivy command that writes JSON to ``output_path`` and parse it.

    Trivy is told to write JSON to a temp file rather than stdout: large reports
    can be many megabytes, and a temp file avoids pipe-buffer pressure and keeps
    stdout clean. Before loading the file we check its size against
    ``max_output_bytes`` so a pathological report fails this repo cleanly instead
    of exhausting memory. The file is always removed once parsed.
    """
    logger.debug("Trivy command: %s", " ".join(cmd))
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        output_path.unlink(missing_ok=True)
        raise TrivyError(f"Trivy timed out after {timeout:.0f}s scanning {what}") from exc
    except OSError as exc:  # pragma: no cover - defensive
        output_path.unlink(missing_ok=True)
        raise TrivyError(f"Failed to execute Trivy: {exc}") from exc

    if proc.returncode != 0:
        output_path.unlink(missing_ok=True)
        stderr = proc.stderr.strip() or "(no stderr)"
        raise TrivyError(f"Trivy exited with code {proc.returncode} scanning {what}: {stderr}")

    try:
        size = output_path.stat().st_size
        if size > max_output_bytes:
            raise TrivyError(
                f"Trivy output for {what} is {size} bytes, exceeding the "
                f"{max_output_bytes}-byte limit; refusing to load it into memory"
            )
        logger.debug("Trivy report for %s is %d bytes", what, size)
        data = json.loads(output_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TrivyError(f"Could not read/parse Trivy output for {what}: {exc}") from exc
    finally:
        output_path.unlink(missing_ok=True)

    if not isinstance(data, dict):
        raise TrivyError(f"Trivy output for {what} was not a JSON object")
    return data


def _temp_output() -> Path:
    with tempfile.NamedTemporaryFile(
        mode="r", suffix=".json", prefix="code-guardian-", delete=False
    ) as tmp:
        return Path(tmp.name)


def scan_filesystem(
    target: Path,
    *,
    scanners: str = "vuln",
    severities: str | None = None,
    skip_dirs: tuple[str, ...] = DEFAULT_SKIP_DIRS,
    timeout: float = 600.0,
    max_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
) -> dict[str, Any]:
    """Run ``trivy fs`` on a local path and return the parsed JSON report."""
    target = target.resolve()
    if not target.exists():
        raise TrivyError(f"Scan target does not exist: {target}")

    output_path = _temp_output()
    cmd = [
        "trivy",
        "fs",
        "--scanners",
        scanners,
        "--format",
        "json",
        "--output",
        str(output_path),
        "--quiet",
    ]
    for skip in skip_dirs:
        cmd += ["--skip-dirs", skip]
    if severities:
        cmd += ["--severity", severities]
    cmd.append(str(target))

    logger.info("Scanning %s with Trivy (fs)", target)
    return _run_trivy(
        cmd, output_path, timeout=timeout, what=str(target), max_output_bytes=max_output_bytes
    )


def scan_repo(
    url: str,
    *,
    scanners: str = "vuln",
    severities: str | None = None,
    timeout: float = 600.0,
    max_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
) -> dict[str, Any]:
    """Run ``trivy repo`` on a remote URL (Trivy clones it) and return the report."""
    output_path = _temp_output()
    cmd = [
        "trivy",
        "repo",
        "--scanners",
        scanners,
        "--format",
        "json",
        "--output",
        str(output_path),
        "--quiet",
    ]
    if severities:
        cmd += ["--severity", severities]
    cmd.append(url)

    logger.info("Scanning %s with Trivy (repo)", url)
    return _run_trivy(
        cmd, output_path, timeout=timeout, what=url, max_output_bytes=max_output_bytes
    )
