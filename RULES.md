# Nadir rules

**Rule set version:** 2.0.0
**Engine version:** 1.0.0
**Written:** 22 December 2026
**Status:** hackathon prototype. Every rule here is a transcription of published guidance, and every mapping Nadir had to make itself is flagged below. Nothing in this file has been reviewed by a clinician yet.

This document is the human-readable mirror of `engine/rules.py`. The code is the source of truth for the conditions; this file is the source of truth for the reasoning, and the two are checked against each other by `tests/test_rules_integrity.py`.

---

## 1. What Nadir is allowed to say

Nadir returns exactly two actions:

| Action | Meaning | What the app tells the person |
| --- | --- | --- |
| `ER_NOW` | A red flag is present. | Go to the emergency room now, with the reason. |
| `CONTACT_TODAY` | No red flag was reported. | Contact your oncology team today, with the specific thing to report. |

There is **no** "stay home", "wait and see", "you are fine" or "call tomorrow" outcome. Version 1 of this rule set had a three-action design with a home-care outcome; it was removed before release because a triage app that clears a chemotherapy patient is making a clinical judgement it cannot support. A disclaimer does not fix that. The mildest thing Nadir can say is "contact your team today".

Two consequences that shape the whole file:

1. **Fever always wins.** If any emergency rule fires, the action is `ER_NOW` regardless of what else is reported.
2. **Silence is not reassurance.** When nothing fires, a fallback rule (`N19`) still returns `CONTACT_TODAY`. An unanswered question is never read as a normal finding.

## 2. How a decision is made

1. Every rule's condition is evaluated against the answers. Conditions are data (a small JSON expression tree), not code, so the Python engine and the offline JavaScript engine evaluate the same rule table.
2. All rules that fire are kept, sorted by severity (`ER_NOW` before `CONTACT_TODAY`) and then by rule order.
3. The first rule after sorting is the **primary** rule: it sets the action and supplies the reason shown to the patient.
4. The remaining fired rules are listed as "also recorded" so the patient can read them to their team.
5. The decision is a pure function of the answers. No clock, no randomness, no model call, no network. The same answers produce the same rule ids forever for a given rule-set version.

## 3. The rules

### 3.1 Emergency rules

| ID | Plain language | Condition | Citation | Review flag |
| --- | --- | --- | --- | --- |
| `N01_FEVER` | A measured temperature of 38.0 °C or higher after chemotherapy. | `temp_c >= 38.0` | ASCO/IDSA 2018, *Outpatient Management of Fever and Neutropenia in Adults Treated for Malignancy* (Taplitz et al., J Clin Oncol 36(14):1443-1453), Definitions and Figure Part I; NICE CG151 (2012, reviewed 2020), Recommendations | **Yes** - threshold is deliberately below the guideline's single-reading definition |
| `N02_RIGORS` | Shaking chills that could not be stopped, even with no temperature measured. | `chills == rigors` | ASCO/IDSA 2018, Figure Part I ("assume bacterial infection", antibiotics within 1 hour of triage); NICE CG151, Recommendations | **Yes** - guidelines describe fever, not isolated rigors |
| `N03_BREATHLESS_AT_REST` | Short of breath while sitting still. | `breathing == rest` | NICE NG253 (2025, updated 2026), section 1.5 and Table 1: respiratory rate 25/min or more, or new need for oxygen, is a high-risk criterion | **Yes** - mapping from self-reported breathlessness to the oxygen criterion is Nadir's |
| `N04_MENTAL_CHANGE` | New confusion, or unusual drowsiness or difficulty waking. | `alertness in {confused, drowsy}` | NICE NG253, Table 1: "objective evidence of new altered mental state" is a high-risk criterion | **Yes** - NG253 separates objective change (high risk) from reported change (medium risk) |
| `N05_ACTIVE_BLEEDING` | Bleeding that will not stop, vomiting blood, or black stools. | `bleeding in {active, gi}` | ISTH 2023 guidance on chemotherapy-induced thrombocytopenia (serious bleeding, WHO grade 2 or higher); 2025 AABB/ICTMG platelet transfusion guideline (JAMA 334(7):606-617) | **Yes** - cited guidance covers transfusion thresholds, not an ER rule |
| `N06_CANNOT_KEEP_FLUIDS` | Vomiting, unable to keep fluids down. | `intake == unable` | NICE NG253, Table 1: not passing urine for 12-18 hours (medium risk) or 18 hours or more (high risk); MASCC/ESMO 2023 antiemetic update (Herrstedt et al., ESMO Open 8(6):102195) | **Yes** - guideline criterion is time without urine, not vomiting itself |
| `N07_BLOODY_STOOL` | Blood in the stool. | `bowel == bloody` | ISTH 2023 chemotherapy-induced thrombocytopenia guidance; MASCC/ISOO 2019 mucositis update (Elad et al., Cancer 2020;126:4423-4435), gastrointestinal mucositis | **Yes** - escalation is Nadir's reading of the bleeding guidance |

### 3.2 Contact-today rules

| ID | Plain language | Condition | Citation | Review flag |
| --- | --- | --- | --- | --- |
| `N10_CHILLS` | Chills, but not shaking chills. | `chills == chills` | ASCO/IDSA 2018, Figure Part I | No |
| `N11_BREATHLESS_ON_EFFORT` | Short of breath on light effort, not at rest. | `breathing == exertion` | NICE NG253, Table 1 (respiratory rate 21-24/min is medium risk) | No |
| `N12_MINOR_BLEEDING` | New bruises, or a bleed that stopped. | `bleeding == minor` | ISTH 2023 chemotherapy-induced thrombocytopenia guidance (decisions are based on a platelet count) | No |
| `N13_REDUCED_INTAKE` | Eating and drinking less than usual, but fluids stay down. | `intake == reduced` | MASCC/ESMO 2023 antiemetic update | No |
| `N14_MOUTH_SORES_NOT_EATING` | Mouth sores that stop eating or drinking. | `mouth == sores_not_eating` | MASCC/ISOO 2019 mucositis update (pain, difficulty eating and swallowing, nutrition support, bacteraemia link in immunosuppressed patients) | **Yes** - the guideline describes mucositis but sets no "cannot eat" action threshold |
| `N15_MOUTH_SORES_EATING` | Mouth sores, but still able to eat and drink. | `mouth == sores_eating` | MASCC/ISOO 2019 mucositis update (basic oral care, analgesia) | No |
| `N16_DIARRHOEA` | New diarrhoea. | `bowel == diarrhea` | MASCC/ISOO 2019 mucositis update (gastrointestinal mucositis: diarrhoea, cramping, dehydration risk) | **Yes** - no frequency threshold is given in the cited guidance, so none was invented |
| `N17_LOW_TEMPERATURE` | Temperature below 36.0 °C. | `temp_c < 36.0` | NICE NG253, Table 1: tympanic temperature below 36 °C is a medium-risk criterion | No |
| `N18_NO_TEMPERATURE` | No temperature measured, so fever cannot be excluded. | `temp_c is null` | ASCO/IDSA 2018, Definitions (fever is the finding the assessment is built on) | **Yes** - a safety default, not a guideline statement |
| `N19_DEFAULT_CONTACT_TODAY` | Nothing red was reported. Contact the team today anyway. | always true (fallback) | ASCO/IDSA 2018 Figure Part I and NICE NG253 Table 1, as the lists of what was checked | No |

## 4. Open questions for a clinician

These are the specific things a reviewer should settle. Each one is also carried in the code as `needs_clinical_review` plus a note, and shown to the user on the result screen when the rule fires.

1. **`N01_FEVER` threshold.** ASCO/IDSA defines fever in neutropenia as a single oral reading of 38.3 °C, or 38.0 °C sustained over one hour. Nadir acts on any single reading of 38.0 °C or more. Is that margin what an oncology service wants, or should the app ask whether a reading was repeated?
2. **`N02_RIGORS` without fever.** Is a rigor alone, with no measured temperature, an emergency-room presentation, or a same-day call?
3. **`N03_BREATHLESS_AT_REST` mapping.** NG253 counts respiratory rate and oxygen requirement. Is "short of breath while sitting still" a fair patient-facing proxy for that high-risk criterion?
4. **`N04_MENTAL_CHANGE` and drowsiness.** NG253 treats objective new altered mental state as high risk and a reported change in behaviour as medium risk. Should "unusual drowsiness" sit with confusion in the emergency group?
5. **`N05`/`N07` bleeding escalation.** The cited guidance is about platelet transfusion. Is "bleeding that will not stop" an automatic emergency-room presentation in your service, or a same-day assessment?
6. **`N06_CANNOT_KEEP_FLUIDS` duration.** The guideline criterion is hours without urine. Should the questionnaire ask a duration (for example "more than 8 hours") rather than "cannot keep fluids down"?
7. **`N14_MOUTH_SORES_NOT_EATING`.** Is "sores that stop me eating or drinking" a same-day call, or should it be an emergency once the person cannot swallow fluids at all?
8. **`N16_DIARRHOEA` frequency.** Is any new diarrhoea worth a call, or should the app count stools (and if so, what number)?
9. **`N18_NO_TEMPERATURE`.** Does sending every unmeasured temperature to "contact today" make the tool noisy for people who do not own a thermometer?
10. **Missing red flags.** What does this questionnaire not ask that your service would want asked: central-line redness, new back pain, swollen leg, weight gain, rash, port-site pain, steroid use, recent hospital admission?

## 5. What was deliberately left out

Left out because it could not be cited precisely enough, or because it needs data the app does not have:

- **Absolute neutrophil count and any "neutropenic" cut-off.** The app never claims to know whether the person is neutropenic. Guidance thresholds (ANC below 0.5 × 10⁹/L and so on) are clinician-and-lab facts, not patient-reported ones.
- **Platelet count thresholds** for transfusion. Nadir asks for a platelet count to be checked; it does not tell anyone a number to transfuse at.
- **Any drug name, dose or antibiotic regimen.** The app gives no treatment advice at all.
- **Any numeric duration or frequency threshold** that the cited guidance does not state: hours of vomiting, number of stools, days of fever.
- **Age-based and comorbidity-based risk scores** (MASCC, CISNE, Talcott). These need clinical variables the questionnaire does not collect, and using them to *downgrade* care would conflict with the no-clearance rule.
- **Temperature measured by touch.** Only a measured reading is accepted; "feels hot" is not treated as a number, and an unmeasured temperature still routes to contact-today.

## 6. Changing a rule

1. Change `engine/rules.py` (condition, action, text or citation).
2. Bump `RULES_VERSION`.
3. Add or update a case in `tests/cases.py`.
4. Update this file, including the review flag and the open question if the change adds one.
5. Run `python3 -m pytest -q` and `node tools/parity.mjs`. Both must be clean before a build ships.

Every stored decision records the rule-set version that produced it, so a change here never rewrites the history of an earlier decision.

## 7. Sources

1. Taplitz RA, Kennedy EB, Bow EJ, et al. Outpatient Management of Fever and Neutropenia in Adults Treated for Malignancy: ASCO and IDSA Clinical Practice Guideline Update. *J Clin Oncol.* 2018;36(14):1443-1453. https://ascopubs.org/doi/10.1200/JCO.2017.77.6211
2. National Institute for Health and Care Excellence. Neutropenic sepsis: prevention and management in people with cancer. NICE guideline CG151. 2012, last reviewed January 2020. https://www.nice.org.uk/guidance/cg151/chapter/Recommendations
3. National Institute for Health and Care Excellence. Suspected sepsis in people aged 16 or over: recognition, assessment and early management. NICE guideline NG253. Published 19 November 2025, last updated 23 September 2026. https://www.nice.org.uk/guidance/ng253/chapter/Evaluating-risk
4. Elad S, Cheng KKF, Lalla RV, et al. MASCC/ISOO clinical practice guidelines for the management of mucositis secondary to cancer therapy. *Cancer.* 2020;126(19):4423-4435. https://pmc.ncbi.nlm.nih.gov/articles/PMC7540329/
5. Herrstedt J, Lindberg S, Molassiotis A, et al. 2023 MASCC and ESMO guideline update for the prevention of chemotherapy- and radiotherapy-induced nausea and vomiting. *ESMO Open.* 2023;8(6):102195. https://www.esmoopen.com/article/S2059-7029(23)01436-9/fulltext
6. Management of chemotherapy-induced thrombocytopenia: guidance from the ISTH Subcommittee on Hemostasis and Malignancy. *J Thromb Haemost.* 2023. https://www.jthjournal.org/article/S1538-7836%2823%2900734-1/fulltext
7. Platelet Transfusion: 2025 AABB and ICTMG International Clinical Practice Guidelines. *JAMA.* 2025;334(7):606-617. https://jamanetwork.com/journals/jama/article-abstract/2834703
