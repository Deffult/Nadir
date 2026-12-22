"""Clinician review ledger.

A reviewer opens /review, reads each rule with its citation, and records
accept / edit / reject with a note. Decisions are written to a JSON file so the
project carries its own review state in git, with no database.

Rules:
  * accept may stand alone; edit and reject require a note saying why.
  * a decision records who made it, when, and against which rule-set version, so
    a later rule change shows up as a decision that needs re-review.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from .rules import RULES, RULES_VERSION
from .schema import AnswerError

DATA_DIR = Path(os.environ.get("NADIR_DATA_DIR", Path(__file__).resolve().parents[1] / "data"))
REVIEW_FILE = DATA_DIR / "review.json"
VALID_STATUS = ("accept", "edit", "reject")


def _empty() -> Dict[str, Any]:
    return {"schema": "nadir.review/1", "rules_version": RULES_VERSION, "decisions": {}}


def load() -> Dict[str, Any]:
    if not REVIEW_FILE.exists():
        return _empty()
    try:
        data = json.loads(REVIEW_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return _empty()
    data.setdefault("decisions", {})
    data.setdefault("schema", "nadir.review/1")
    data.setdefault("rules_version", RULES_VERSION)
    return data


def _save(data: Dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(DATA_DIR), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, REVIEW_FILE)


def record(rule_id: str, status: str, reviewer: str, note: str = "") -> Dict[str, Any]:
    if rule_id not in {r.id for r in RULES}:
        raise KeyError(rule_id)
    if status not in VALID_STATUS:
        raise AnswerError(f"status must be one of {VALID_STATUS}")
    if not reviewer.strip():
        raise AnswerError("a reviewer name is required")
    if status in ("edit", "reject") and not note.strip():
        raise AnswerError(f"a note is required when you {status} a rule")

    data = load()
    data["decisions"][rule_id] = {
        "status": status,
        "reviewer": reviewer.strip(),
        "note": note.strip(),
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rules_version": RULES_VERSION,
    }
    _save(data)
    return data["decisions"][rule_id]


def summary(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    data = data or load()
    decisions = data.get("decisions", {})
    counts = {"accept": 0, "edit": 0, "reject": 0, "pending": 0}
    stale = []
    for rule in RULES:
        decision = decisions.get(rule.id)
        if not decision:
            counts["pending"] += 1
            continue
        counts[decision["status"]] += 1
        if decision.get("rules_version") != RULES_VERSION:
            stale.append(rule.id)
    return {
        "rules_version": RULES_VERSION,
        "total_rules": len(RULES),
        "counts": counts,
        "stale": stale,
        "flagged_for_review": len([r for r in RULES if r.needs_clinical_review]),
    }
