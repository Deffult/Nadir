/* Arabic voice answers for the symptom check.
 *
 * Two jobs, both deterministic and testable without a microphone:
 *   1. normalise a transcript and match it to one option of one question
 *   2. read a temperature out of a spoken phrase
 *
 * Nothing is ever applied silently: app.js always shows what was heard and asks
 * the person to confirm before the answer is set.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.NadirVoice = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var AR_DIGITS = { "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9" };

  function normalise(text) {
    var t = String(text || "").toLowerCase();
    t = t.replace(/[\u064B-\u0652\u0670\u0640]/g, "");          // tashkeel + tatweel
    t = t.replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه");
    t = t.replace(/[٠-٩]/g, function (d) { return AR_DIGITS[d]; });
    t = t.replace(/[،؛;:!?"'«»()]/g, " ");
    return t.replace(/\s+/g, " ").trim();
  }

  var KEYWORDS = {
    chills: {
      rigors: ["ارتجاف شديد", "ارتجاف", "رجفه", "shaking chills", "rigors", "shivering hard"],
      chills: ["قشعريره", "بردان", "قشعريره بدون", "chills", "chilly", "feeling cold"],
      none: ["لا توجد قشعريره", "لا قشعريره", "مفيش قشعريره", "بدون قشعريره", "no chills", "none", "no"]
    },
    breathing: {
      rest: ["ضيق نفس وانا جالس", "وانا جالس", "في الراحه", "at rest", "sitting still", "while sitting"],
      exertion: ["مجهود", "بمجهود", "عند المجهود", "exertion", "on effort", "light effort", "walking"],
      normal: ["تنفسي طبيعي", "طبيعي", "normal", "fine", "no problem breathing", "بخير"]
    },
    alertness: {
      confused: ["مشوش", "هلوسه", "كلام غير مفهوم", "confused", "not making sense", "disoriented"],
      drowsy: ["نعاس", "نعسان", "صعوبه في الايقاظ", "drowsy", "sleepy", "hard to wake"],
      normal: ["واعي", "طبيعي", "كالمعتاد", "alert", "normal", "like myself"]
    },
    bleeding: {
      gi: ["قيء دم", "براز اسود", "دم في القيء", "vomiting blood", "black stools", "blood in vomit"],
      active: ["نزيف لا يتوقف", "نزيف مستمر", "بينزف", "bleeding that will not stop", "bleeding wont stop", "heavy bleeding"],
      minor: ["كدمات", "نزيف توقف", "نزيف الانف وقف", "bruise", "bruising", "bleed that stopped"],
      none: ["لا يوجد نزيف", "مفيش نزيف", "بدون نزيف", "no bleeding", "none", "no"]
    },
    intake: {
      unable: ["لا استطيع ابقاء", "اتقيأ", "بترجع", "لا احتفظ بالسوائل", "cannot keep fluids", "vomiting everything", "cant keep anything down"],
      reduced: ["اقل من المعتاد", "اكل قليل", "less than usual", "eating less", "reduced"],
      normal: ["اكل بشكل طبيعي", "طبيعي", "normal", "eating normally", "fine"]
    },
    mouth: {
      sores_not_eating: ["تمنعني من الاكل", "لا استطيع الاكل", "تقرحات تمنعني", "sores stopping me eating", "cannot eat because of sores"],
      sores_eating: ["تقرحات", "تقرح", "sores", "ulcers", "mouth pain"],
      none: ["لا يوجد تقرحات", "مفيش تقرحات", "no sores", "none", "no"]
    },
    bowel: {
      bloody: ["دم في البراز", "براز فيه دم", "blood in stool", "bloody stool"],
      diarrhea: ["اسهال", "diarrhoea", "diarrhea", "loose stools"],
      normal: ["طبيعي", "normal", "fine", "no change"]
    },
    respondent: {
      caregiver: ["مرافق", "احد افراد الاسره", "زوجتي", "ابني", "caregiver", "family member", "my son", "my wife"],
      patient: ["المريض", "انا", "the patient", "myself", "me"]
    }
  };

  var NUMBER_WORDS = {
    "خمسه وثلاثين": 35, "سته وثلاثين": 36, "سبعه وثلاثين": 37, "ثمانيه وثلاثين": 38,
    "تسعه وثلاثين": 39, "اربعين": 40, "واحد واربعين": 41, "اثنين واربعين": 42,
    "thirty five": 35, "thirty six": 36, "thirty seven": 37, "thirty eight": 38,
    "thirty nine": 39, "forty": 40, "forty one": 41, "forty two": 42
  };

  var DIGIT_WORDS = {
    "واحد": 1, "اثنين": 2, "ثلاثه": 3, "اربعه": 4, "خمسه": 5, "سته": 6,
    "سبعه": 7, "ثمانيه": 8, "تسعه": 9, "one": 1, "two": 2, "three": 3,
    "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9
  };

  function parseTemperature(text) {
    var t = normalise(text);
    var value = null;
    var m = t.match(/(\d{1,2})(?:\s*[.,]\s*(\d+))?/);
    if (m) {
      value = parseFloat(m[1] + (m[2] ? "." + m[2] : ""));
      if (m[2]) return Math.round(value * 10) / 10;
    }
    var dm = t.match(/(?:فاصله|فاصلة|نقطه|نقطة|point)\s*(\d|واحد|اثنين|ثلاثه|اربعه|خمسه|سته|سبعه|ثمانيه|تسعه|one|two|three|four|five|six|seven|eight|nine)/);
    if (dm && value !== null) {
      var frac = /\d/.test(dm[1]) ? parseInt(dm[1], 10) : DIGIT_WORDS[dm[1]];
      if (frac !== undefined) return Math.round((Math.floor(value) + frac / 10) * 10) / 10;
    }
    if (value === null) {
      Object.keys(NUMBER_WORDS).forEach(function (word) {
        if (value === null && t.indexOf(word) !== -1) value = NUMBER_WORDS[word];
      });
    }
    if (value === null) return null;
    if (/\b(ونصف|و نصف|half)\b/.test(t) && value % 1 === 0) value += 0.5;
    if (value < 30 || value > 45) return null;
    return Math.round(value * 10) / 10;
  }

  function match(qid, text) {
    var t = normalise(text);
    if (!t) return null;
    if (qid === "temp_c") {
      var temp = parseTemperature(text);
      return temp === null ? null : { value: temp, confidence: "high" };
    }
    var table = KEYWORDS[qid];
    if (!table) return null;

    var best = null;
    var bestScore = 0;
    var tie = false;
    Object.keys(table).forEach(function (value) {
      var score = 0;
      table[value].forEach(function (kw) {
        var k = normalise(kw);
        if (k && t.indexOf(k) !== -1) score += k.length;
      });
      if (score > bestScore) {
        best = value;
        bestScore = score;
        tie = false;
      } else if (score === bestScore && score > 0) {
        tie = true;
      }
    });
    if (!best || tie) return null;
    return { value: best, confidence: bestScore >= 6 ? "high" : "low" };
  }

  function create(opts) {
    opts = opts || {};
    var Recognition = (typeof window !== "undefined") &&
      (window.SpeechRecognition || window.webkitSpeechRecognition);
    var supported = Boolean(Recognition);

    function listen(lang, onResult, onError) {
      if (!supported) {
        onError("unsupported");
        return null;
      }
      var rec = new Recognition();
      rec.lang = lang || "ar-EG";
      rec.interimResults = false;
      rec.maxAlternatives = 3;
      rec.continuous = false;
      var done = false;
      rec.onresult = function (event) {
        done = true;
        var alternatives = [];
        var result = event.results[0];
        for (var i = 0; i < result.length; i++) alternatives.push(result[i].transcript);
        onResult({ heard: alternatives[0] || "", alternatives: alternatives });
      };
      rec.onerror = function (event) {
        done = true;
        onError(event.error || "error");
      };
      rec.onend = function () {
        if (!done) onError("no-speech");
      };
      try {
        rec.start();
      } catch (err) {
        onError("start-failed");
      }
      return rec;
    }

    return { supported: supported, listen: listen, match: match, parseTemperature: parseTemperature, normalise: normalise };
  }

  return { create: create, match: match, parseTemperature: parseTemperature, normalise: normalise, KEYWORDS: KEYWORDS };
});
