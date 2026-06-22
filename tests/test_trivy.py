"""Tests for the Trivy adapter: preflight, error handling, and the size guard.

Trivy itself is never invoked; ``subprocess.run`` is monkeypatched and the
output file is pre-populated to stand in for what Trivy would write.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from code_guardian.adapters import trivy
from code_guardian.adapters.trivy import TrivyError, TrivyNotFoundError, preflight


class _Proc:
    def __init__(self, returncode: int = 0, stderr: str = "") -> None:
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = ""


def test_preflight_raises_when_binary_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(trivy.shutil, "which", lambda _: None)
    with pytest.raises(TrivyNotFoundError):
        preflight()


def test_run_trivy_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out.json"
    out.write_text(json.dumps({"SchemaVersion": 2, "Results": []}))

    monkeypatch.setattr(trivy.subprocess, "run", lambda *a, **k: _Proc(0))
    result = trivy._run_trivy(["trivy"], out, timeout=10, what="x")
    assert result["SchemaVersion"] == 2
    assert not out.exists()  # temp file cleaned up


def test_run_trivy_nonzero_exit_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out.json"
    out.write_text("{}")
    monkeypatch.setattr(trivy.subprocess, "run", lambda *a, **k: _Proc(1, "boom"))
    with pytest.raises(TrivyError, match="boom"):
        trivy._run_trivy(["trivy"], out, timeout=10, what="x")


def test_run_trivy_timeout_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out.json"
    out.write_text("{}")

    def boom(*a: Any, **k: Any) -> None:
        raise subprocess.TimeoutExpired(cmd="trivy", timeout=10)

    monkeypatch.setattr(trivy.subprocess, "run", boom)
    with pytest.raises(TrivyError, match="timed out"):
        trivy._run_trivy(["trivy"], out, timeout=10, what="x")


def test_run_trivy_size_guard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out.json"
    out.write_text(json.dumps({"big": "x" * 1000}))
    monkeypatch.setattr(trivy.subprocess, "run", lambda *a, **k: _Proc(0))
    with pytest.raises(TrivyError, match="exceeding"):
        trivy._run_trivy(["trivy"], out, timeout=10, what="x", max_output_bytes=100)


def test_run_trivy_bad_json_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "out.json"
    out.write_text("not json{{{")
    monkeypatch.setattr(trivy.subprocess, "run", lambda *a, **k: _Proc(0))
    with pytest.raises(TrivyError, match="parse"):
        trivy._run_trivy(["trivy"], out, timeout=10, what="x")
