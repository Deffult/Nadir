"""Nadir core types.

Nadir is a triage *aid*: it maps a small set of patient-reported findings onto one
of three actions using rules transcribed from published oncology guidance. It does
not diagnose anything and it is not a substitute for a clinician.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class Action(str, Enum):
    """The only two outcomes Nadir may return.

    There is deliberately no "stay home" or "wait" outcome. Nadir never clears
    anyone: the mildest thing it can say is "contact your oncology team today".
    """

    ER_NOW = "ER_NOW"
    CONTACT_TODAY = "CONTACT_TODAY"

    @property
    def severity(self) -> int:
        return _SEVERITY[self]


_SEVERITY = {Action.ER_NOW: 3, Action.CONTACT_TODAY: 2}


@dataclass(frozen=True)
class Source:
    """A published source a rule is transcribed from.

    `locator` must be specific enough for a clinician to find the sentence:
    section, table or recommendation number.
    """

    key: str
    citation: str
    locator: str
    year: int
    url: str

    def as_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "citation": self.citation,
            "locator": self.locator,
            "year": self.year,
            "url": self.url,
        }


@dataclass(frozen=True)
class Rule:
    """One deterministic decision rule.

    `condition` is data, not code, so the same rule set can be evaluated by the
    Python engine and by the offline JavaScript engine without divergence.
    """

    id: str
    order: int
    action: Action
    title_en: str
    title_ar: str
    rationale_en: str
    rationale_ar: str
    advice_en: str
    advice_ar: str
    condition: Dict[str, Any]
    source_key: str
    needs_clinical_review: bool = False
    review_note_en: str = ""
    review_note_ar: str = ""
    fallback: bool = False

    def as_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "order": self.order,
            "action": self.action.value,
            "title": {"en": self.title_en, "ar": self.title_ar},
            "rationale": {"en": self.rationale_en, "ar": self.rationale_ar},
            "advice": {"en": self.advice_en, "ar": self.advice_ar},
            "condition": self.condition,
            "source_key": self.source_key,
            "needs_clinical_review": self.needs_clinical_review,
            "fallback": self.fallback,
            "review_note": {"en": self.review_note_en, "ar": self.review_note_ar},
        }


@dataclass
class Assessment:
    """A validated set of answers plus the context around them."""

    answers: Dict[str, Any]
    context: Dict[str, Any] = field(default_factory=dict)

    def get(self, key: str) -> Any:
        if key in self.answers:
            return self.answers[key]
        return self.context.get(key)


class AnswerError(ValueError):
    """Raised when an answer is missing, out of range, or not a known option."""
