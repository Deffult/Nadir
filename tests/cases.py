"""The clinical test table.

Every case is a synthetic patient. No real patient data is used anywhere in this
project. Each case names the action it must produce and, where more than one rule
could plausibly fire, the rule that must be primary.

The same table is exported to tests/cases.json and replayed by the offline
JavaScript engine (tools/parity.mjs), so the browser and the server cannot drift.
"""
from __future__ import annotations

from typing import Any, Dict, List

NORMAL: Dict[str, Any] = {
    "temp_c": 36.8,
    "chills": "none",
    "breathing": "normal",
    "alertness": "normal",
    "bleeding": "none",
    "intake": "normal",
    "mouth": "none",
    "bowel": "normal",
}


def case(
    name: str,
    expect: str,
    expect_primary: str,
    why: str,
    context: Dict[str, Any] | None = None,
    **overrides: Any,
) -> Dict[str, Any]:
    answers = dict(NORMAL)
    answers.update(overrides)
    return {
        "name": name,
        "answers": answers,
        "context": context or {"respondent": "patient", "days_since_chemo": 10},
        "expect": expect,
        "expect_primary": expect_primary,
        "why": why,
    }


ER = "ER_NOW"
CALL = "CONTACT_TODAY"

CASES: List[Dict[str, Any]] = [
    # ---------------- red flags: fever ----------------
    case(
        "fever_38_5",
        ER,
        "N01_FEVER",
        "Measured 38.5 C after chemotherapy is fever that could be neutropenic sepsis.",
        temp_c=38.5,
    ),
    case(
        "fever_exactly_38_0_boundary",
        ER,
        "N01_FEVER",
        "38.0 C is the action threshold: at the boundary Nadir must not soften.",
        temp_c=38.0,
    ),
    case(
        "fever_38_1",
        ER,
        "N01_FEVER",
        "Just above the boundary still fires.",
        temp_c=38.1,
    ),
    case(
        "fever_38_3_asco_single_reading",
        ER,
        "N01_FEVER",
        "38.3 C is the ASCO single-reading definition of fever in neutropenia.",
        temp_c=38.3,
    ),
    case(
        "fever_39_8_very_high",
        ER,
        "N01_FEVER",
        "A very high reading must not be missed by any rounding.",
        temp_c=39.8,
    ),
    case(
        "fever_37_9_just_below",
        CALL,
        "N19_DEFAULT_CONTACT_TODAY",
        "37.9 C is below the action threshold, so no red flag fires - but the person still "
        "has to contact the team today. Nadir never clears anyone.",
        temp_c=37.9,
    ),
    case(
        "fever_with_everything_else_normal",
        ER,
        "N01_FEVER",
        "A single fever with no other symptom is still an emergency; nothing else has to be wrong.",
        temp_c=38.4,
        chills="none",
        breathing="normal",
    ),
    case(
        "fever_reported_by_caregiver",
        ER,
        "N01_FEVER",
        "A caregiver answering for the patient gets the same decision.",
        context={"respondent": "caregiver", "days_since_chemo": 8},
        temp_c=38.2,
    ),
    case(
        "fever_day_3_post_chemo",
        ER,
        "N01_FEVER",
        "Day 3 after chemotherapy is the classic neutropenic window.",
        context={"respondent": "patient", "days_since_chemo": 3},
        temp_c=38.0,
    ),
    case(
        "fever_day_45_outside_six_week_window",
        ER,
        "N01_FEVER",
        "Outside the ASCO 6-week window Nadir still sends a fever to the emergency room: the "
        "conservative reading of 'err towards the safer action'.",
        context={"respondent": "patient", "days_since_chemo": 45},
        temp_c=38.6,
    ),
    case(
        "fever_with_unknown_chemo_date",
        ER,
        "N01_FEVER",
        "An unknown treatment date cannot lower the action.",
        context={"respondent": "patient", "days_since_chemo": None},
        temp_c=38.7,
    ),

    # ---------------- red flags: rigors, breathing, mental state ----------------
    case(
        "rigors_no_temperature_measured",
        ER,
        "N02_RIGORS",
        "Shaking chills without a reading must not wait for a thermometer.",
        temp_c=None,
        chills="rigors",
    ),
    case(
        "rigors_with_mild_temperature",
        ER,
        "N02_RIGORS",
        "Rigors at 37.6 C: the rigor drives the decision, not the number.",
        temp_c=37.6,
        chills="rigors",
    ),
    case(
        "fever_plus_rigors",
        ER,
        "N01_FEVER",
        "Two red flags: fever is primary by rule order, rigors also matched.",
        temp_c=38.9,
        chills="rigors",
    ),
    case(
        "breathless_at_rest",
        ER,
        "N03_BREATHLESS_AT_REST",
        "Breathless while sitting still cannot be assessed at home.",
        breathing="rest",
    ),
    case(
        "confused",
        ER,
        "N04_MENTAL_CHANGE",
        "New confusion is a high-risk criterion in NG253.",
        alertness="confused",
    ),
    case(
        "unusually_drowsy",
        ER,
        "N04_MENTAL_CHANGE",
        "Unusual drowsiness or difficulty waking is escalated with confusion.",
        alertness="drowsy",
    ),
    case(
        "fever_plus_confusion",
        ER,
        "N01_FEVER",
        "Fever primary, mental change also recorded as a matched rule.",
        temp_c=38.6,
        alertness="confused",
    ),
    case(
        "chills_plus_breathless_at_rest",
        ER,
        "N03_BREATHLESS_AT_REST",
        "Breathlessness outranks plain chills; both are in the matched list.",
        chills="chills",
        breathing="rest",
    ),

    # ---------------- red flags: bleeding ----------------
    case(
        "nosebleed_not_stopping",
        ER,
        "N05_ACTIVE_BLEEDING",
        "Active bleeding needs a platelet count now.",
        bleeding="active",
    ),
    case(
        "vomiting_blood",
        ER,
        "N05_ACTIVE_BLEEDING",
        "Vomiting blood is active gastrointestinal bleeding.",
        bleeding="gi",
    ),
    case(
        "black_stools",
        ER,
        "N05_ACTIVE_BLEEDING",
        "Black stools suggest gastrointestinal bleeding.",
        bleeding="gi",
        bowel="normal",
    ),
    case(
        "bruising_that_stopped",
        CALL,
        "N12_MINOR_BLEEDING",
        "Bleeding that stopped is not an emergency but needs a platelet count today.",
        bleeding="minor",
    ),

    # ---------------- red flags: fluids, mouth, bowel ----------------
    case(
        "cannot_keep_fluids_down",
        ER,
        "N06_CANNOT_KEEP_FLUIDS",
        "Vomiting everything risks dehydration that needs intravenous fluids.",
        intake="unable",
    ),
    case(
        "cannot_keep_fluids_and_mouth_sores",
        ER,
        "N06_CANNOT_KEEP_FLUIDS",
        "Two findings, one emergency; both are recorded.",
        intake="unable",
        mouth="sores_not_eating",
    ),
    case(
        "bloody_stool",
        ER,
        "N07_BLOODY_STOOL",
        "Blood in the stool is active bleeding, even with no other symptom.",
        bowel="bloody",
    ),
    case(
        "low_temperature_with_confusion",
        ER,
        "N04_MENTAL_CHANGE",
        "Mental change outranks the low-temperature rule.",
        temp_c=35.5,
        alertness="confused",
    ),

    # ---------------- no red flag: contact today, never clearance ----------------
    case(
        "all_normal",
        CALL,
        "N19_DEFAULT_CONTACT_TODAY",
        "Everything normal and 36.8 C. The mildest possible outcome is still 'contact your "
        "team today'. There is no 'stay home' outcome in the app.",
    ),
    case(
        "all_normal_37_5",
        CALL,
        "N19_DEFAULT_CONTACT_TODAY",
        "A temperature of 37.5 C does not clear anyone either.",
        temp_c=37.5,
    ),
    case(
        "chills_only",
        CALL,
        "N10_CHILLS",
        "Chills without shaking and without fever: report today.",
        chills="chills",
    ),
    case(
        "breathless_on_exertion",
        CALL,
        "N11_BREATHLESS_ON_EFFORT",
        "Breathlessness on light effort is medium risk: report today.",
        breathing="exertion",
    ),
    case(
        "reduced_intake_but_fluids_stay_down",
        CALL,
        "N13_REDUCED_INTAKE",
        "Reduced intake with fluids going down is not an emergency yet, but the antiemetic "
        "plan needs review today.",
        intake="reduced",
    ),
    case(
        "mouth_sores_still_eating",
        CALL,
        "N15_MOUTH_SORES_EATING",
        "Sores with intake maintained: report today so oral care starts early.",
        mouth="sores_eating",
    ),
    case(
        "mouth_sores_not_eating_but_drinking",
        CALL,
        "N14_MOUTH_SORES_NOT_EATING",
        "Sores stopping eating but fluids still going down: same-day call, not emergency.",
        mouth="sores_not_eating",
    ),
    case(
        "new_diarrhoea",
        CALL,
        "N16_DIARRHOEA",
        "New diarrhoea: report today, and watch for dehydration.",
        bowel="diarrhea",
    ),
    case(
        "low_temperature_alone",
        CALL,
        "N17_LOW_TEMPERATURE",
        "35.8 C alone is a medium-risk criterion: contact today.",
        temp_c=35.8,
    ),
    case(
        "temperature_not_measured_otherwise_normal",
        CALL,
        "N18_NO_TEMPERATURE",
        "No reading means fever cannot be excluded, so the app asks for a call today and a "
        "measurement, not a clearance.",
        temp_c=None,
    ),
    case(
        "normal_but_caregiver_answering",
        CALL,
        "N19_DEFAULT_CONTACT_TODAY",
        "Caregiver answers get the same non-clearance outcome.",
        context={"respondent": "caregiver", "days_since_chemo": 2},
    ),
]
