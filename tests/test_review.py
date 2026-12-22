"""The clinician review ledger: accept / edit / reject, and what it refuses."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine import review  # noqa: E402
from engine.rules import RULES, RULES_VERSION  # noqa: E402
from engine.schema import AnswerError  # noqa: E402


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "DATA_DIR", tmp_path)
    monkeypatch.setattr(review, "REVIEW_FILE", tmp_path / "review.json")
    return tmp_path


def test_accept_is_written_to_the_review_file(store):
    decision = review.record("N01_FEVER", "accept", "Dr. Test", "")
    assert decision["status"] == "accept"
    assert decision["rules_version"] == RULES_VERSION
    data = json.loads((store / "review.json").read_text(encoding="utf-8"))
    assert data["decisions"]["N01_FEVER"]["reviewer"] == "Dr. Test"


def test_edit_and_reject_require_a_note(store):
    with pytest.raises(AnswerError):
        review.record("N01_FEVER", "edit", "Dr. Test", "")
    with pytest.raises(AnswerError):
        review.record("N01_FEVER", "reject", "Dr. Test", "  ")


def test_reviewer_is_required(store):
    with pytest.raises(AnswerError):
        review.record("N01_FEVER", "accept", "   ")


def test_unknown_rule_is_refused(store):
    with pytest.raises(KeyError):
        review.record("N99_NOT_A_RULE", "accept", "Dr. Test")


def test_invalid_status_is_refused(store):
    with pytest.raises(AnswerError):
        review.record("N01_FEVER", "approve", "Dr. Test")


def test_summary_counts_every_rule(store):
    review.record("N01_FEVER", "accept", "Dr. Test")
    review.record("N02_RIGORS", "reject", "Dr. Test", "Not an emergency in our service")
    summary = review.summary()
    assert summary["total_rules"] == len(RULES)
    assert summary["counts"]["accept"] == 1
    assert summary["counts"]["reject"] == 1
    assert summary["counts"]["pending"] == len(RULES) - 2
    assert summary["flagged_for_review"] >= 1


def test_decision_from_an_older_rule_set_is_marked_stale(store):
    data = {
        "schema": "nadir.review/1",
        "rules_version": "0.9.0",
        "decisions": {
            "N01_FEVER": {
                "status": "accept",
                "reviewer": "Dr. Old",
                "note": "",
                "updated_at": "2026-01-01T00:00:00+00:00",
                "rules_version": "0.9.0",
            }
        },
    }
    (store / "review.json").write_text(json.dumps(data), encoding="utf-8")
    assert review.summary()["stale"] == ["N01_FEVER"]


def test_api_round_trip(store):
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    assert client.get("/api/review").json()["summary"]["counts"]["pending"] == len(RULES)

    ok = client.post("/api/review", json={"rule_id": "N03_BREATHLESS_AT_REST", "status": "edit", "reviewer": "Dr. Test", "note": "Use 'cannot speak in full sentences'"})
    assert ok.status_code == 200
    assert ok.json()["summary"]["counts"]["edit"] == 1

    assert client.post("/api/review", json={"rule_id": "NOPE", "status": "accept", "reviewer": "Dr. Test"}).status_code == 404
    assert client.post("/api/review", json={"rule_id": "N01_FEVER", "status": "reject", "reviewer": "Dr. Test"}).status_code == 422
