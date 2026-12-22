"""The Arabic voice matcher, replayed through Node. No microphone required."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_voice_matcher():
    proc = subprocess.run(
        ["node", str(ROOT / "tools" / "voice_test.mjs")],
        capture_output=True, text=True, cwd=str(ROOT), timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["mismatches"] == [], data["mismatches"]
    assert data["ambiguous"] == [], f"ambiguous speech must not be resolved: {data['ambiguous']}"
    assert data["total"] >= 25
