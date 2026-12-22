# Nadir demo script

Target length: exactly 2 minutes 57 seconds, which is 177 seconds. The last shot holds the closing card for its final six seconds, so the repo link stays on screen long enough to read and copy. Narration is written for text-to-speech: short sentences, no parentheses, no symbols that read badly out loud. Numbers are spelled where a synthesiser would misread them.

Record at 1440x900 for every shot. The app is desktop-first now, so the phone frame appears only in shot 3, where it demonstrates the Phone button. Keep the browser at 100% zoom.

---

**1. Cold open. Phone, Arabic, start screen. 0:00 - 0:12**

On screen: the Arabic start screen on the desktop layout, the two outcome cards side by side and the two halves below them.

Narration: "Two in the morning. You are on chemotherapy. Your temperature is thirty-eight point four. Do you go to the emergency room, or do you wait until morning?"

**2. The problem, stated once. Cut to the English result screen. 0:12 - 0:26**

On screen: the English emergency result, the red card filling the frame.

Narration: "Fever after chemotherapy can be neutropenic sepsis. The guidance says treat it as an emergency. The information exists. It is just not in the room at two in the morning."

**3. The symptom check. Phone, English, start screen. 0:26 - 0:38**

On screen: the start screen in phone mode for two seconds, then click Phone to return to the desktop layout and show the first question appearing with the answer rail on the right.

Narration: "Nadir asks eight short questions. Temperature. Chills. Breathing. Alertness. Bleeding. Whether food and fluids stay down. Mouth sores. Bowel changes."

**4. Answering, quickly. 0:38 - 0:44**

On screen: fast cuts of answers being clicked on the desktop form. Temperature thirty-eight point five. Everything else normal, and the rail counting up on the right.

Narration: "A temperature of thirty-eight point five, with nothing else wrong, is enough."

**5. The result and its reason. 0:44 - 0:59**

On screen: the red emergency card, then scroll to the rule id, the plain-language reason, and open the source.

Narration: "One answer. Go to the emergency room now. Below it, the rule that fired, the reason in plain language, and the published citation with its section. Every rule in the app carries one."

**6. It never clears anyone. 0:59 - 1:11**

On screen: back to the start screen, then the calm case result in amber.

Narration: "There is no stay-home answer. An earlier version had one. I removed it. The mildest thing Nadir can say is contact your oncology team today."

**7. Arabic and voice. 1:11 - 1:27**

On screen: switch to Arabic. Click the microphone on a question. The confirmation panel appears: what was heard, and the three buttons.

Narration: "The same check in Arabic, with right-to-left layout. Answers can be spoken. Nadir shows what it heard and asks for confirmation before it uses an answer. A misheard answer never silently changes the outcome."

**8. The printable summary. 1:27 - 1:38**

On screen: the print preview, one page.

Narration: "One page to hand to the triage nurse. The action, the reason, the citation, every answer, and the line that this is a prototype."

**9. The lab report half. 1:38 - 1:59**

On screen: the lab upload screen. Upload the synthetic report photo. The result appears as a two-column grid of value cards with badges.

Narration: "The second half. A photo of a blood test. Nadir reads it, and for each value shows the number, the unit, and the range printed on the patient's own report. It says whether the value is inside or outside that range. It never says what the value means."

**10. Questions for the team. 1:59 - 2:10**

On screen: scroll to the question list in Arabic.

Narration: "Then three to five questions to ask the oncology team, built from the values that fall outside the range. Written to be read out loud on the phone."

**11. Unread stays unread. 2:10 - 2:22**

On screen: a hard photo, or the unread box from the skewed fixture.

Narration: "When a line cannot be read confidently, it is shown as unread. Nadir does not guess a number. Two independent readings must agree before a value is displayed."

**12. The engineering, in one breath. 2:22 - 2:37**

On screen: terminal, the test run, then the evaluation table.

Narration: "More than a hundred automated tests. Thirty-eight clinical cases. Zero missed red flags. The same rules run on the server and in the browser, and a test fails the build if they disagree."

**13. Close. 2:37 - 2:57**

On screen: the closing card, on screen for the whole shot. It carries the app name, the disclaimer line, and the repo link on its own line, large enough to read at phone size:

```
Nadir
A two-action symptom check and lab-report explainer for people having chemotherapy.

Hackathon prototype. The rules are simulated from published guidance
and have not been clinically validated. It does not diagnose anyone.
It flags the emergency and routes the person to a professional.

github.com/Deffult/Nadir
```

The narration runs over the first fourteen seconds. The card then holds silent for the last six seconds with the link still on screen, so anyone watching can read it and copy it. Do not cut or fade before 2:57.

Narration: "Nadir is a hackathon prototype. The rules are simulated from published guidance and have not been clinically validated. It does not diagnose anyone. It flags the emergency and routes the person to a professional."

---

## Shot checklist

- [ ] Desktop window at 1440 by 900 for every shot; phone mode only inside shot 3
- [ ] Record the set twice, once light and once dark, and use one theme per shot for consistency
- [ ] Arabic shots: 1, 7, 10
- [ ] English shots: 2, 3, 4, 5, 6, 8, 9, 11, 12
- [ ] Terminal shot ready: `python3 -m pytest -q`
- [ ] Evaluation table open: EVALUATION.md section 1 and 2
- [ ] Closing card built as an image or a static page: name, disclaimer, `github.com/Deffult/Nadir`
- [ ] No real patient data anywhere on screen; use the synthetic fixtures only
- [ ] Final export is 2:57.000 exactly; check the duration of the file, not the timeline

---

## Timing budget

Total: 177 seconds, 2:57 exactly. The narration is the recorded voice, 135.56 seconds across the thirteen lines, measured from the delivered WAV files. The other 41.44 seconds are the gaps between shots and the hold on the closing card. Each line starts 0.4 s into its shot and the rest of the gap is silent tail.

| Shot | Window | Length | Narration | Silent |
| --- | --- | --- | --- | --- |
| 1 Cold open | 0:00 - 0:12 | 12 s | 9.96 s | 2.04 s |
| 2 The problem | 0:12 - 0:26 | 14 s | 11.08 s | 2.92 s |
| 3 The symptom check | 0:26 - 0:38 | 12 s | 10.52 s | 1.48 s |
| 4 Answering | 0:38 - 0:44 | 6 s | 4.68 s | 1.32 s |
| 5 The result and its reason | 0:44 - 0:59 | 15 s | 11.56 s | 3.44 s |
| 6 It never clears anyone | 0:59 - 1:11 | 12 s | 10.12 s | 1.88 s |
| 7 Arabic and voice | 1:11 - 1:27 | 16 s | 12.16 s | 3.84 s |
| 8 The printable summary | 1:27 - 1:38 | 11 s | 9.60 s | 1.40 s |
| 9 The lab report half | 1:38 - 1:59 | 21 s | 15.24 s | 5.76 s |
| 10 Questions for the team | 1:59 - 2:10 | 11 s | 8.48 s | 2.52 s |
| 11 Unread stays unread | 2:10 - 2:22 | 12 s | 9.12 s | 2.88 s |
| 12 The engineering | 2:22 - 2:37 | 15 s | 10.80 s | 4.20 s |
| 13 Close and repo link | 2:37 - 2:57 | 20 s | 12.24 s | 7.76 s |
| **Total** | **0:00 - 2:57** | **177 s** | **135.56 s** | **41.44 s** |

This table is the render that was built and measured, not a plan. The video is 5310 frames at 30 fps, which is 177.000 seconds; the MP4 container reports 177.033 because the AAC audio track pads its final frame. Shot 13 keeps its closing card on screen for the last 20 seconds, with the last 7.76 seconds silent and the repo link up the whole time.
