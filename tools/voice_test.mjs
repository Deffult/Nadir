// Replay spoken transcripts through the voice matcher.
// Run by tests/test_voice.py; no microphone and no network involved.
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const Voice = require("../app/static/voice.js");

const CASES = [
  ["chills", "لا توجد قشعريرة", "none"],
  ["chills", "عندي قشعريرة", "chills"],
  ["chills", "كان عندي ارتجاف شديد", "rigors"],
  ["chills", "I had shaking chills", "rigors"],
  ["breathing", "تنفسي طبيعي", "normal"],
  ["breathing", "عندي ضيق نفس عند المجهود", "exertion"],
  ["breathing", "ضيق نفس وأنا جالس", "rest"],
  ["alertness", "أنا مشوش شوية", "confused"],
  ["alertness", "نعسان جدا", "drowsy"],
  ["alertness", "واعي وطبيعي", "normal"],
  ["bleeding", "لا يوجد نزيف", "none"],
  ["bleeding", "عندي كدمات جديدة", "minor"],
  ["bleeding", "نزيف لا يتوقف", "active"],
  ["bleeding", "قيء دم", "gi"],
  ["intake", "آكل بشكل طبيعي", "normal"],
  ["intake", "آكل أقل من المعتاد", "reduced"],
  ["intake", "أتقيأ ولا أستطيع إبقاء السوائل", "unable"],
  ["mouth", "لا يوجد تقرحات", "none"],
  ["mouth", "عندي تقرحات لكن آكل", "sores_eating"],
  ["mouth", "تقرحات تمنعني من الأكل", "sores_not_eating"],
  ["bowel", "طبيعي", "normal"],
  ["bowel", "عندي إسهال", "diarrhea"],
  ["bowel", "دم في البراز", "bloody"],
  ["respondent", "أنا المريض", "patient"],
  ["respondent", "أنا مرافق", "caregiver"]
];

const TEMPS = [
  ["الحرارة ٣٨ فاصلة خمسة", 38.5],
  ["حرارتي ثمانية وثلاثين", 38],
  ["my temperature is 39.2", 39.2],
  ["الحرارة 37", 37]
];

const mismatches = [];
for (const [qid, phrase, expect] of CASES) {
  const got = Voice.match(qid, phrase);
  if (!got || got.value !== expect) mismatches.push({ qid, phrase, got: got && got.value, expect });
}
for (const [phrase, expect] of TEMPS) {
  const got = Voice.parseTemperature(phrase);
  if (got !== expect) mismatches.push({ qid: "temp_c", phrase, got, expect });
}
// Ambiguous phrases must return null rather than pick a side.
const ambiguous = ["ضيق نفس", "مش عارف", "blah"].filter((p) => {
  const q = p === "ضيق نفس" ? "breathing" : "chills";
  return Voice.match(q, p) !== null;
});

process.stdout.write(JSON.stringify({ total: CASES.length + TEMPS.length, mismatches, ambiguous }));
