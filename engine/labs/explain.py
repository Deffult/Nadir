"""Turn parsed lab items into a neutral explanation and questions to ask.

What this module may say:
  * the test name, the number, the unit, and the range printed on the report
  * whether the number sits inside or outside that printed range (arithmetic)
What it may never say:
  * what the value means clinically, a diagnosis, a treatment, a dose, or that
    care can be delayed.

The forbidden-phrase guard in tests/test_labs_explain.py enforces that.
"""
from __future__ import annotations

from typing import Any, Dict, List

LAB_VERSION = "1.0.0"

LAB_DISCLAIMER_EN = (
    "Nadir repeats what your report says. It does not interpret the numbers, it does not "
    "diagnose anything, and it does not tell you what treatment to have. Only your oncology "
    "team can say what these values mean for you."
)
LAB_DISCLAIMER_AR = (
    "نذير يكرر ما يقوله تقريرك فقط. لا يفسّر الأرقام، ولا يشخّص أي شيء، ولا يخبرك بأي علاج. "
    "فريق الأورام وحده هو من يستطيع أن يقول ما تعنيه هذه القيم بالنسبة لك."
)

POSITION_WORDS = {
    "below": {"en": "below", "ar": "أقل من"},
    "above": {"en": "above", "ar": "أعلى من"},
    "inside": {"en": "inside", "ar": "داخل"},
    "none": {"en": "not compared", "ar": "لم تُقارن"},
}


def _fmt(item: Dict[str, Any]) -> str:
    unit = f" {item['unit']}" if item.get("unit") else ""
    return f"{item['value']}{unit}"


def explain_item(item: Dict[str, Any]) -> Dict[str, str]:
    label_en = item["label"]["en"]
    label_ar = item["label"]["ar"]
    value_en = _fmt(item)
    value_ar = _fmt(item)
    rng = item.get("range_text")
    unit = f" {item['unit']}" if item.get("unit") else ""
    pos = item.get("position", "none")

    if not rng:
        return {
            "en": (
                f"{label_en}: {value_en}. The report does not print a reference range for this "
                f"value, so Nadir does not compare it with anything."
            ),
            "ar": (
                f"{label_ar}: {value_ar}. التقرير لا يذكر مجالًا مرجعيًا لهذه القيمة، لذلك لا "
                f"يقارنها نذير بأي شيء."
            ),
        }

    if pos == "inside":
        return {
            "en": (
                f"{label_en}: {value_en}. The reference range printed on the report is "
                f"{rng}{unit}. This value is inside that range."
            ),
            "ar": (
                f"{label_ar}: {value_ar}. المجال المرجعي المطبوع في التقرير هو {rng}{unit}. "
                f"هذه القيمة داخل ذلك المجال."
            ),
        }
    if pos in ("below", "above"):
        word_en = POSITION_WORDS[pos]["en"]
        word_ar = POSITION_WORDS[pos]["ar"]
        return {
            "en": (
                f"{label_en}: {value_en}. The reference range printed on the report is "
                f"{rng}{unit}. This value is {word_en} that range."
            ),
            "ar": (
                f"{label_ar}: {value_ar}. المجال المرجعي المطبوع في التقرير هو {rng}{unit}. "
                f"هذه القيمة {word_ar} ذلك المجال."
            ),
        }
    return {
        "en": f"{label_en}: {value_en}. The report prints a range of {rng}{unit}.",
        "ar": f"{label_ar}: {value_ar}. التقرير يذكر مجالًا قدره {rng}{unit}.",
    }


def unread_explanation(raw: str) -> Dict[str, str]:
    safe = raw.strip()[:120]
    return {
        "en": f"Not read confidently: \"{safe}\". Nadir does not guess a number here.",
        "ar": f"لم تُقرأ بثقة: \"{safe}\". لا يخمّن نذير رقمًا هنا.",
    }


def _ask_value(item: Dict[str, Any]) -> Dict[str, str]:
    unit = f" {item['unit']}" if item.get("unit") else ""
    rng = item.get("range_text") or ""
    pos = item.get("position")
    side_en = "below" if pos == "below" else "above"
    side_ar = "أقل من" if pos == "below" else "أعلى من"
    return {
        "en": (
            f"My {item['label']['en']} is {item['value']}{unit}, which is {side_en} the range "
            f"printed on my report ({rng}{unit}). What does that mean for me, and does anything "
            f"need to change before my next treatment?"
        ),
        "ar": (
            f"{item['label']['ar']} عندي {item['value']}{unit}، وهو {side_ar} المجال المطبوع في "
            f"تقريري ({rng}{unit}). ماذا يعني ذلك بالنسبة لي، وهل يحتاج شيء إلى تغيير قبل علاجي "
            f"القادم؟"
        ),
    }


PADDING_QUESTIONS: List[Dict[str, str]] = [
    {
        "en": "Are these results what you expected for me at this point in my treatment?",
        "ar": "هل هذه النتائج متوقعة بالنسبة لي في هذه المرحلة من العلاج؟",
    },
    {
        "en": "Does anything in these numbers change what happens at my next appointment?",
        "ar": "هل يغيّر أي شيء في هذه الأرقام ما سيحدث في موعدي القادم؟",
    },
    {
        "en": "Is there anything I should know before my next treatment?",
        "ar": "هل هناك شيء يجب أن أعرفه قبل علاجي القادم؟",
    },
]


def build_questions(items: List[Dict[str, Any]], unread: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Three to five specific questions, drawn from the values outside the printed range."""
    outside = [i for i in items if i.get("position") in ("below", "above")]
    questions: List[Dict[str, str]] = []

    for item in outside[:4]:
        questions.append(_ask_value(item))

    if unread:
        raw = unread[0]["raw"].strip()[:100]
        questions.append({
            "en": f"One line on my report could not be read clearly (\"{raw}\"). Can we go through it together?",
            "ar": f"سطر في تقريري لم يُقرأ بوضوح (\"{raw}\"). هل يمكن أن نراجعه معًا؟",
        })

    if len(outside) > 4:
        extra = len(outside) - 4
        questions.append({
            "en": f"There are {extra} more values outside the printed range on the report. Can we go through all of them?",
            "ar": f"هناك {extra} قيم أخرى خارج المجال المطبوع في التقرير. هل يمكن أن نراجعها كلها؟",
        })

    for pad in PADDING_QUESTIONS:
        if len(questions) >= 3:
            break
        questions.append(pad)

    return questions[:5]


def explain_report(parsed: Dict[str, Any], source: Dict[str, Any] | None = None) -> Dict[str, Any]:
    items = []
    for item in parsed["items"]:
        enriched = dict(item)
        enriched["explanation"] = explain_item(item)
        items.append(enriched)

    unread = []
    for row in parsed["unread"]:
        enriched = dict(row)
        enriched["explanation"] = unread_explanation(row["raw"])
        unread.append(enriched)

    return {
        "schema": "nadir.labs/1",
        "lab_version": LAB_VERSION,
        "items": items,
        "unread": unread,
        "counts": parsed["counts"],
        "questions": build_questions(parsed["items"], parsed["unread"]),
        "disclaimer": {"en": LAB_DISCLAIMER_EN, "ar": LAB_DISCLAIMER_AR},
        "source": source or {},
    }
