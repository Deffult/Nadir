"""API contract tests. The server must reject junk and always return a reason."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from cases import NORMAL  # noqa: E402

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["rules_version"]


def test_catalog():
    r = client.get("/api/catalog")
    assert r.status_code == 200
    body = r.json()
    assert len(body["questions"]) == 8
    assert len(body["rules"]) >= 10
    assert body["disclaimer"]["en"]


def test_triage_fever():
    r = client.post("/api/triage", json={"answers": {**NORMAL, "temp_c": 38.4}, "context": {}})
    assert r.status_code == 200
    body = r.json()
    assert body["action"] == "ER_NOW"
    assert body["primary_rule"]["id"] == "N01_FEVER"
    assert body["primary_rule"]["source"]["citation"]
    assert "not a diagnosis" in body["disclaimer"]["en"]
    assert body["prototype_notice"]["en"]
    assert body["audit_record"]["action"] == "ER_NOW"
    assert body["audit_record"]["primary_rule"] == "N01_FEVER"


def test_triage_normal_still_contacts():
    r = client.post("/api/triage", json={"answers": NORMAL, "context": {}})
    assert r.status_code == 200
    assert r.json()["action"] == "CONTACT_TODAY"


@pytest.mark.parametrize(
    "payload",
    [
        {"answers": {**NORMAL, "temp_c": 99.0}, "context": {}},
        {"answers": {**NORMAL, "chills": "maybe"}, "context": {}},
        {"answers": {"temp_c": 37.0}, "context": {}},
    ],
)
def test_triage_rejects_bad_input(payload):
    r = client.post("/api/triage", json=payload)
    assert r.status_code == 422


def test_arabic_result_is_returned():
    r = client.post(
        "/api/triage",
        json={"answers": {**NORMAL, "temp_c": 38.6}, "context": {}, "lang": "ar"},
    )
    body = r.json()
    assert body["lang"] == "ar"
    assert body["action_label"]["ar"]
    assert body["primary_rule"]["rationale"]["ar"]


def test_index_is_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "Nadir" in r.text


def test_service_worker_is_served_at_root():
    r = client.get("/sw.js")
    assert r.status_code == 200
    assert "addEventListener" in r.text
