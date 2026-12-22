"""Guardrails on the rule set itself.

These tests are the reason a future edit cannot quietly turn Nadir into an app
that clears patients, or into one that cites a source it does not have.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from cases import CASES  # noqa: E402
from engine.evaluator import catalog, evaluate, triage, validate  # noqa: E402
from engine.rules import RULES, SOURCES  # noqa: E402
from engine.schema import Action, AnswerError  # noqa: E402

TWO_ACTIONS = {"ER_NOW", "CONTACT_TODAY"}


def test_only_two_actions_exist():
    assert {a.value for a in Action} == TWO_ACTIONS


def test_no_rule_clears_the_patient():
    assert {r.action.value for r in RULES} <= TWO_ACTIONS
    assert not any(r.action.value == "HOME" for r in RULES)


def test_every_rule_cites_a_verified_source():
    for rule in RULES:
        assert rule.source_key in SOURCES, f"{rule.id} cites unknown source"
        src = SOURCES[rule.source_key]
        assert len(src.citation) > 40, f"{rule.id} citation too thin"
        assert len(src.locator) > 15, f"{rule.id} has no specific locator"
        assert src.year >= 2012
        assert src.url.startswith("https://")
        # No bare "guidelines say" without a section: the locator must name one.
        assert any(
            token in src.locator.lower()
            for token in ("section", "table", "recommendation", "figure", "part", "introduction", "definition", "update")
        ), f"{rule.id} locator does not name a section"


def test_rule_ids_unique_and_ordered():
    ids = [r.id for r in RULES]
    assert len(ids) == len(set(ids))
    orders = [r.order for r in RULES]
    assert len(orders) == len(set(orders)), "two rules share an order value"


def test_every_rule_has_bilingual_reasoning():
    for rule in RULES:
        assert rule.title_en and rule.title_ar
        assert rule.rationale_en and rule.rationale_ar
        assert rule.advice_en and rule.advice_ar


def test_review_flags_are_documented():
    """Every rule flagged for clinical review carries a note saying why."""
    for rule in RULES:
        if rule.needs_clinical_review:
            assert rule.review_note_en and rule.review_note_ar, rule.id


def test_deterministic():
    for c in CASES:
        first = triage(c["answers"], c["context"], evaluated_at="2026-01-01T00:00:00+00:00")
        second = triage(c["answers"], c["context"], evaluated_at="2026-01-01T00:00:00+00:00")
        assert first["action"] == second["action"]
        assert [r["id"] for r in first["matched_rules"]] == [r["id"] for r in second["matched_rules"]]


def test_fever_dominates_anything_milder():
    """A fever can never be outranked by a contact-today rule."""
    a = validate(
        {
            "temp_c": 38.2,
            "chills": "chills",
            "breathing": "exertion",
            "alertness": "normal",
            "bleeding": "minor",
            "intake": "reduced",
            "mouth": "sores_eating",
            "bowel": "diarrhea",
        },
        {},
    )
    fired = evaluate(a)
    assert fired[0].action == Action.ER_NOW
    assert fired[0].id == "N01_FEVER"


def test_default_rule_always_available():
    a = validate(
        {
            "temp_c": 36.6,
            "chills": "none",
            "breathing": "normal",
            "alertness": "normal",
            "bleeding": "none",
            "intake": "normal",
            "mouth": "none",
            "bowel": "normal",
        },
        {},
    )
    fired = evaluate(a)
    assert fired and fired[0].id == "N19_DEFAULT_CONTACT_TODAY"
    assert fired[0].action == Action.CONTACT_TODAY


@pytest.mark.parametrize(
    "answers",
    [
        {"temp_c": 99.0},  # out of range
        {"temp_c": "hot"},  # not a number
        {"chills": "maybe"},  # unknown option
        {},  # nothing answered
    ],
)
def test_bad_input_is_rejected(answers):
    with pytest.raises(AnswerError):
        validate(answers, {})


def test_catalog_exposes_sources_for_offline_use():
    data = catalog()
    assert data["rules_version"]
    assert len(data["rules"]) == len(RULES)
    assert data["sources"]
    for rule in data["rules"]:
        assert rule["source"]["citation"]
        assert rule["condition"]
