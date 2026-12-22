"""Nadir rule set - the single documented file for all clinical logic.

DESIGN CONTRACT
---------------
* Deterministic: a rule is a pure function of the answers. No clocks, no
  randomness, no network, no model calls.
* Versioned: RULES_VERSION changes whenever a condition, action, threshold or
  citation changes. Every stored decision records the version that produced it.
* Two actions only. Nadir never says "stay home", "wait", or "you are fine".
  The mildest thing it can say is "contact your oncology team today".
* Every rule carries a published source with a locator specific enough for a
  clinician to find the sentence. If a claim could not be cited, it is not here.
* Where a guideline does not literally speak in patient-facing terms (for
  example "breathless at rest" vs the guideline's "new need for oxygen"), the
  mapping is Nadir's own inference and the rule is flagged
  `needs_clinical_review=True`. RULES.md lists every flag.

Conditions use a tiny JSON DSL so the Python engine and the offline JavaScript
engine evaluate byte-identical rule data:

    {"all": [...]} / {"any": [...]} / {"not": {...}}
    {"field": "temp_c", "op": "gte", "value": 38.0}
    ops: gte gt lte lt eq in is_null not_null
"""
from __future__ import annotations

from typing import Dict, List

from .schema import Action, Rule, Source

ENGINE_VERSION = "1.0.0"
RULES_VERSION = "2.0.0"  # 2.0.0: two-action output set (no clearance outcome)

# ---------------------------------------------------------------------------
# Sources. Only sources read and verified while writing this file are listed.
# ---------------------------------------------------------------------------
SOURCES: Dict[str, Source] = {
    "asco_idsa_2018": Source(
        key="asco_idsa_2018",
        citation=(
            "Taplitz RA, Kennedy EB, Bow EJ, et al. Outpatient Management of Fever and "
            "Neutropenia in Adults Treated for Malignancy: ASCO and IDSA Clinical Practice "
            "Guideline Update. J Clin Oncol. 2018;36(14):1443-1453."
        ),
        locator=(
            "'Definitions' (fever = single oral temperature >=38.3 C, or >=38.0 C sustained "
            "over 1 hour); Figure 'Outpatient Management of Fever and Neutropenia', Part I "
            "(triage patients with fever within 6 weeks of chemotherapy, assume bacterial "
            "infection, empirical antibiotics within 1 hour of triage)"
        ),
        year=2018,
        url="https://ascopubs.org/doi/10.1200/JCO.2017.77.6211",
    ),
    "nice_cg151": Source(
        key="nice_cg151",
        citation=(
            "National Institute for Health and Care Excellence. Neutropenic sepsis: prevention "
            "and management in people with cancer. NICE clinical guideline CG151. 2012 "
            "(last reviewed January 2020)."
        ),
        locator="Recommendations - 'Treat suspected neutropenic sepsis as an acute medical emergency and offer antibiotic therapy immediately'",
        year=2012,
        url="https://www.nice.org.uk/guidance/cg151/chapter/Recommendations",
    ),
    "nice_ng253": Source(
        key="nice_ng253",
        citation=(
            "National Institute for Health and Care Excellence. Suspected sepsis in people aged "
            "16 or over: recognition, assessment and early management. NICE guideline NG253. "
            "Published 19 November 2025, last updated 23 September 2026. (Replaces NG51.)"
        ),
        locator=(
            "Section 1.5 'In community and custodial settings', recommendations 1.5.1-1.5.2 and "
            "Table 1 'Criteria for stratification of risk of severe illness or death from sepsis "
            "in people aged 16 or above in a community or custodial setting'"
        ),
        year=2025,
        url="https://www.nice.org.uk/guidance/ng253/chapter/Evaluating-risk",
    ),
    "mascc_isoo_2019": Source(
        key="mascc_isoo_2019",
        citation=(
            "Elad S, Cheng KKF, Lalla RV, et al. MASCC/ISOO clinical practice guidelines for the "
            "management of mucositis secondary to cancer therapy. Cancer. 2020;126(19):4423-4435 "
            "(2019 update)."
        ),
        locator=(
            "Introduction (oral mucositis is associated with pain, difficulty eating and "
            "swallowing, need for enteral or parenteral nutrition, and, in immunosuppressed "
            "patients, bacteraemia); Sections on basic oral care and on analgesia for "
            "oral mucositis"
        ),
        year=2020,
        url="https://pmc.ncbi.nlm.nih.gov/articles/PMC7540329/",
    ),
    "mascc_esmo_2023": Source(
        key="mascc_esmo_2023",
        citation=(
            "Herrstedt J, Lindberg S, Molassiotis A, et al. 2023 MASCC and ESMO guideline update "
            "for the prevention of chemotherapy- and radiotherapy-induced nausea and vomiting. "
            "ESMO Open. 2023;8(6):102195."
        ),
        locator="Guideline update: emetic risk classification, prevention, and management of breakthrough and refractory nausea and vomiting",
        year=2023,
        url="https://www.esmoopen.com/article/S2059-7029(23)01436-9/fulltext",
    ),
    "isth_cit_2023": Source(
        key="isth_cit_2023",
        citation=(
            "Al-Samkari H, Soff GA, et al. Management of chemotherapy-induced thrombocytopenia: "
            "guidance from the ISTH Subcommittee on Hemostasis and Malignancy. J Thromb Haemost. "
            "2023."
        ),
        locator="Recommendations on platelet transfusion for serious bleeding (WHO grade 2 or higher) and on platelet-count assessment in thrombocytopenia",
        year=2023,
        url="https://www.jthjournal.org/article/S1538-7836%2823%2900734-1/fulltext",
    ),
    "aabb_ictmg_2025": Source(
        key="aabb_ictmg_2025",
        citation=(
            "Platelet Transfusion: 2025 AABB and ICTMG International Clinical Practice "
            "Guidelines. JAMA. 2025;334(7):606-617."
        ),
        locator="Recommendations on platelet transfusion in thrombocytopenic adults, including patients with active bleeding",
        year=2025,
        url="https://jamanetwork.com/journals/jama/article-abstract/2834703",
    ),
}

DISCLAIMER_EN = (
    "Nadir is a triage aid built from published guidance. It is not a diagnosis and not a "
    "substitute for a clinician. It never clears anyone: if you are worried, contact your "
    "oncology team or go to the emergency room regardless of what this page says."
)
DISCLAIMER_AR = (
    "نذير أداة مساعدة للفرز مبنية على إرشادات منشورة. وهي ليست تشخيصًا ولا بديلًا عن الطبيب. "
    "ولا تقول أبدًا إنك بخير أو إن الانتظار آمن: إذا كنت قلقًا فتواصل مع فريق الأورام أو اذهب "
    "إلى الطوارئ مهما قال هذا التطبيق."
)

PROTOTYPE_NOTICE_EN = (
    "Hackathon prototype. The rules are simulated from published guidance for a student "
    "competition and have NOT been clinically validated. Do not use this to make a real "
    "medical decision."
)
PROTOTYPE_NOTICE_AR = (
    "نموذج أولي لهاكاثون. القواعد محاكاة من إرشادات منشورة لأغراض مسابقة طلابية ولم تُعتمد "
    "سريريًا. لا تستخدم هذا التطبيق لاتخاذ قرار طبي حقيقي."
)


def _rule(**kwargs) -> Rule:
    return Rule(**kwargs)


RULES: List[Rule] = [
    # ------------------------------------------------------------------
    # EMERGENCY: red flags
    # ------------------------------------------------------------------
    _rule(
        id="N01_FEVER",
        order=10,
        action=Action.ER_NOW,
        title_en="Temperature of 38.0 C or higher",
        title_ar="حرارة 38.0°م أو أعلى",
        rationale_en=(
            "A measured temperature at or above 38.0 C in a patient receiving chemotherapy can "
            "be fever with low neutrophils, which the ASCO/IDSA guideline treats as a possible "
            "bacterial infection needing assessment and antibiotics within 1 hour of triage. "
            "The guideline defines fever as a single oral reading of 38.3 C or more, or 38.0 C "
            "or more sustained over 1 hour. Nadir acts at any single reading of 38.0 C or more "
            "so a fever is not missed while someone waits to confirm it."
        ),
        rationale_ar=(
            "قراءة حرارة 38.0°م أو أعلى عند مريض يتلقى العلاج الكيميائي قد تكون حمى مع نقص "
            "العدلات، وتعتبرها إرشادات ASCO/IDSA عدوى بكتيرية محتملة تحتاج تقييمًا ومضادًا "
            "حيويًا خلال ساعة من الفرز. تُعرِّف الإرشادات الحمى بأنها قراءة فموية واحدة 38.3°م "
            "أو أكثر، أو 38.0°م أو أكثر لمدة ساعة. ويعمل نذير عند أي قراءة واحدة 38.0°م أو "
            "أكثر حتى لا تُفوَّت الحمى أثناء انتظار التأكيد."
        ),
        advice_en=(
            "Go to the emergency room now. Take this printed summary with you. Do not wait to "
            "see if the fever settles, and do not treat it at home."
        ),
        advice_ar=(
            "اذهب إلى الطوارئ الآن. خذ هذه الورقة المطبوعة معك. لا تنتظر لترى إن كانت الحرارة "
            "ستهبط، ولا تعالجها في المنزل."
        ),
        condition={"field": "temp_c", "op": "gte", "value": 38.0},
        source_key="asco_idsa_2018",
        needs_clinical_review=True,
        review_note_en=(
            "The 38.0 C action threshold is deliberately lower than the guideline's single-reading "
            "definition (38.3 C). A clinician should confirm that this margin is the one the "
            "oncology service wants, and whether an unmeasured fever (reported by touch only) "
            "should also trigger this rule."
        ),
        review_note_ar=(
            "حد 38.0°م أقل عمدًا من تعريف الإرشادات للقراءة الواحدة (38.3°م). يحتاج الطبيب إلى "
            "تأكيد أن هذا الهامش هو ما يريده فريق الأورام، وما إذا كانت الحمى غير المقاسة "
            "(المبلَّغ عنها باللمس) يجب أن تُشغّل هذه القاعدة أيضًا."
        ),
    ),
    _rule(
        id="N02_RIGORS",
        order=20,
        action=Action.ER_NOW,
        title_en="Shaking chills (rigors)",
        title_ar="ارتجاف شديد مع قشعريرة",
        rationale_en=(
            "Shaking chills suggest bacteria in the bloodstream. In a patient within 6 weeks of "
            "chemotherapy the ASCO/IDSA guideline says to assume bacterial infection and assess "
            "within the hour, and NICE CG151 says to treat suspected neutropenic sepsis as an "
            "acute medical emergency. This rule fires even when no temperature was measured, "
            "because a rigor is a reason to be seen, not a reason to wait for a thermometer."
        ),
        rationale_ar=(
            "الارتجاف الشديد مع القشعريرة يوحي بوجود بكتيريا في الدم. وبالنسبة لمريض خلال ستة "
            "أسابيع من العلاج الكيميائي، تقول إرشادات ASCO/IDSA افترض عدوى بكتيرية وقيّم خلال "
            "ساعة، وتقول NICE CG151 تعامل مع تعفن الدم بنقص العدلات المشتبه به كحالة طوارئ "
            "طبية حادة. تُشغّل هذه القاعدة حتى لو لم تُقَس الحرارة، لأن الارتجاف سبب للفحص لا "
            "سبب للانتظار."
        ),
        advice_en="Go to the emergency room now. Tell them you had shaking chills after chemotherapy.",
        advice_ar="اذهب إلى الطوارئ الآن. أخبرهم أنك أصبت بارتجاف شديد مع قشعريرة بعد العلاج الكيميائي.",
        condition={"field": "chills", "op": "eq", "value": "rigors"},
        source_key="asco_idsa_2018",
        needs_clinical_review=True,
        review_note_en=(
            "The guidelines describe fever with neutropenia, not rigors on their own. Escalating "
            "isolated rigors to the emergency room is Nadir's safer reading; a clinician should "
            "confirm it or downgrade it."
        ),
        review_note_ar=(
            "تصف الإرشادات الحمى مع نقص العدلات، وليس الارتجاف وحده. تصعيد الارتجاف المنفرد إلى "
            "الطوارئ هو تفسير نذير الأكثر تحفظًا؛ يحتاج الطبيب إلى تأكيده أو تخفيضه."
        ),
    ),
    _rule(
        id="N03_BREATHLESS_AT_REST",
        order=30,
        action=Action.ER_NOW,
        title_en="Breathless while sitting still",
        title_ar="ضيق نفس أثناء الراحة",
        rationale_en=(
            "NICE NG253 lists a raised respiratory rate (25 or more per minute) and a new need "
            "for oxygen to keep saturation above 92% as high-risk criteria for severe illness "
            "from sepsis in the community. Someone who is breathless while sitting still cannot "
            "be assessed at home; this rule treats that report as reaching the high-risk "
            "respiratory criterion."
        ),
        rationale_ar=(
            "تسرد NICE NG253 معدل تنفس مرتفعًا (25 أو أكثر في الدقيقة) والحاجة الجديدة إلى "
            "الأكسجين للحفاظ على تشبع أعلى من 92% كمعايير خطر مرتفع لمرض شديد من تعفن الدم في "
            "المجتمع. من يشعر بضيق نفس وهو جالس لا يمكن تقييمه في المنزل، وتعتبر هذه القاعدة "
            "هذا التبليغ وصولًا إلى معيار الخطر التنفسي المرتفع."
        ),
        advice_en="Go to the emergency room now. Do not wait for the breathlessness to pass.",
        advice_ar="اذهب إلى الطوارئ الآن. لا تنتظر حتى يزول ضيق النفس.",
        condition={"field": "breathing", "op": "eq", "value": "rest"},
        source_key="nice_ng253",
        needs_clinical_review=True,
        review_note_en=(
            "NG253 measures respiratory rate and oxygen need, not the words 'breathless at rest'. "
            "The mapping is Nadir's inference and needs clinical review."
        ),
        review_note_ar=(
            "تقيس NG253 معدل التنفس والحاجة للأكسجين، وليس عبارة 'ضيق نفس أثناء الراحة'. الربط "
            "استنتاج من نذير ويحتاج مراجعة سريرية."
        ),
    ),
    _rule(
        id="N04_MENTAL_CHANGE",
        order=40,
        action=Action.ER_NOW,
        title_en="New confusion or unusual drowsiness",
        title_ar="تشوش جديد أو نعاس غير معتاد",
        rationale_en=(
            "NICE NG253 puts 'objective evidence of new altered mental state' among the high-risk "
            "criteria for severe illness from sepsis in the community, and tells clinicians to "
            "treat changes in mental state as significant. New confusion or difficulty waking "
            "someone who is on chemotherapy needs emergency assessment."
        ),
        rationale_ar=(
            "تضع NICE NG253 'دليلًا موضوعيًا على تغيّر جديد في الحالة الذهنية' بين معايير الخطر "
            "المرتفع للمرض الشديد من تعفن الدم في المجتمع، وتطلب من الأطباء اعتبار تغيّرات "
            "الحالة الذهنية مهمة. التشوش الجديد أو صعوبة إيقاظ مريض يتلقى العلاج الكيميائي "
            "يحتاج تقييمًا في الطوارئ."
        ),
        advice_en=(
            "Go to the emergency room now. Tell them when the confusion started and bring a list "
            "of the current medicines if you have one."
        ),
        advice_ar=(
            "اذهب إلى الطوارئ الآن. أخبرهم متى بدأ التشوش، وخذ قائمة الأدوية الحالية إن كانت معك."
        ),
        condition={"field": "alertness", "op": "in", "value": ["confused", "drowsy"]},
        source_key="nice_ng253",
        needs_clinical_review=True,
        review_note_en=(
            "NG253 separates an objective new altered mental state (high risk) from a reported "
            "change in behaviour (medium risk). Nadir sends both to the emergency room; a "
            "clinician should confirm that 'unusual drowsiness' belongs in that group."
        ),
        review_note_ar=(
            "تفصل NG253 بين تغيّر موضوعي جديد في الحالة الذهنية (خطر مرتفع) وتغيّر مبلَّغ عنه في "
            "السلوك (خطر متوسط). يرسل نذير الحالتين إلى الطوارئ؛ ويحتاج الطبيب إلى تأكيد أن "
            "'النعاس غير المعتاد' يقع في هذه المجموعة."
        ),
    ),
    _rule(
        id="N05_ACTIVE_BLEEDING",
        order=50,
        action=Action.ER_NOW,
        title_en="Bleeding that will not stop, vomiting blood, or black stools",
        title_ar="نزيف لا يتوقف، أو قيء دم، أو براز أسود",
        rationale_en=(
            "Chemotherapy commonly lowers platelets. The ISTH guidance on chemotherapy-induced "
            "thrombocytopenia recommends platelet transfusion for serious bleeding, and the 2025 "
            "AABB/ICTMG platelet guideline covers active bleeding in thrombocytopenic adults. "
            "Bleeding that will not stop, vomiting blood, or black stools needs a platelet count "
            "and a clinician now, not at home."
        ),
        rationale_ar=(
            "العلاج الكيميائي يخفض الصفائح الدموية عادة. توصي إرشادات ISTH للقلة الصفائحية "
            "المستحثة بالعلاج الكيميائي بنقل الصفائح للنزيف الجاد، وتغطي إرشادات AABB/ICTMG "
            "لعام 2025 النزيف النشط عند البالغين المصابين بقلة الصفائح. النزيف الذي لا يتوقف أو "
            "قيء الدم أو البراز الأسود يحتاج تحليل صفائح وطبيبًا الآن، لا في المنزل."
        ),
        advice_en=(
            "Go to the emergency room now. Press firmly on any bleeding point on the way and tell "
            "them you are having chemotherapy."
        ),
        advice_ar=(
            "اذهب إلى الطوارئ الآن. اضغط بقوة على مكان النزيف في الطريق وأخبرهم أنك تتلقى علاجًا "
            "كيميائيًا."
        ),
        condition={"field": "bleeding", "op": "in", "value": ["active", "gi"]},
        source_key="isth_cit_2023",
        needs_clinical_review=True,
        review_note_en=(
            "The cited guidance is about transfusion thresholds and platelet support; it does not "
            "state an emergency-room rule. The escalation itself is Nadir's reading and needs "
            "clinical review."
        ),
        review_note_ar=(
            "الإرشادات المذكورة تتعلق بحدود نقل الدم ودعم الصفائح، ولا تنص على قاعدة للطوارئ. "
            "التصعيد نفسه تفسير من نذير ويحتاج مراجعة سريرية."
        ),
    ),
    _rule(
        id="N06_CANNOT_KEEP_FLUIDS",
        order=60,
        action=Action.ER_NOW,
        title_en="Cannot keep fluids down",
        title_ar="لا يستطيع إبقاء السوائل",
        rationale_en=(
            "NICE NG253 counts not passing urine for 12 to 18 hours as a medium-risk and 18 hours "
            "or more as a high-risk hydration criterion for severe illness from sepsis. Vomiting "
            "that stops someone keeping fluids down leads there quickly, and the MASCC/ESMO 2023 "
            "antiemetic update covers nausea and vomiting that is not controlled by the current "
            "treatment. This needs intravenous fluids and antiemetics that cannot be given at home."
        ),
        rationale_ar=(
            "تعتبر NICE NG253 عدم التبول من 12 إلى 18 ساعة معيار خطر متوسط، و18 ساعة أو أكثر "
            "معيار خطر مرتفع للجفاف في المرض الشديد من تعفن الدم. والقيء الذي يمنع إبقاء السوائل "
            "يؤدي إلى ذلك بسرعة، ويغطي تحديث MASCC/ESMO لعام 2023 الغثيان والقيء غير المسيطر "
            "عليهما بالعلاج الحالي. هذا يحتاج سوائل وريدية ومضادات قيء لا يمكن إعطاؤها في المنزل."
        ),
        advice_en=(
            "Go to the emergency room now. Take small sips if you can, and tell them how long you "
            "have been unable to keep fluids down."
        ),
        advice_ar=(
            "اذهب إلى الطوارئ الآن. اشرب رشفات صغيرة إن استطعت، وأخبرهم منذ متى لم تستطع إبقاء "
            "السوائل."
        ),
        condition={"field": "intake", "op": "eq", "value": "unable"},
        source_key="nice_ng253",
        needs_clinical_review=True,
        review_note_en=(
            "The guideline criterion is time without urine, not vomiting per se. A clinician "
            "should confirm the escalation and whether a duration question (for example 'more "
            "than 8 hours') should be added to the questionnaire."
        ),
        review_note_ar=(
            "معيار الإرشادات هو مدة انقطاع البول وليس القيء نفسه. يحتاج الطبيب إلى تأكيد التصعيد "
            "وما إذا كان يجب إضافة سؤال عن المدة (مثل 'أكثر من 8 ساعات') إلى الاستبيان."
        ),
    ),
    _rule(
        id="N07_BLOODY_STOOL",
        order=70,
        action=Action.ER_NOW,
        title_en="Blood in the stool",
        title_ar="دم في البراز",
        rationale_en=(
            "Blood in the stool is active gastrointestinal bleeding. The ISTH guidance on "
            "chemotherapy-induced thrombocytopenia recommends platelet support for serious "
            "bleeding, and the MASCC/ISOO mucositis guideline describes gastrointestinal "
            "mucositis with diarrhoea and anal pain in patients on chemotherapy. This needs a "
            "platelet count and an examination now."
        ),
        rationale_ar=(
            "الدم في البراز نزيف نشط في الجهاز الهضمي. توصي إرشادات ISTH للقلة الصفائحية "
            "المستحثة بالعلاج الكيميائي بدعم الصفائح للنزيف الجاد، ويصف دليل MASCC/ISOO "
            "للالتهاب المخاطي التهاب المخاطية الهضمي مع الإسهال وألم الشرج عند مرضى العلاج "
            "الكيميائي. هذا يحتاج تحليل صفائح وفحصًا الآن."
        ),
        advice_en="Go to the emergency room now. Tell them you are having chemotherapy and have blood in your stool.",
        advice_ar="اذهب إلى الطوارئ الآن. أخبرهم أنك تتلقى علاجًا كيميائيًا وأن هناك دمًا في البراز.",
        condition={"field": "bowel", "op": "eq", "value": "bloody"},
        source_key="isth_cit_2023",
        needs_clinical_review=True,
        review_note_en="Escalation of bloody stool to the emergency room is Nadir's reading of the bleeding guidance and needs clinical review.",
        review_note_ar="تصعيد الدم في البراز إلى الطوارئ تفسير من نذير لإرشادات النزيف ويحتاج مراجعة سريرية.",
    ),

    # ------------------------------------------------------------------
    # CONTACT TODAY: no red flag, but never a clearance
    # ------------------------------------------------------------------
    _rule(
        id="N10_CHILLS",
        order=100,
        action=Action.CONTACT_TODAY,
        title_en="Chills without shaking",
        title_ar="قشعريرة بدون ارتجاف",
        rationale_en=(
            "Chills are how fever often starts, and the ASCO/IDSA guideline says to assume "
            "bacterial infection in a patient with fever within 6 weeks of chemotherapy. Chills "
            "without a measured fever still need to be reported today, with a temperature "
            "reading if one can be taken."
        ),
        rationale_ar=(
            "القشعريرة غالبًا ما تكون بداية الحمى، وتقول إرشادات ASCO/IDSA افترض عدوى بكتيرية "
            "عند مريض لديه حمى خلال ستة أسابيع من العلاج الكيميائي. القشعريرة بدون حرارة "
            "مقاسة يجب تبليغها اليوم، مع قراءة حرارة إن أمكن."
        ),
        advice_en=(
            "Contact your oncology team today and report: chills started when, whether a "
            "temperature was measured, and any other symptom on this list."
        ),
        advice_ar=(
            "تواصل مع فريق الأورام اليوم وأبلغهم: متى بدأت القشعريرة، وهل قيست الحرارة، وأي عرض "
            "آخر من هذه القائمة."
        ),
        condition={"field": "chills", "op": "eq", "value": "chills"},
        source_key="asco_idsa_2018",
    ),
    _rule(
        id="N11_BREATHLESS_ON_EFFORT",
        order=110,
        action=Action.CONTACT_TODAY,
        title_en="Breathless on light effort",
        title_ar="ضيق نفس عند المجهود الخفيف",
        rationale_en=(
            "NICE NG253 treats a raised respiratory rate of 21 to 24 per minute as medium risk "
            "and 25 or more as high risk. Breathlessness on light effort is not breathlessness "
            "at rest, so it is reported today rather than sent straight to the emergency room, "
            "and it gets worse if it becomes breathlessness at rest."
        ),
        rationale_ar=(
            "تعتبر NICE NG253 معدل التنفس 21 إلى 24 في الدقيقة خطرًا متوسطًا، و25 أو أكثر خطرًا "
            "مرتفعًا. ضيق النفس عند المجهود الخفيف ليس ضيق نفس أثناء الراحة، لذا يُبلَّغ عنه "
            "اليوم بدل الإرسال المباشر إلى الطوارئ، ويتحول إلى حالة أخطر إذا صار ضيق نفس أثناء "
            "الراحة."
        ),
        advice_en="Contact your oncology team today and report how much effort now makes you breathless.",
        advice_ar="تواصل مع فريق الأورام اليوم وأبلغهم مقدار المجهود الذي يسبب لك ضيق النفس الآن.",
        condition={"field": "breathing", "op": "eq", "value": "exertion"},
        source_key="nice_ng253",
    ),
    _rule(
        id="N12_MINOR_BLEEDING",
        order=120,
        action=Action.CONTACT_TODAY,
        title_en="Bruising or bleeding that stopped",
        title_ar="كدمات أو نزيف توقف",
        rationale_en=(
            "New bruising or a nosebleed that stopped can be the first sign that platelets are "
            "low after chemotherapy. The ISTH guidance on chemotherapy-induced thrombocytopenia "
            "bases decisions on a platelet count, so the count needs checking today."
        ),
        rationale_ar=(
            "الكدمات الجديدة أو نزيف الأنف الذي توقف قد يكون أول علامة على انخفاض الصفائح بعد "
            "العلاج الكيميائي. تعتمد إرشادات ISTH للقلة الصفائحية المستحثة بالعلاج الكيميائي "
            "على تحليل الصفائح، لذا يجب فحص الصفائح اليوم."
        ),
        advice_en="Contact your oncology team today and ask for a platelet count to be arranged.",
        advice_ar="تواصل مع فريق الأورام اليوم واطلب ترتيب تحليل صفائح.",
        condition={"field": "bleeding", "op": "eq", "value": "minor"},
        source_key="isth_cit_2023",
    ),
    _rule(
        id="N13_REDUCED_INTAKE",
        order=130,
        action=Action.CONTACT_TODAY,
        title_en="Eating or drinking less, but keeping fluids down",
        title_ar="يأكل أو يشرب أقل، لكنه يبقي السوائل",
        rationale_en=(
            "The MASCC/ESMO 2023 update covers nausea and vomiting that the current antiemetic "
            "is not controlling. Reduced intake with fluids still going down is not an emergency "
            "yet, but the antiemetic plan usually needs changing and dehydration is the risk to "
            "watch."
        ),
        rationale_ar=(
            "يغطي تحديث MASCC/ESMO لعام 2023 الغثيان والقيء غير المسيطر عليهما بمضاد القيء "
            "الحالي. تقليل الأكل والشرب مع بقاء السوائل ليس طارئًا بعد، لكن خطة مضاد القيء "
            "تحتاج تغييرًا عادة، والجفاف هو الخطر الذي يجب مراقبته."
        ),
        advice_en=(
            "Contact your oncology team today and report how much you have eaten and drunk in the "
            "last 24 hours, and whether you are vomiting."
        ),
        advice_ar=(
            "تواصل مع فريق الأورام اليوم وأبلغهم كم أكلت وشربت في آخر 24 ساعة، وهل تتقيأ."
        ),
        condition={"field": "intake", "op": "eq", "value": "reduced"},
        source_key="mascc_esmo_2023",
    ),
    _rule(
        id="N14_MOUTH_SORES_NOT_EATING",
        order=140,
        action=Action.CONTACT_TODAY,
        title_en="Mouth sores that stop you eating or drinking",
        title_ar="تقرحات في الفم تمنعك من الأكل أو الشرب",
        rationale_en=(
            "The MASCC/ISOO mucositis guideline describes oral mucositis as painful, causing "
            "difficulty eating and swallowing and sometimes needing nutrition support, and notes "
            "that in immunosuppressed patients it is linked to bacteraemia. Sores that stop "
            "eating or drinking need a same-day plan for pain and fluids."
        ),
        rationale_ar=(
            "يصف دليل MASCC/ISOO للالتهاب المخاطي تقرحات الفم بأنها مؤلمة وتسبب صعوبة في الأكل "
            "والبلع وقد تحتاج دعمًا غذائيًا، ويشير إلى أنها مرتبطة بتجرثم الدم عند المرضى "
            "المثبطين مناعيًا. التقرحات التي تمنع الأكل أو الشرب تحتاج خطة في نفس اليوم للألم "
            "والسوائل."
        ),
        advice_en=(
            "Contact your oncology team today. Report how long the sores have been there, what "
            "you can still swallow, and whether you can drink water."
        ),
        advice_ar=(
            "تواصل مع فريق الأورام اليوم. أبلغهم منذ متى التقرحات موجودة، وما يمكنك بلعه، وهل "
            "تستطيع شرب الماء."
        ),
        condition={"field": "mouth", "op": "eq", "value": "sores_not_eating"},
        source_key="mascc_isoo_2019",
        needs_clinical_review=True,
        review_note_en=(
            "MASCC/ISOO describes mucositis and its consequences but does not define an action "
            "threshold for 'cannot eat'. The mapping to a same-day call is Nadir's and needs "
            "clinical review."
        ),
        review_note_ar=(
            "يصف MASCC/ISOO الالتهاب المخاطي ونتائجه لكنه لا يحدد عتبة عمل لعبارة 'لا يستطيع "
            "الأكل'. الربط بمكالمة في نفس اليوم من نذير ويحتاج مراجعة سريرية."
        ),
    ),
    _rule(
        id="N15_MOUTH_SORES_EATING",
        order=150,
        action=Action.CONTACT_TODAY,
        title_en="Mouth sores, still able to eat and drink",
        title_ar="تقرحات في الفم، وما زال قادرًا على الأكل والشرب",
        rationale_en=(
            "The MASCC/ISOO mucositis guideline recommends basic oral care and pain control for "
            "oral mucositis during cancer therapy. Sores that have appeared during treatment "
            "should be reported so oral care and analgesia can be started before eating becomes "
            "difficult."
        ),
        rationale_ar=(
            "يوصي دليل MASCC/ISOO للالتهاب المخاطي بالعناية الأساسية بالفم وضبط الألم لالتهاب "
            "الفم أثناء علاج السرطان. التقرحات التي ظهرت أثناء العلاج يجب تبليغها لبدء العناية "
            "بالفم والتسكين قبل أن يصبح الأكل صعبًا."
        ),
        advice_en="Contact your oncology team today and ask what oral care and pain relief they want you to use.",
        advice_ar="تواصل مع فريق الأورام اليوم واسألهم عن العناية بالفم ومسكن الألم المناسبين.",
        condition={"field": "mouth", "op": "eq", "value": "sores_eating"},
        source_key="mascc_isoo_2019",
    ),
    _rule(
        id="N16_DIARRHOEA",
        order=160,
        action=Action.CONTACT_TODAY,
        title_en="New diarrhoea",
        title_ar="إسهال جديد",
        rationale_en=(
            "The MASCC/ISOO mucositis guideline describes gastrointestinal mucositis with "
            "diarrhoea, cramping and anal pain during cancer therapy, and the main risk is "
            "dehydration. New diarrhoea needs a same-day plan for fluids and for checking "
            "whether treatment needs adjusting."
        ),
        rationale_ar=(
            "يصف دليل MASCC/ISOO للالتهاب المخاطي التهاب المخاطية الهضمي مع الإسهال والتقلصات "
            "وألم الشرج أثناء علاج السرطان، والخطر الأساسي هو الجفاف. الإسهال الجديد يحتاج خطة "
            "في نفس اليوم للسوائل وللتحقق مما إذا كان العلاج يحتاج تعديلًا."
        ),
        advice_en=(
            "Contact your oncology team today and report how many loose stools in the last 24 "
            "hours and whether you can keep fluids down."
        ),
        advice_ar=(
            "تواصل مع فريق الأورام اليوم وأبلغهم عدد مرات الإسهال في آخر 24 ساعة، وهل تستطيع "
            "إبقاء السوائل."
        ),
        condition={"field": "bowel", "op": "eq", "value": "diarrhea"},
        source_key="mascc_isoo_2019",
        needs_clinical_review=True,
        review_note_en=(
            "No frequency or duration threshold is stated in the cited guideline, so Nadir does "
            "not invent one: any new diarrhoea is reported. A clinician should decide whether a "
            "stool-count threshold is needed."
        ),
        review_note_ar=(
            "لا تحدد الإرشادات المذكورة عتبة تكرار أو مدة، لذلك لا يخترع نذير عتبة: أي إسهال "
            "جديد يُبلَّغ عنه. ويحتاج الطبيب إلى تحديد ما إذا كانت هناك حاجة لعتبة عدد مرات."
        ),
    ),
    _rule(
        id="N17_LOW_TEMPERATURE",
        order=170,
        action=Action.CONTACT_TODAY,
        title_en="Temperature below 36.0 C",
        title_ar="حرارة أقل من 36.0°م",
        rationale_en=(
            "NICE NG253 lists a temperature below 36 C as a medium-risk criterion for severe "
            "illness from sepsis in the community, and notes that a low temperature can be a sign "
            "of infection in people with a weakened immune system. A low reading with any other "
            "symptom needs to be reported today."
        ),
        rationale_ar=(
            "تسرد NICE NG253 حرارة أقل من 36°م كمعيار خطر متوسط للمرض الشديد من تعفن الدم في "
            "المجتمع، وتشير إلى أن انخفاض الحرارة قد يكون علامة عدوى عند من لديهم ضعف في جهاز "
            "المناعة. القراءة المنخفضة مع أي عرض آخر يجب تبليغها اليوم."
        ),
        advice_en="Contact your oncology team today and report the reading and how you feel.",
        advice_ar="تواصل مع فريق الأورام اليوم وأبلغهم بالقراءة وبكيف تشعر.",
        condition={"field": "temp_c", "op": "lt", "value": 36.0},
        source_key="nice_ng253",
    ),
    _rule(
        id="N18_NO_TEMPERATURE",
        order=180,
        action=Action.CONTACT_TODAY,
        title_en="No temperature measured",
        title_ar="لم تُقَس الحرارة",
        rationale_en=(
            "Fever is the finding the ASCO/IDSA guideline builds its assessment around, so it "
            "cannot be assumed absent when nobody has measured it. Nadir asks for a reading "
            "today rather than treating an unmeasured temperature as normal."
        ),
        rationale_ar=(
            "الحمى هي العلامة التي تبني عليها إرشادات ASCO/IDSA تقييمها، لذا لا يمكن افتراض "
            "غيابها دون قياس. يطلب نذير قراءة اليوم بدلًا من اعتبار الحرارة غير المقاسة طبيعية."
        ),
        advice_en="Contact your oncology team today, and measure your temperature before you do.",
        advice_ar="تواصل مع فريق الأورام اليوم، وقس حرارتك قبل ذلك.",
        condition={"field": "temp_c", "op": "is_null"},
        source_key="asco_idsa_2018",
        needs_clinical_review=True,
        review_note_en=(
            "This rule is a safety default, not a guideline statement: it exists so that a "
            "missing measurement never reads as a normal one. A clinician should confirm it does "
            "not make the tool noisy for people without a thermometer."
        ),
        review_note_ar=(
            "هذه القاعدة افتراض أمان وليست نصًا في الإرشادات: وُضعت حتى لا تُقرأ قراءة غائبة "
            "كقراءة طبيعية. ويحتاج الطبيب إلى تأكيد أنها لا تجعل الأداة مزعجة لمن لا يملك "
            "ميزان حرارة."
        ),
    ),
    _rule(
        id="N19_DEFAULT_CONTACT_TODAY",
        order=999,
        action=Action.CONTACT_TODAY,
        title_en="No red flag reported",
        title_ar="لم يُبلَّغ عن أي علامة خطر",
        rationale_en=(
            "None of the red-flag features from the ASCO/IDSA fever-and-neutropenia guideline or "
            "the NICE NG253 risk criteria was reported. That is not clearance: Nadir has no rule "
            "that says waiting is safe, so the action is to contact the oncology team today and "
            "report these answers."
        ),
        rationale_ar=(
            "لم يُبلَّغ عن أي من علامات الخطر في إرشادات ASCO/IDSA للحمى ونقص العدلات أو معايير "
            "الخطر في NICE NG253. وهذا ليس تصريحًا بالسلامة: لا توجد في نذير قاعدة تقول إن "
            "الانتظار آمن، لذلك فإن الإجراء هو التواصل مع فريق الأورام اليوم وتبليغ هذه "
            "الإجابات."
        ),
        advice_en=(
            "Contact your oncology team today. Report these answers. If anything gets worse before "
            "you reach them, go to the emergency room."
        ),
        advice_ar=(
            "تواصل مع فريق الأورام اليوم. أبلغهم بهذه الإجابات. وإذا ساء أي شيء قبل أن تصل "
            "إليهم، فاذهب إلى الطوارئ."
        ),
        condition={"all": []},  # empty conjunction: always true
        source_key="asco_idsa_2018",
        needs_clinical_review=False,
        fallback=True,
    ),
]

RULES_BY_ID = {r.id: r for r in RULES}
