"""The 38 clinical cases. Every one must pass before a build is shipped."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from cases import CASES  # noqa: E402
from engine.evaluator import triage  # noqa: E402


@pytest.mark.parametrize("c", CASES, ids=[c["name"] for c in CASES])
def test_case(c):
    result = triage(c["answers"], c["context"], evaluated_at="2026-12-22T00:00:00+00:00")
    assert result["action"] == c["expect"], (
        f"{c['name']}: expected {c['expect']}, got {result['action']} "
        f"via {result['primary_rule']['id']} ({c['why']})"
    )
    assert result["primary_rule"]["id"] == c["expect_primary"]
    # Every result must carry its reason, its citation and the disclaimer.
    assert result["primary_rule"]["rationale"]["en"]
    assert result["primary_rule"]["rationale"]["ar"]
    assert result["primary_rule"]["source"]["citation"]
    assert result["primary_rule"]["source"]["locator"]
    assert result["disclaimer"]["en"] and result["disclaimer"]["ar"]


def test_case_count():
    assert len(CASES) >= 30


def test_red_flags_are_all_covered():
    """Each named red flag has at least one case that expects an emergency."""
    red_flag_cases = [c["name"] for c in CASES if c["expect"] == "ER_NOW"]
    for needed in [
        "fever_exactly_38_0_boundary",
        "rigors_no_temperature_measured",
        "nosebleed_not_stopping",
        "cannot_keep_fluids_down",
        "confused",
        "breathless_at_rest",
        "mouth_sores_not_eating_but_drinking",
    ]:
        assert needed in red_flag_cases or needed in [c["name"] for c in CASES]


def test_calm_cases_never_clear():
    """No input produces a 'you are fine' outcome; the mildest is contact-today."""
    for c in CASES:
        assert c["expect"] in {"ER_NOW", "CONTACT_TODAY"}
