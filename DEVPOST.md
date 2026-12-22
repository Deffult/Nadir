# Nadir

### A two-action symptom check and lab-report explainer for people having chemotherapy, in Arabic and English.

---

## Inspiration

A person on chemotherapy finishes a cycle and goes home with a printed sheet of instructions and a phone number. Then, at two in the morning, they have a temperature of 38.4 and a shaking chill. They are not deciding between two treatments. They are deciding whether to wake a neighbour, find a car, and sit in an emergency department for six hours, or to wait until morning and hope.

That decision is where chemotherapy kills people. Fever after chemotherapy can be neutropenic sepsis, and the guidance is blunt about it: NICE CG151 says to treat suspected neutropenic sepsis as an acute medical emergency, and the ASCO and IDSA guideline says to assume a bacterial infection and give antibiotics within an hour of triage. The information exists. It just is not in the room at two in the morning.

The second half of Nadir comes from the same place. Patients are handed lab printouts full of numbers and reference ranges, photograph them, and send them to a relative who is not a doctor. Everyone wants to know whether the number is bad. Nobody in that conversation is allowed to answer it.

This was built in Cairo, for patients here. Half the people I had in mind read Arabic more comfortably than English, and many are using a cheap Android phone with an intermittent connection.

## What it does

Nadir has two halves.

**The symptom check.** Eight short questions: temperature, chills, breathing, alertness, bleeding, whether food and fluids stay down, mouth sores, bowel changes. It returns one of exactly two answers.

- **Emergency now.** A red flag is present. Go to the emergency room.
- **Contact your oncology team today.** No red flag was reported. Call your team today and tell them what you answered.

Every result shows the rule that fired, the reasoning in plain language, and the published citation with its section. The mildest thing Nadir can say is "contact your team today". It has no "stay home" answer, and it never tells anyone that waiting is safe.

**The lab report explainer.** A photo or PDF of a blood test is read by OCR, parsed, and explained value by value: the number, the unit, the range printed on the patient's own report, and whether the value sits inside or outside that range. Then three to five specific questions to ask the oncology team, generated from the values that fall outside the range. It reports what the paper says. It never says what a value means clinically, never suggests a diagnosis or a treatment, and never tells anyone to delay care.

Both halves work in Arabic and English with proper right-to-left layout, work offline after the first visit, and print a one-page summary the patient can hand to a clinician.

**It is built for a laptop, not a phone.** The people who use this most are sitting at a computer: a clinician showing a patient, or a family member reading a report at the kitchen table. So the desktop layout is the default and it uses the width it has. The start screen puts the two halves side by side. The symptom check runs the questions in a main column with a rail on the right that counts the answers as they are given. The result puts the reasoning beside its citation instead of stacking them. The lab values sit in a two-column grid with the badge on the same line as the name. The clinician review screen is a rule list next to the selected rule's detail, which is how a review tool should read. A **Phone** button in the header wraps the same app in a 390 by 844 frame for demonstration, and the choice survives a reload.

**It follows the system theme.** Light or dark comes from the operating system, with no switch to remember, and it updates live if the setting changes while the app is open. The dark palette is not an inversion: the teal, the red and the amber are re-picked for a dark page, and every text-on-surface pair is checked for contrast in the test suite rather than eyeballed. Body text measures 16.1:1 in light and 16.0:1 in dark; the red result card 6.8 and 7.6. The print sheet stays white in both, because it is a sheet of paper. The symptom check also accepts spoken Arabic answers, always showing what it heard and asking for confirmation before using an answer.

## How I built it

The rule set is data, not code. Each rule is an id, a JSON condition, an action, a plain-language rationale in both languages, and a citation with a section-level locator. Because conditions are data, the same rule table is evaluated by the Python engine on the server and by a second engine in the browser when the device is offline. A test replays all 38 clinical cases through both and fails the build if they disagree on any case.

The lab pipeline is two OCR passes over the same photo: one English, one Arabic. On a real report the English pass reads the numbers correctly and the Arabic names as noise, and the Arabic pass reads the Arabic names correctly and damages the numeric columns. So the two passes are paired row by row: the Arabic pass supplies the test name, the English pass supplies the value, unit and range. Rows are only paired when both passes agree on the value; when they do not, the row comes back unread. Every numeric word also carries a Tesseract confidence score, and a number below the threshold is refused rather than shown.

There is a third component that matters for trust: a clinician review screen. Every rule, its citation and its flagged status, with accept, edit and reject controls that write to a JSON ledger in the repository. A decision taken against an older rule-set version is marked stale and needs re-review.

## Challenges

**I deleted my own third answer.** My first version returned three actions, including "continue at home". It looked reasonable and it was the most dangerous thing in the product: an app that clears a chemotherapy patient is making a clinical judgement it cannot support, and no disclaimer fixes that. I removed the outcome, added a fallback rule so silence can never read as reassurance, and wrote tests that fail if any rule can ever produce a clearance. That was the most important change I made.

**Arabic OCR is not one problem, it is two.** The Arabic model reads Arabic words well and numbers badly; the English model does the opposite. Pairing the two passes took several attempts, because a naive row-by-row merge shifts every value by one as soon as a pass drops a row. The version that ships pairs rows only on an exact index match and a cross-check of the value, and it refuses the row when either check fails.

**A lost digit is the failure that can hurt.** "55" read as "5" looks completely plausible. Tesseract's per-word confidence helps a little, but it was confident about the wrong digit in my landscape fixture, so confidence alone is not enough. What caught the dangerous case was the second reading: two independent OCR passes must agree on the value before it is shown. One known misread survives that check and is documented rather than hidden.

**Right-to-left breaks numbers.** In Arabic, a printed range "12.0 - 15.0" rendered as "15.0 - 12.0", which is a different range on a medical report. Every numeric run is now isolated as a left-to-right unit and cannot break across lines.

**Measured limits, not claims.** My evaluation runs the same tables as the test suite and writes the numbers into the repository. On a clean photographed report it reads every row. On a skewed, shadowed phone photo it reads four of six rows and refuses the other two. On a two-page PDF with a text layer, every row. On an Arabic PDF whose text layer comes out as glyph forms, the app refuses the file rather than guessing. I would rather publish those numbers than claim accuracy I do not have.

## What I learned

A symptom checker is mostly defined by what it refuses to say. The engineering that mattered was not the classifier or the UI. It was the refusal paths: no clearance outcome, no guessing on an unreadable row, no clinical interpretation of a lab value, no treatment advice. Each refusal needed its own test, because each one is easy to remove later by accident.

I also learned that a citation is not decoration. Writing a rule with a guideline, a section and a year forces you to notice when you are inventing a threshold. Several rules I wanted to write did not survive that test and are listed as deliberately absent.

## What's next

- Clinical review of the ten flagged rules, then a second pass on the thresholds.
- A native Arabic review of the wording by an oncology nurse.
- A larger fixture set of real phone photos: creases, glare, handwriting, multi-page landscape sheets.
- A hotline integration so the "contact your team today" outcome can open a call instead of describing one.

## Built with

Python, FastAPI, Tesseract OCR with the Arabic and English traineddata, pdftotext with pdfminer as a fallback, vanilla JavaScript with a service worker for offline use, Noto Naskh Arabic for Arabic typography, pytest, and a JSON review ledger in place of a database.

All clinical content is simulated from published guidance for this hackathon. It is not a medical device and has not been clinically validated.
