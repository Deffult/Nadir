"""The offline JavaScript engine must produce the same actions as the server.

The browser has to work with no network, so the rule data is shipped to it and
interpreted by app/static/engine.js. This test replays every clinical case
through node and compares it with the Python engine.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from engine.build_static import build  # noqa: E402


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_js_engine_matches_python():
    build()
    proc = subprocess.run(
        ["node", str(ROOT / "tools" / "parity.mjs")],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["total"] >= 30
    assert data["mismatches"] == [], data["mismatches"]
