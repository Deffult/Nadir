# Nadir

Nadir is a two-action symptom check for people having chemotherapy, and a plain-language explainer for their lab reports, in Arabic and English. It is built for a computer first, with a phone mode for the same app, and it follows the light or dark setting of the machine it runs on. It never diagnoses anything: it flags a red flag and routes the person to the emergency room, or it tells them to contact their oncology team today, and it always shows the published rule and the citation behind that answer.

![Emergency result on a desktop](docs/shots/03-result-er-en-light.png)
![The same screen in dark mode](docs/shots/03-result-er-en-dark.png)

**Hackathon prototype.** The rules are simulated from published oncology guidance for a student competition and have not been clinically validated. Do not use this to make a real medical decision.

## The safety model

Three decisions shape everything else.

**It never clears anyone.** There is no "stay home" outcome. An earlier draft had three actions including "continue at home"; it was removed because an app that clears a chemotherapy patient is making a clinical judgement it cannot support, and a disclaimer does not fix that. The mildest thing Nadir can say is "contact your oncology team today".

**A missing answer is not a normal answer.** If the temperature was not measured, that is its own rule, not a blank. If nothing at all fires, a fallback rule still returns contact-today. On the lab side, a row Nadir could not read confidently is shown as unread, never as a guessed number, and a value whose two OCR readings disagree is refused.

**Every rule cites a published source.** Guideline, section or table, and year. Where a guideline does not speak in patient-facing words, the mapping is Nadir's own inference and the rule is flagged for clinical review in [RULES.md](RULES.md) and on screen. Seventeen rules, ten flagged, each with the specific question a clinician needs to settle.

## The two halves

**Symptom check.** Eight questions, two actions, the reason and citation behind the action that fired, an Arabic voice option with a mandatory confirmation step, a local decision log, and a one-page printable summary to hand to the emergency department.

**Lab report explainer.** A photo or PDF of a blood test goes through OCR and a deterministic parser. For each value Nadir shows the number, the unit, the range printed on the patient's own report, and whether the value sits inside or outside that range, plus three to five questions to ask the team. It never says what a value means clinically.

Both halves are bilingual with real right-to-left layout, work offline, and are backed by a **clinician review screen** that records accept, edit or reject per rule into `data/review.json`.

## Two layouts, one app

The desktop layout is the default, because the people who use this most are sitting at a laptop: a clinician showing a patient, or a family member reading a report at the kitchen table. Above 1000 px the app uses the width it has. The start screen puts the two halves side by side, the symptom check runs the questions in a main column with a rail that counts the answers as they are given, the result puts the reasoning beside its citation, the lab values sit in a two-column grid, and the review screen is a rule list next to the selected rule's detail.

The **Phone** button in the header wraps the app in a 390 by 844 frame so the phone experience can be demonstrated without a phone. The choice is remembered across screens and reloads and is off by default. Nothing else changes inside the frame: same code, same Arabic layout, same tests.

The palette follows the operating system through `prefers-color-scheme`, light or dark, and updates live if the system changes while the app is open. There is no theme switch. The dark palette is its own set of colours rather than an inversion, and the contrast of every text-on-surface pair is computed in the test suite: body text on the page measures 16.1:1 in light and 16.0:1 in dark, the teal header 12.3 and 10.6, the red result card 6.8 and 7.6, the amber card 6.3 and 9.4. The print sheet stays a white sheet in both themes.

## Run it

```bash
./run.sh
```

Installs dependencies if needed, compiles the rule table the browser uses offline, and serves on <http://127.0.0.1:8000>. Python 3.10+. Nothing else is required: no database, no accounts, no API keys.

Reading a report photo needs the `tesseract` binary on `PATH` (the Arabic and English language data ship in `vendor/tessdata`), and reading a PDF needs `poppler` for `pdftotext` and `pdftoppm`. Without them everything else still runs and the lab half says so instead of guessing: `/api/labs/status` reports `ocr_available: false`. The symptom check, the rules, the review screen and the tests do not need either.

## Test it

```bash
python3 -m pytest -q        # 113 tests
node tools/parity.mjs       # offline engine vs Python: 38 cases, 0 disagreements
node tools/voice_test.mjs   # Arabic voice matcher: 29 transcripts, 0 mismatches
python3 tools/evaluate.py   # rewrites EVALUATION.md from measurements
```

The 113 tests cover 38 clinical cases, five report layouts plus seven synthetic report files (five photos, two PDFs), the voice matcher, the review ledger, the API, the two layouts, the phone frame, the dark palette's contrast ratios, and that every string a patient can read exists in both languages. The parity test is the one that matters most: the browser evaluates the same rule data with its own engine, and the build fails if it disagrees with Python on any case.

## What this does not do

- **No clinical validation.** No oncologist has reviewed the rules. Ten are flagged with specific questions in RULES.md.
- **No diagnosis, no treatment, no drug advice, no dose.** Not by omission: those outputs do not exist in the code.
- **No real patient data.** Every report, photo and answer in the repository is synthetic. There is no account, no database and no analytics, and the server keeps nothing.
- **Not for children, pregnancy or stem-cell transplant.** The sources are adult oncology guidance.
- **OCR has limits.** On a clean photographed report it reads every row. On a skewed, shadowed phone photo it reads about four of six rows and refuses the rest rather than guessing. The measured numbers, including the failures, are in [EVALUATION.md](EVALUATION.md).

## Where the detail is

| | |
| --- | --- |
| [RULES.md](RULES.md) | every rule in plain language, its citation, and the open questions for a clinician |
| [EVALUATION.md](EVALUATION.md) | measured accuracy, the confidence-threshold trade-off, and what is not measured |
| [DEVPOST.md](DEVPOST.md) | the submission writeup |
| [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | shot list for the demo video |

## How it is built

`engine/rules.py` holds the rule set as data: conditions are a small JSON expression tree, not code, so the Python engine and the offline JavaScript engine evaluate byte-identical rules. `engine/labs/` holds the OCR pipeline, the analyte catalogue (names and units only, never reference ranges) and the neutral explanation layer. `app/main.py` is a stateless FastAPI surface. `app/static/` is plain JavaScript with no build step. Sources are listed in RULES.md section 7.
