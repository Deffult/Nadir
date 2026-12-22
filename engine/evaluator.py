"""Deterministic evaluation of the Nadir rule set.

`evaluate()` is a pure function of (answers, context): same input, same output,
same rule ids, forever, for a given RULES_VERSION. It is the only place that
decides an action.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .questions import ALLOWED, DEFAULTS, QUESTIONS, CONTEXT_FIELDS
from .rules import (
    DISCLAIMER_AR,
    DISCLAIMER_EN,
    ENGINE_VERSION,
    PROTOTYPE_NOTICE_AR,
    PROTOTYPE_NOTICE_EN,
    RULES,
    RULES_VERSION,
    SOURCES,
)
from .schema import Action, AnswerError, Assessment, Rule

ACTION_LABELS = {
    Action.ER_NOW.value: {
        "en": "Go to the emergency room now",
        "ar": "اذهب إلى الطوارئ الآن",
    },
    Action.CONTACT_TODAY.value: {
        "en": "Contact your oncology team today",
        "ar": "تواصل مع فريق الأورام اليوم",
    },
}

ACTION_SHORT = {
    Action.ER_NOW.value: {"en": "Emergency now", "ar": "طوارئ الآن"},
    Action.CONTACT_TODAY.value: {"en": "Contact your team today", "ar": "تواصل مع فريقك اليوم"},
}


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def validate(answers: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Assessment:
    """Normalise and validate raw input. Raises AnswerError on anything unknown."""
    if not isinstance(answers, dict):
        raise AnswerError("answers must be an object")

    clean: Dict[str, Any] = {}
    for q in QUESTIONS:
        qid = q["id"]
        if qid not in answers:
            raise AnswerError(f"missing answer: {qid}")
        raw = answers[qid]
        if q["kind"] == "temperature":
            if raw is None or raw == "" or raw == "unknown":
                clean[qid] = None
                continue
            try:
                value = float(raw)
            except (TypeError, ValueError):
                raise AnswerError(f"{qid} must be a number or null") from None
            if not (q["min"] <= value <= q["max"]):
                raise AnswerError(f"{qid} out of range ({q['min']}-{q['max']} C)")
            clean[qid] = round(value, 1)
        else:
            if raw not in ALLOWED[qid]:
                raise AnswerError(f"{qid} must be one of {ALLOWED[qid]}")
            clean[qid] = raw

    ctx: Dict[str, Any] = dict(DEFAULTS)
    raw_ctx = context or {}
    if "respondent" in raw_ctx:
        if raw_ctx["respondent"] not in ALLOWED["respondent"]:
            raise AnswerError("respondent must be 'patient' or 'caregiver'")
        ctx["respondent"] = raw_ctx["respondent"]
    if raw_ctx.get("days_since_chemo") not in (None, ""):
        try:
            days = int(raw_ctx["days_since_chemo"])
        except (TypeError, ValueError):
            raise AnswerError("days_since_chemo must be a whole number of days") from None
        if not (0 <= days <= 365):
            raise AnswerError("days_since_chemo out of range (0-365)")
        ctx["days_since_chemo"] = days
    else:
        ctx["days_since_chemo"] = None

    return Assessment(answers=clean, context=ctx)


# ---------------------------------------------------------------------------
# Condition interpreter (mirrored exactly in app/static/engine.js)
# ---------------------------------------------------------------------------
def _cmp(op: str, left: Any, right: Any) -> bool:
    if op == "gte":
        return left is not None and left >= right
    if op == "gt":
        return left is not None and left > right
    if op == "lte":
        return left is not None and left <= right
    if op == "lt":
        return left is not None and left < right
    if op == "eq":
        return left == right
    if op == "in":
        return left in right
    if op == "is_null":
        return left is None
    if op == "not_null":
        return left is not None
    raise ValueError(f"unknown operator: {op}")


def matches(condition: Dict[str, Any], assessment: Assessment) -> bool:
    if "all" in condition:
        return all(matches(c, assessment) for c in condition["all"])
    if "any" in condition:
        return any(matches(c, assessment) for c in condition["any"])
    if "not" in condition:
        return not matches(condition["not"], assessment)
    field = condition["field"]
    return _cmp(condition["op"], assessment.get(field), condition.get("value"))


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def rule_payload(rule: Rule) -> Dict[str, Any]:
    data = rule.as_dict()
    data["source"] = SOURCES[rule.source_key].as_dict()
    return data


def evaluate(assessment: Assessment) -> List[Rule]:
    """Return every rule that fired, most severe first, then by rule order."""
    fired = [r for r in RULES if matches(r.condition, assessment)]
    # A fallback rule ("nothing else fired") is only meaningful on its own; keep
    # the matched list to the rules that actually describe the findings.
    specific = [r for r in fired if not r.fallback]
    if specific:
        fired = specific
    fired.sort(key=lambda r: (-r.action.severity, r.order))
    return fired


def triage(
    answers: Dict[str, Any],
    context: Optional[Dict[str, Any]] = None,
    lang: str = "en",
    evaluated_at: Optional[str] = None,
    audit_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate, evaluate, and return the full decision payload."""
    assessment = validate(answers, context)
    fired = evaluate(assessment)
    if not fired:
        # Cannot happen: N19_DEFAULT_CONTACT_TODAY has an always-true condition.
        # If it ever does, fail towards the professional, never towards silence.
        raise RuntimeError("no rule fired - rule set is malformed")

    primary = fired[0]
    when = evaluated_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    record_id = audit_id or str(uuid.uuid4())

    return {
        "schema": "nadir.decision/1",
        "audit_id": record_id,
        "evaluated_at": when,
        "lang": lang,
        "rules_version": RULES_VERSION,
        "engine_version": ENGINE_VERSION,
        "action": primary.action.value,
        "action_label": ACTION_LABELS[primary.action.value],
        "action_short": ACTION_SHORT[primary.action.value],
        "primary_rule": rule_payload(primary),
        "matched_rules": [rule_payload(r) for r in fired],
        "answers": assessment.answers,
        "context": assessment.context,
        "disclaimer": {"en": DISCLAIMER_EN, "ar": DISCLAIMER_AR},
        "prototype_notice": {"en": PROTOTYPE_NOTICE_EN, "ar": PROTOTYPE_NOTICE_AR},
        "needs_clinical_review": sorted({r.id for r in fired if r.needs_clinical_review}),
    }


def audit_record(result: Dict[str, Any]) -> Dict[str, Any]:
    """The compact, locally-stored record of one decision."""
    return {
        "schema": "nadir.audit/1",
        "id": result["audit_id"],
        "ts": result["evaluated_at"],
        "rules_version": result["rules_version"],
        "engine_version": result["engine_version"],
        "lang": result["lang"],
        "action": result["action"],
        "primary_rule": result["primary_rule"]["id"],
        "matched_rules": [r["id"] for r in result["matched_rules"]],
        "answers": result["answers"],
        "context": result["context"],
    }


def catalog() -> Dict[str, Any]:
    """Everything the client needs to run the same rules offline."""
    return {
        "rules_version": RULES_VERSION,
        "engine_version": ENGINE_VERSION,
        "questions": QUESTIONS,
        "context_fields": CONTEXT_FIELDS,
        "allowed": ALLOWED,
        "action_labels": ACTION_LABELS,
        "action_short": ACTION_SHORT,
        "disclaimer": {"en": DISCLAIMER_EN, "ar": DISCLAIMER_AR},
        "prototype_notice": {"en": PROTOTYPE_NOTICE_EN, "ar": PROTOTYPE_NOTICE_AR},
        "sources": {k: v.as_dict() for k, v in SOURCES.items()},
        "rules": [rule_payload(r) for r in sorted(RULES, key=lambda r: r.order)],
    }
