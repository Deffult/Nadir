"""The eight symptom questions and the two context fields.

Each option carries both languages so the questionnaire, the printable summary
and the audit record stay in one vocabulary. Option values are the contract
between the UI, the API and the rules: they never change without a rules-version
bump.
"""
from __future__ import annotations

from typing import Any, Dict, List

QUESTIONS: List[Dict[str, Any]] = [
    {
        "id": "temp_c",
        "kind": "temperature",
        "unit": "C",
        "min": 30.0,
        "max": 45.0,
        "allow_unknown": True,
        "label": {
            "en": "What is your temperature right now?",
            "ar": "ما درجة حرارتك الآن؟",
        },
        "help": {
            "en": "Measure it if you can. If you have no thermometer, choose 'not measured'.",
            "ar": "قِسها إن أمكن. وإذا لم يكن لديك ميزان حرارة، فاختر «لم تُقَس».",
        },
        "unknown_label": {"en": "Not measured", "ar": "لم تُقَس"},
    },
    {
        "id": "chills",
        "kind": "choice",
        "label": {"en": "Any chills?", "ar": "هل لديك قشعريرة؟"},
        "help": {
            "en": "Shaking chills mean you cannot stop shivering and your teeth may chatter.",
            "ar": "الارتجاف الشديد يعني أنك لا تستطيع إيقاف الرجفة وقد تصطك أسنانك.",
        },
        "options": [
            {"value": "none", "label": {"en": "No chills", "ar": "لا توجد قشعريرة"}},
            {"value": "chills", "label": {"en": "Chills", "ar": "قشعريرة"}},
            {"value": "rigors", "label": {"en": "Shaking chills I could not stop", "ar": "ارتجاف شديد لم أستطع إيقافه"}},
        ],
    },
    {
        "id": "breathing",
        "kind": "choice",
        "label": {"en": "How is your breathing?", "ar": "كيف هو تنفسك؟"},
        "help": {"en": "Think about right now.", "ar": "فكّر في حالتك الآن."},
        "options": [
            {"value": "normal", "label": {"en": "Normal", "ar": "طبيعي"}},
            {"value": "exertion", "label": {"en": "Short of breath on light effort", "ar": "ضيق نفس عند مجهود خفيف"}},
            {"value": "rest", "label": {"en": "Short of breath while sitting still", "ar": "ضيق نفس وأنا جالس"}},
        ],
    },
    {
        "id": "alertness",
        "kind": "choice",
        "label": {"en": "How alert are you?", "ar": "ما مدى وعيك؟"},
        "help": {
            "en": "Ask the person who is with you if you are unsure.",
            "ar": "اسأل من هو معك إن لم تكن متأكدًا.",
        },
        "options": [
            {"value": "normal", "label": {"en": "Normal and like myself", "ar": "طبيعي وكالمعتاد"}},
            {"value": "drowsy", "label": {"en": "Unusually sleepy or hard to wake", "ar": "نعاس غير معتاد أو صعوبة في الإيقاظ"}},
            {"value": "confused", "label": {"en": "Confused or saying things that make no sense", "ar": "مشوش أو أقول أشياء غير مفهومة"}},
        ],
    },
    {
        "id": "bleeding",
        "kind": "choice",
        "label": {"en": "Any bleeding or bruising?", "ar": "هل يوجد نزيف أو كدمات؟"},
        "help": {
            "en": "Include nosebleeds, gums, urine, vomit and stool.",
            "ar": "يشمل نزيف الأنف واللثة والبول والقيء والبراز.",
        },
        "options": [
            {"value": "none", "label": {"en": "None", "ar": "لا يوجد"}},
            {"value": "minor", "label": {"en": "New bruises or a bleed that stopped", "ar": "كدمات جديدة أو نزيف توقف"}},
            {"value": "active", "label": {"en": "Bleeding that will not stop", "ar": "نزيف لا يتوقف"}},
            {"value": "gi", "label": {"en": "Vomiting blood or black stools", "ar": "قيء دم أو براز أسود"}},
        ],
    },
    {
        "id": "intake",
        "kind": "choice",
        "label": {"en": "Can you keep food and fluids down?", "ar": "هل تستطيع إبقاء الأكل والسوائل؟"},
        "help": {"en": "Think about the last few hours.", "ar": "فكّر في الساعات القليلة الماضية."},
        "options": [
            {"value": "normal", "label": {"en": "Eating and drinking normally", "ar": "آكل وأشرب بشكل طبيعي"}},
            {"value": "reduced", "label": {"en": "Less than usual, but fluids stay down", "ar": "أقل من المعتاد، لكن السوائل تبقى"}},
            {"value": "unable", "label": {"en": "Vomiting, cannot keep fluids down", "ar": "أتقيأ ولا أستطيع إبقاء السوائل"}},
        ],
    },
    {
        "id": "mouth",
        "kind": "choice",
        "label": {"en": "Any sores or pain in your mouth?", "ar": "هل يوجد تقرحات أو ألم في فمك؟"},
        "help": {"en": "Sores, ulcers or pain that make eating harder.", "ar": "تقرحات أو ألم يجعل الأكل أصعب."},
        "options": [
            {"value": "none", "label": {"en": "None", "ar": "لا يوجد"}},
            {"value": "sores_eating", "label": {"en": "Sores, but I can still eat and drink", "ar": "تقرحات، لكنني أستطيع الأكل والشرب"}},
            {"value": "sores_not_eating", "label": {"en": "Sores stopping me eating or drinking", "ar": "تقرحات تمنعني من الأكل أو الشرب"}},
        ],
    },
    {
        "id": "bowel",
        "kind": "choice",
        "label": {"en": "Any change in your bowel movements?", "ar": "هل تغيّر التبرز؟"},
        "help": {"en": "New diarrhoea, or blood in the stool.", "ar": "إسهال جديد، أو دم في البراز."},
        "options": [
            {"value": "normal", "label": {"en": "Normal", "ar": "طبيعي"}},
            {"value": "diarrhea", "label": {"en": "New diarrhoea", "ar": "إسهال جديد"}},
            {"value": "bloody", "label": {"en": "Blood in the stool", "ar": "دم في البراز"}},
        ],
    },
]

CONTEXT_FIELDS: List[Dict[str, Any]] = [
    {
        "id": "days_since_chemo",
        "kind": "number",
        "min": 0,
        "max": 365,
        "allow_unknown": True,
        "label": {
            "en": "How many days ago was your last chemotherapy treatment?",
            "ar": "كم يومًا مرّ على آخر جلسة علاج كيميائي؟",
        },
        "help": {
            "en": "A rough number is fine. Leave it empty if you are not sure.",
            "ar": "رقم تقريبي يكفي. اتركه فارغًا إن لم تكن متأكدًا.",
        },
        "unknown_label": {"en": "Not sure", "ar": "غير متأكد"},
    },
    {
        "id": "respondent",
        "kind": "choice",
        "label": {"en": "Who is answering?", "ar": "من يجيب؟"},
        "options": [
            {"value": "patient", "label": {"en": "The patient", "ar": "المريض"}},
            {"value": "caregiver", "label": {"en": "A family member or caregiver", "ar": "أحد أفراد الأسرة أو مرافق"}},
        ],
    },
]

# Allowed answer values per question, used for validation.
ALLOWED: Dict[str, List[str]] = {
    q["id"]: [o["value"] for o in q["options"]] for q in QUESTIONS if q["kind"] == "choice"
}
ALLOWED["respondent"] = [o["value"] for o in CONTEXT_FIELDS[1]["options"]]

DEFAULTS = {"respondent": "patient"}
