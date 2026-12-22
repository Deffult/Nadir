/* Nadir front end. No framework, no build step, works offline.
 *
 * The decision itself comes from the server when it is reachable and from the
 * cached rule table (engine.js) when it is not. Both paths are tested against
 * the same clinical case table.
 */
(function () {
  "use strict";

  var LOG_KEY = "nadir.log.v1";
  var LANG_KEY = "nadir.lang";
  var MODE_KEY = "nadir.mode";
  var CATALOG_KEY = "nadir.catalog.v1";
  var LOG_LIMIT = 200;

  var state = {
    lang: localStorage.getItem(LANG_KEY) || "en",
    catalog: null,
    answers: {},
    context: {},
    lastResult: null,
    engine: null,
    offline: !navigator.onLine
  };

  /* ------------------------------------------------------------------ */
  /* Copy                                                                */
  /* ------------------------------------------------------------------ */
  var T = {
    skip: { en: "Skip to content", ar: "تخطَّ إلى المحتوى" },
    protoTag: { en: "Hackathon prototype", ar: "نموذج أولي لهاكاثون" },
    protoBody: {
      en: "Rules are simulated from published guidance for a student competition and are not clinically validated. Do not use this for a real medical decision.",
      ar: "القواعد محاكاة من إرشادات منشورة لأغراض مسابقة طلابية ولم تُعتمد سريريًا. لا تستخدم هذا التطبيق لاتخاذ قرار طبي حقيقي."
    },
    navLog: { en: "Log", ar: "السجل" },
    modePhone: { en: "Phone", ar: "هاتف" },
    modePhoneOn: { en: "Phone mode on. Switch to the desktop layout.", ar: "وضع الهاتف مُشغَّل. العودة إلى تخطيط الحاسوب." },
    modePhoneOff: { en: "Switch to phone mode.", ar: "التحويل إلى وضع الهاتف." },
    railTitle: { en: "Your answers", ar: "إجاباتك" },
    railProgress: { en: "{n} of {t} answered", ar: "{n} من {t} تمت الإجابة" },
    railEmpty: { en: "Nothing answered yet.", ar: "لا توجد إجابات بعد." },
    navRules: { en: "Rules and sources", ar: "القواعد والمصادر" },
    startTitle: { en: "Is this an emergency?", ar: "هل هذه حالة طارئة؟" },
    startLede: {
      en: "Eight short questions for someone having chemotherapy. Nadir gives one of two answers, and the reason for it.",
      ar: "ثمانية أسئلة قصيرة لمن يتلقى العلاج الكيميائي. يعطي نذير إحدى نتيجتين فقط، مع سببها."
    },
    actionErShort: { en: "Emergency now", ar: "طوارئ الآن" },
    actionCallShort: { en: "Contact your team today", ar: "تواصل مع فريقك اليوم" },
    startEr: {
      en: "A red flag is present. Go to the emergency room.",
      ar: "توجد علامة خطر. اذهب إلى الطوارئ."
    },
    startCall: {
      en: "No red flag was reported. Contact your oncology team today and tell them what you answered.",
      ar: "لم تُبلَّغ عن علامة خطر. تواصل مع فريق الأورام اليوم وأخبرهم بإجاباتك."
    },
    neverClears: {
      en: "Nadir never clears anyone. It has no \"stay home\" or \"wait and see\" answer, and it is not a diagnosis.",
      ar: "لا يقول نذير أبدًا إنك بخير. لا توجد فيه نتيجة \"ابقَ في المنزل\" أو \"انتظر\"، وهو ليس تشخيصًا."
    },
    startBtn: { en: "Start the check", ar: "ابدأ الفحص" },
    offlineNote: { en: "Works offline after the first visit.", ar: "يعمل دون إنترنت بعد أول زيارة." },
    formTitle: { en: "Your answers", ar: "إجاباتك" },
    formHint: {
      en: "Answer for right now. If you are answering for someone else, answer as they are.",
      ar: "أجب عن حالتك الآن. وإذا كنت تجيب عن شخص آخر، فأجب بحسب حالته هو."
    },
    ctxLegend: { en: "About the treatment", ar: "عن العلاج" },
    back: { en: "Back", ar: "رجوع" },
    submit: { en: "Get the answer", ar: "اعرض النتيجة" },
    resultEyebrow: { en: "The answer", ar: "النتيجة" },
    whyTitle: { en: "Why", ar: "لماذا" },
    sourceSummary: { en: "Source for this rule", ar: "مصدر هذه القاعدة" },
    alsoTitle: { en: "Also recorded", ar: "سُجِّل أيضًا" },
    reviewFlag: {
      en: "For your clinician (this rule is flagged for clinical review): ",
      ar: "لطبيبك (هذه القاعدة مُعلَّمة للمراجعة السريرية): "
    },
    print: { en: "Print the one-page summary", ar: "اطبع الملخص لصفحة واحدة" },
    again: { en: "Start again", ar: "ابدأ من جديد" },
    logTitle: { en: "Decision log", ar: "سجل القرارات" },
    logHint: {
      en: "Stored only in this browser. The server keeps nothing.",
      ar: "محفوظ في هذا المتصفح فقط. الخادم لا يحتفظ بشيء."
    },
    export: { en: "Download the log", ar: "تنزيل السجل" },
    clear: { en: "Delete the log", ar: "حذف السجل" },
    rulesTitle: { en: "Rules and sources", ar: "القواعد والمصادر" },
    footLine: {
      en: "Nadir is a triage aid, not a diagnosis, and not a substitute for a clinician. If you are worried at any point, go to the emergency room.",
      ar: "نذير أداة مساعدة للفرز، وليس تشخيصًا ولا بديلًا عن الطبيب. وإذا قلقت في أي وقت فاذهب إلى الطوارئ."
    },
    required: { en: "Please answer every question.", ar: "يرجى الإجابة عن كل سؤال." },
    emptyLog: { en: "No decisions recorded yet.", ar: "لا توجد قرارات مسجلة بعد." },
    offlineResult: {
      en: "Answered offline from the cached rule set.",
      ar: "تمت الإجابة دون إنترنت من القواعد المحفوظة."
    },
    onlineResult: { en: "Answered by the Nadir rule engine.", ar: "أجاب محرك قواعد نذير." },
    clearConfirm: { en: "Delete every saved decision from this browser?", ar: "حذف كل القرارات المحفوظة من هذا المتصفح؟" },
    answerLabel: { en: "Answer", ar: "الإجابة" },
    notMeasured: { en: "Not measured", ar: "لم تُقَس" },
    notSure: { en: "Not sure", ar: "غير متأكد" },
    ruleNo: { en: "Rule", ar: "القاعدة" },
    version: { en: "Rule set", ar: "إصدار القواعد" },
    reviewBadge: { en: "Needs clinical review", ar: "تحتاج مراجعة سريرية" },
    printTitle: { en: "Patient summary for the emergency department", ar: "ملخص المريض لقسم الطوارئ" },
    printSub: {
      en: "Bring this page to the emergency department or read it to your oncology team.",
      ar: "خذ هذه الصفحة إلى الطوارئ أو اقرأها لفريق الأورام."
    },
    printAction: { en: "Action advised", ar: "الإجراء الموصى به" },
    printReason: { en: "Reason", ar: "السبب" },
    printAnswers: { en: "Reported answers", ar: "الإجابات المبلَّغ عنها" },
    printWhen: { en: "Recorded", ar: "وقت التسجيل" },
    printFine: {
      en: "Generated by Nadir, a hackathon prototype. The rules are simulated from published guidance and are not clinically validated. This is a triage aid, not a diagnosis and not a substitute for clinical assessment.",
      ar: "أُنشئت بواسطة نذير، نموذج أولي لهاكاثون. القواعد محاكاة من إرشادات منشورة ولم تُعتمد سريريًا. هذه أداة مساعدة للفرز وليست تشخيصًا ولا بديلًا عن التقييم السريري."
    },
    printSigns: { en: "Seen by / time / notes", ar: "استلمها / الوقت / ملاحظات" },
    modeTriage: { en: "Symptom check", ar: "فحص الأعراض" },
    modeTriageSub: {
      en: "Eight questions. Emergency now, or contact your team today.",
      ar: "ثمانية أسئلة. طوارئ الآن، أو تواصل مع فريقك اليوم."
    },
    modeLabs: { en: "Explain my lab report", ar: "اشرح تقرير تحاليلي" },
    modeLabsSub: {
      en: "A photo or PDF of a blood test, explained value by value in Arabic and English.",
      ar: "صورة أو ملف PDF لتحليل دم، مشروحًا قيمة بقيمة بالعربية والإنجليزية."
    },
    labsTitle: { en: "Explain my lab report", ar: "اشرح تقرير تحاليلي" },
    labsIntro: {
      en: "Upload a photo or PDF of a blood test. Nadir shows each value, the range printed on your own report, and whether the value sits inside or outside it. It does not interpret the numbers.",
      ar: "ارفع صورة أو ملف PDF لتحليل دم. يعرض نذير كل قيمة، والمجال المطبوع في تقريرك نفسه، وهل القيمة داخل هذا المجال أم خارجه. وهو لا يفسّر الأرقام."
    },
    labsPick: { en: "Choose a photo or PDF", ar: "اختر صورة أو ملف PDF" },
    labsPickHint: {
      en: "Straight on, in good light. The file is read and discarded; nothing is stored on the server.",
      ar: "صوّر الورقة مستقيمة وفي إضاءة جيدة. يُقرأ الملف ثم يُهمل؛ لا يُخزَّن شيء على الخادم."
    },
    labsPasteSummary: { en: "Or paste the text of the report", ar: "أو الصق نص التقرير" },
    labsPasteBtn: { en: "Explain this text", ar: "اشرح هذا النص" },
    labsResultTitle: { en: "What your report says", ar: "ما يقوله تقريرك" },
    labsUnreadTitle: { en: "Not read confidently", ar: "لم تُقرأ بثقة" },
    labsUnreadHint: { en: "Nadir does not guess. Check these lines with your team.", ar: "لا يخمّن نذير. راجع هذه الأسطر مع فريقك." },
    labsQuestionsTitle: { en: "Questions to ask your oncology team", ar: "أسئلة تسألها لفريق الأورام" },
    labsPrint: { en: "Print this explanation", ar: "اطبع هذا الشرح" },
    openReview: { en: "Open the clinician review", ar: "افتح مراجعة الطبيب" },
    reviewTitle: { en: "Clinician review", ar: "مراجعة الطبيب" },
    reviewIntro: {
      en: "Read each rule with its citation and record accept, edit or reject. Decisions are written to data/review.json, so the review state travels with the code. Edit and reject require a note.",
      ar: "اقرأ كل قاعدة مع مصدرها وسجّل: قبول أو تعديل أو رفض. تُكتب القرارات في data/review.json لتبقى مع الكود. التعديل والرفض يحتاجان ملاحظة."
    },
    reviewerName: { en: "Reviewer", ar: "المراجع" },
    printName: { en: "Name and age", ar: "الاسم والعمر" },
    printAlso: { en: "Also noted", ar: "سُجِّل أيضًا" }
  };

  function t(key) {
    var entry = T[key];
    if (!entry) return key;
    return entry[state.lang] || entry.en;
  }

  // Arabic is right-to-left, so a run like "12.0 - 15.0" gets reordered on
  // screen unless it is isolated. Every numeric run (a value with its unit, a
  // printed range, a percentage, a threshold in a citation) is wrapped in
  // LRI/PDI isolate marks so the digits and the dash keep their order.
  var SAFE_RUN = /[0-9A-Za-z.,\-\u2013\/^%°×µ()\[\]<>=+_ ]+/g;

  function iso(text) {
    if (text === null || text === undefined) return "";
    var str = String(text);
    if (!/[0-9]/.test(str)) return str;
    return str.replace(SAFE_RUN, function (match) {
      if (!/[0-9]/.test(match)) return match;
      var leading = match.match(/^\s*/)[0];
      var trailing = match.match(/\s*$/)[0];
      var core = match.trim();
      if (!core) return match;
      // Keep sentence punctuation outside the isolate so a full stop stays a
      // full stop at the end of the Arabic sentence, not part of a number.
      var tailPunct = core.match(/[.,;:!?]+$/);
      var punct = tailPunct ? tailPunct[0] : "";
      if (punct) core = core.slice(0, -punct.length);
      if (!core) return match;
      return leading + "\u2066" + core + "\u2069" + punct + trailing;
    });
  }

  function pick(obj) {
    if (!obj) return "";
    return iso(obj[state.lang] || obj.en || "");
  }

  function locale() {
    return state.lang === "ar" ? "ar-EG-u-nu-latn" : "en-GB";
  }

  function fmtDate(iso) {
    try {
      return new Intl.DateTimeFormat(locale(), {
        dateStyle: "medium",
        timeStyle: "short"
      }).format(new Date(iso));
    } catch (e) {
      return iso;
    }
  }

  /* ------------------------------------------------------------------ */
  /* Catalog                                                             */
  /* ------------------------------------------------------------------ */
  async function loadCatalog() {
    var cached = localStorage.getItem(CATALOG_KEY);
    try {
      var res = await fetch("/static/data/catalog.json", { cache: "no-cache" });
      if (!res.ok) throw new Error("catalog " + res.status);
      state.catalog = await res.json();
      localStorage.setItem(CATALOG_KEY, JSON.stringify(state.catalog));
    } catch (err) {
      if (!cached) throw err;
      state.catalog = JSON.parse(cached);
    }
    state.engine = window.NadirEngine.create(state.catalog);
  }

  /* ------------------------------------------------------------------ */
  /* Language                                                            */
  /* ------------------------------------------------------------------ */
  /* Desktop is the default layout; phone mode wraps the app in a 390x844
     frame and is remembered across screens and reloads. */
  function applyMode(mode) {
    var chosen = mode === "phone" ? "phone" : "desktop";
    document.documentElement.setAttribute("data-mode", chosen);
    var btn = document.getElementById("modeToggle");
    if (btn) {
      btn.setAttribute("aria-pressed", chosen === "phone" ? "true" : "false");
      btn.setAttribute("aria-label", chosen === "phone" ? t("modePhoneOn") : t("modePhoneOff"));
    }
  }

  function storedMode() {
    try { return localStorage.getItem(MODE_KEY); } catch (err) { return null; }
  }

  /* The rail beside the questions: how far along, and what has been answered. */
  function updateRail() {
    var progress = document.getElementById("railProgress");
    var list = document.getElementById("railSummary");
    if (!progress || !list || !state.catalog) return;
    var blocks = Array.prototype.slice.call(document.querySelectorAll("#questions .q"));
    var answered = [];
    blocks.forEach(function (block, index) {
      var q = state.catalog.questions[index];
      var picked = block.querySelector("input[type=radio]:checked");
      var number = block.querySelector("input[type=number]");
      var value = null;
      if (number && number.value.trim() !== "") {
        value = number.value.trim();
      } else if (picked) {
        var label = block.querySelector("label[for='" + picked.id + "']");
        value = label ? label.textContent.trim() : picked.value;
      }
      if (value) answered.push({ q: q, value: value });
    });
    var total = state.catalog.questions.length;
    progress.textContent = t("railProgress").replace("{n}", answered.length).replace("{t}", total);
    var bar = document.getElementById("railBar");
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "rail-bar";
      bar.id = "railBar";
      bar.appendChild(document.createElement("span"));
      progress.parentNode.insertBefore(bar, progress.nextSibling);
    }
    bar.firstChild.style.width = Math.round((answered.length / total) * 100) + "%";
    list.innerHTML = "";
    if (!answered.length) {
      var empty = document.createElement("p");
      empty.className = "rail-empty";
      empty.textContent = t("railEmpty");
      list.appendChild(empty);
      return;
    }
    answered.forEach(function (item) {
      var li = document.createElement("li");
      var name = document.createElement("span");
      name.textContent = pick(item.q.label).split("?")[0];
      var val = document.createElement("span");
      val.textContent = item.value;
      li.appendChild(name);
      li.appendChild(val);
      list.appendChild(li);
    });
  }

  function applyLang() {
    var html = document.documentElement;
    html.lang = state.lang;
    html.dir = state.lang === "ar" ? "rtl" : "ltr";
    document.getElementById("langToggle").textContent = state.lang === "ar" ? "English" : "العربية";
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var key = el.getAttribute("data-i18n");
      if (!T[key]) return;  // a screen that owns its own copy keeps it
      el.textContent = t(key);
    });
    window.dispatchEvent(new CustomEvent("nadir:lang"));
    if (state.catalog) {
      renderQuestions();
      renderRules();
      renderLog();
      if (state.lastResult) renderResult(state.lastResult);
    }
  }

  /* ------------------------------------------------------------------ */
  /* Screens                                                             */
  /* ------------------------------------------------------------------ */
  function show(id) {
    document.querySelectorAll(".screen").forEach(function (s) {
      s.classList.toggle("active", s.id === id);
    });
    window.scrollTo({ top: 0, behavior: "instant" in window ? "instant" : "auto" });
  }

  /* ------------------------------------------------------------------ */
  /* Questions                                                           */
  /* ------------------------------------------------------------------ */
  function optionId(qid, value) {
    return "q_" + qid + "_" + value;
  }

  function renderQuestions() {
    var host = document.getElementById("questions");
    if (!host || !state.catalog) return;
    host.innerHTML = "";
    var rail = document.getElementById("railSummary");
    if (rail) rail.innerHTML = "";

    state.catalog.questions.forEach(function (q, index) {
      var block = document.createElement("fieldset");
      block.className = "q";
      block.setAttribute("role", "radiogroup");
      block.setAttribute("aria-labelledby", "legend_" + q.id);

      var legend = document.createElement("legend");
      legend.className = "q-legend";
      legend.id = "legend_" + q.id;
      legend.textContent = (index + 1) + ". " + pick(q.label);
      block.appendChild(legend);

      if (q.help) {
        var help = document.createElement("p");
        help.className = "q-help";
        help.textContent = pick(q.help);
        block.appendChild(help);
      }

      if (q.kind === "temperature") {
        var row = document.createElement("div");
        row.className = "temp-row";

        var input = document.createElement("input");
        input.type = "number";
        input.step = "0.1";
        input.min = q.min;
        input.max = q.max;
        input.inputMode = "decimal";
        input.id = "tempInput";
        input.setAttribute("aria-label", pick(q.label));
        input.value = state.answers.temp_c == null ? "" : state.answers.temp_c;
        row.appendChild(input);

        var unit = document.createElement("span");
        unit.className = "temp-unit";
        unit.textContent = "°C";
        row.appendChild(unit);

        var unknownWrap = document.createElement("label");
        unknownWrap.className = "unknown-toggle";
        var unknown = document.createElement("input");
        unknown.type = "checkbox";
        unknown.id = "tempUnknown";
        unknown.checked = state.answers.temp_c === null && state.answers.touched_temp === true;
        unknownWrap.appendChild(unknown);
        unknownWrap.appendChild(document.createTextNode(pick(q.unknown_label)));
        row.appendChild(unknownWrap);

        input.addEventListener("input", function () {
          state.answers.touched_temp = true;
          if (input.value === "") {
            state.answers.temp_c = undefined;
          } else {
            state.answers.temp_c = Number(input.value);
            unknown.checked = false;
          }
        });
        unknown.addEventListener("change", function () {
          state.answers.touched_temp = true;
          if (unknown.checked) {
            state.answers.temp_c = null;
            input.value = "";
          } else {
            state.answers.temp_c = undefined;
          }
        });

        block.appendChild(row);
      } else {
        var opts = document.createElement("div");
        opts.className = "opts";
        q.options.forEach(function (opt) {
          var label = document.createElement("label");
          label.className = "opt";
          label.setAttribute("for", optionId(q.id, opt.value));

          var radio = document.createElement("input");
          radio.type = "radio";
          radio.name = q.id;
          radio.value = opt.value;
          radio.id = optionId(q.id, opt.value);
          radio.checked = state.answers[q.id] === opt.value;
          radio.addEventListener("change", function () {
            state.answers[q.id] = opt.value;
          });

          var box = document.createElement("span");
          box.className = "box";
          box.setAttribute("aria-hidden", "true");

          var text = document.createElement("span");
          text.textContent = pick(opt.label);

          label.appendChild(radio);
          label.appendChild(box);
          label.appendChild(text);
          opts.appendChild(label);
        });
        block.appendChild(opts);
      }

      host.appendChild(block);
      if (window.NadirVoiceUI) window.NadirVoiceUI.attach(block, q);
    });

    renderContext();
    updateRail();
  }

  function renderContext() {
    var host = document.getElementById("contextFields");
    if (!host || !state.catalog) return;
    host.innerHTML = "";

    state.catalog.context_fields.forEach(function (field) {
      var wrap = document.createElement("div");
      wrap.className = "q";

      var legend = document.createElement("label");
      legend.className = "q-legend";
      legend.setAttribute("for", "ctx_" + field.id);
      legend.textContent = pick(field.label);
      wrap.appendChild(legend);

      if (field.help) {
        var help = document.createElement("p");
        help.className = "q-help";
        help.textContent = pick(field.help);
        wrap.appendChild(help);
      }

      if (field.kind === "number") {
        var row = document.createElement("div");
        row.className = "temp-row";
        var input = document.createElement("input");
        input.type = "number";
        input.min = field.min;
        input.max = field.max;
        input.inputMode = "numeric";
        input.id = "ctx_" + field.id;
        input.style.width = "120px";
        input.value = state.context.days_since_chemo == null ? "" : state.context.days_since_chemo;
        input.addEventListener("input", function () {
          state.context.days_since_chemo = input.value === "" ? null : Number(input.value);
        });
        row.appendChild(input);
        var note = document.createElement("span");
        note.className = "muted small";
        note.textContent = pick(field.unknown_label);
        row.appendChild(note);
        wrap.appendChild(row);
      } else {
        var opts = document.createElement("div");
        opts.className = "opts";
        field.options.forEach(function (opt) {
          var label = document.createElement("label");
          label.className = "opt";
          var radio = document.createElement("input");
          radio.type = "radio";
          radio.name = field.id;
          radio.value = opt.value;
          radio.checked = (state.context.respondent || "patient") === opt.value;
          radio.addEventListener("change", function () {
            state.context.respondent = opt.value;
          });
          var box = document.createElement("span");
          box.className = "box";
          box.setAttribute("aria-hidden", "true");
          var text = document.createElement("span");
          text.textContent = pick(opt.label);
          label.appendChild(radio);
          label.appendChild(box);
          label.appendChild(text);
          opts.appendChild(label);
        });
        wrap.appendChild(opts);
      }
      host.appendChild(wrap);
    });
  }

  /* ------------------------------------------------------------------ */
  /* Decision                                                            */
  /* ------------------------------------------------------------------ */
  async function decide() {
    var missing = [];
    state.catalog.questions.forEach(function (q) {
      var v = state.answers[q.id];
      if (v === undefined) missing.push(q.id);
    });
    var errBox = document.getElementById("formError");
    if (missing.length) {
      errBox.textContent = t("required");
      errBox.hidden = false;
      var first = document.querySelector('[id^="q_' + missing[0] + '"]') || document.getElementById("tempInput");
      if (first && first.focus) first.focus();
      return;
    }
    errBox.hidden = true;

    var payload = {
      answers: {},
      context: {
        respondent: state.context.respondent || "patient",
        days_since_chemo:
          state.context.days_since_chemo === undefined ? null : state.context.days_since_chemo
      },
      lang: state.lang
    };
    state.catalog.questions.forEach(function (q) {
      payload.answers[q.id] = state.answers[q.id];
    });

    var result = null;
    if (navigator.onLine) {
      try {
        var controller = new AbortController();
        var timer = setTimeout(function () { controller.abort(); }, 4000);
        var res = await fetch("/api/triage", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
          signal: controller.signal
        });
        clearTimeout(timer);
        if (res.ok) {
          result = await res.json();
        } else {
          var detail = await res.json().catch(function () { return {}; });
          throw new Error(detail.detail || "server rejected the answers");
        }
      } catch (err) {
        result = null;
      }
    }

    if (!result) {
      result = state.engine.triage(payload.answers, payload.context, { lang: state.lang });
      result.audit_record = state.engine.auditRecord(result);
    }

    state.lastResult = result;
    appendLog(result.audit_record || state.engine.auditRecord(result));
    renderResult(result);
    show("screen-result");
  }

  function renderResult(result) {
    var card = document.getElementById("resultCard");
    var isEr = result.action === "ER_NOW";
    card.classList.toggle("er", isEr);
    card.classList.toggle("call", !isEr);

    document.getElementById("resultAction").textContent = pick(result.action_label);
    document.getElementById("resultAdvice").textContent = pick(result.primary_rule.advice);
    var ruleTitle = document.getElementById("resultRuleTitle");
    ruleTitle.innerHTML = "";
    var idSpan = document.createElement("bdi");
    idSpan.textContent = result.primary_rule.id;
    ruleTitle.appendChild(document.createTextNode(t("ruleNo") + " "));
    ruleTitle.appendChild(idSpan);
    ruleTitle.appendChild(document.createTextNode(" - " + pick(result.primary_rule.title)));
    document.getElementById("resultRationale").textContent = pick(result.primary_rule.rationale);

    var src = result.primary_rule.source;
    document.getElementById("resultSource").textContent = src.citation;
    document.getElementById("resultLocator").textContent = src.locator;
    var link = document.getElementById("resultSourceLink");
    link.href = src.url;
    link.textContent = src.url;

    var alsoBox = document.getElementById("alsoBox");
    var alsoList = document.getElementById("alsoList");
    var others = result.matched_rules.filter(function (r) { return r.id !== result.primary_rule.id; });
    alsoList.innerHTML = "";
    if (others.length) {
      others.forEach(function (r) {
        var li = document.createElement("li");
        var bdi = document.createElement("bdi");
        bdi.textContent = r.id;
        li.appendChild(bdi);
        li.appendChild(document.createTextNode(" - " + pick(r.title) + ": " + pick(r.action === "ER_NOW" ? state.catalog.action_short.ER_NOW : state.catalog.action_short.CONTACT_TODAY)));
        alsoList.appendChild(li);
      });
      alsoBox.hidden = false;
    } else {
      alsoBox.hidden = true;
    }

    var review = document.getElementById("reviewFlag");
    if (result.primary_rule.needs_clinical_review && result.primary_rule.review_note && pick(result.primary_rule.review_note)) {
      review.textContent = t("reviewFlag") + pick(result.primary_rule.review_note);
      review.hidden = false;
    } else {
      review.hidden = true;
    }

    document.getElementById("resultDisclaimer").textContent = pick(result.disclaimer);
    buildPrintSheet(result);

    document.getElementById("resultMeta").textContent =
      (result.source === "offline" ? t("offlineResult") : t("onlineResult")) +
      " · " + t("version") + " " + result.rules_version +
      " · " + fmtDate(result.evaluated_at);
  }

  /* ------------------------------------------------------------------ */
  /* Audit log (local only)                                              */
  /* ------------------------------------------------------------------ */
  function readLog() {
    try {
      return JSON.parse(localStorage.getItem(LOG_KEY) || "[]");
    } catch (e) {
      return [];
    }
  }

  function appendLog(record) {
    var log = readLog();
    log.unshift(record);
    localStorage.setItem(LOG_KEY, JSON.stringify(log.slice(0, LOG_LIMIT)));
  }

  function answerText(q, value) {
    if (value === null || value === undefined || value === "") {
      return q.kind === "temperature" ? pick(q.unknown_label) : "-";
    }
    if (q.kind === "temperature") return iso(value + "\u00A0°C");
    var opt = (q.options || []).filter(function (o) { return o.value === value; })[0];
    return opt ? pick(opt.label) : String(value);
  }

  function renderLog() {
    var host = document.getElementById("logList");
    if (!host || !state.catalog) return;
    var log = readLog();
    host.innerHTML = "";
    if (!log.length) {
      var p = document.createElement("p");
      p.className = "muted";
      p.textContent = t("emptyLog");
      host.appendChild(p);
      return;
    }
    log.forEach(function (entry) {
      var div = document.createElement("article");
      div.className = "log-item";

      var row1 = document.createElement("div");
      row1.className = "row1";
      var tag = document.createElement("span");
      tag.className = "tag " + (entry.action === "ER_NOW" ? "er" : "call");
      tag.textContent = pick(state.catalog.action_short[entry.action]);
      var when = document.createElement("bdi");
      when.className = "muted small";
      when.textContent = fmtDate(entry.ts);
      row1.appendChild(tag);
      row1.appendChild(when);
      div.appendChild(row1);

      var dl = document.createElement("dl");
      function addRow(k, v) {
        var dt = document.createElement("dt");
        dt.textContent = k;
        var dd = document.createElement("dd");
        if (typeof v === "string" && /[0-9]/.test(v) && /[A-Za-z°_]/.test(v)) {
          var bdi = document.createElement("bdi");
          bdi.textContent = v;
          dd.appendChild(bdi);
        } else {
          dd.textContent = v;
        }
        dl.appendChild(dt);
        dl.appendChild(dd);
      }
      addRow(t("ruleNo"), iso(entry.primary_rule + (entry.matched_rules.length > 1 ? " (+" + (entry.matched_rules.length - 1) + ")" : "")));
      state.catalog.questions.forEach(function (q) {
        addRow(pick(q.label), answerText(q, entry.answers[q.id]));
      });
      div.appendChild(dl);
      host.appendChild(div);
    });
  }

  function exportLog() {
    var log = readLog();
    var blob = new Blob([JSON.stringify(log, null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = "nadir-decisions-" + new Date().toISOString().slice(0, 10) + ".json";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  /* ------------------------------------------------------------------ */
  /* Rules screen                                                        */
  /* ------------------------------------------------------------------ */
  function renderRules() {
    var host = document.getElementById("rulesList");
    if (!host || !state.catalog) return;
    document.getElementById("rulesMeta").textContent =
      t("version") + " " + state.catalog.rules_version + " · " + state.catalog.rules.length + " rules";
    host.innerHTML = "";
    state.catalog.rules.forEach(function (r) {
      var div = document.createElement("article");
      div.className = "rule-item";
      var h = document.createElement("h3");
      h.textContent = r.id + " - " + pick(r.title);
      div.appendChild(h);
      var p = document.createElement("p");
      p.textContent = pick(r.rationale);
      div.appendChild(p);
      var s = document.createElement("p");
      s.className = "src";
      s.textContent = r.source.citation + " " + r.source.locator;
      div.appendChild(s);
      if (r.needs_clinical_review) {
        var flag = document.createElement("span");
        flag.className = "flag";
        flag.textContent = t("reviewBadge");
        div.appendChild(flag);
      }
      host.appendChild(div);
    });
  }

  /* ------------------------------------------------------------------ */
  /* Printable one-pager                                                 */
  /* ------------------------------------------------------------------ */
  function buildPrintSheet(result) {
    var sheet = document.getElementById("printSheet");
    sheet.innerHTML = "";

    var h1 = document.createElement("h1");
    h1.textContent = "Nadir - " + t("printTitle");
    sheet.appendChild(h1);

    var sub = document.createElement("p");
    sub.textContent = t("printSub");
    sheet.appendChild(sub);

    var band = document.createElement("div");
    band.className = "band";
    var bandLabel = document.createElement("p");
    bandLabel.style.margin = "0";
    bandLabel.style.fontSize = "9pt";
    bandLabel.style.textTransform = "uppercase";
    bandLabel.textContent = t("printAction");
    var bandH = document.createElement("h2");
    bandH.textContent = pick(result.action_label);
    band.appendChild(bandLabel);
    band.appendChild(bandH);
    sheet.appendChild(band);

    var when = document.createElement("p");
    when.style.margin = "0";
    when.textContent = t("printName") + ": ______________________    " + t("printWhen") + ": " + fmtDate(result.evaluated_at);
    sheet.appendChild(when);

    var why = document.createElement("div");
    why.className = "why";
    var whyH = document.createElement("strong");
    whyH.textContent = iso(t("printReason") + ": " + result.primary_rule.id + " - " + pick(result.primary_rule.title));
    why.appendChild(whyH);
    var whyP = document.createElement("p");
    whyP.textContent = pick(result.primary_rule.rationale);
    why.appendChild(whyP);
    var whySrc = document.createElement("p");
    whySrc.style.fontSize = "9pt";
    whySrc.textContent = iso(result.primary_rule.source.citation + " " + result.primary_rule.source.locator);
    why.appendChild(whySrc);
    sheet.appendChild(why);

    var others = result.matched_rules.filter(function (r) { return r.id !== result.primary_rule.id; });
    if (others.length) {
      var also = document.createElement("p");
      also.style.fontSize = "9.5pt";
      also.textContent = t("printAlso") + ": " + others.map(function (r) {
        return r.id + " (" + pick(r.title) + ")";
      }).join("; ");
      sheet.appendChild(also);
    }

    var dl = document.createElement("dl");
    dl.className = "grid";
    state.catalog.questions.forEach(function (q) {
      var dt = document.createElement("dt");
      dt.textContent = pick(q.label);
      var dd = document.createElement("dd");
      dd.textContent = answerText(q, result.answers[q.id]);
      dl.appendChild(dt);
      dl.appendChild(dd);
    });
    if (result.context && result.context.days_since_chemo !== null && result.context.days_since_chemo !== undefined) {
      var dt2 = document.createElement("dt");
      dt2.textContent = pick(state.catalog.context_fields[0].label);
      var dd2 = document.createElement("dd");
      dd2.textContent = String(result.context.days_since_chemo);
      dl.appendChild(dt2);
      dl.appendChild(dd2);
    }
    sheet.appendChild(dl);

    var lines = document.createElement("div");
    lines.className = "lines";
    var linesLabel = document.createElement("strong");
    linesLabel.textContent = t("printSigns");
    lines.appendChild(linesLabel);
    for (var i = 0; i < 3; i++) {
      var line = document.createElement("div");
      line.className = "line";
      lines.appendChild(line);
    }
    sheet.appendChild(lines);

    var fine = document.createElement("p");
    fine.className = "fine";
    fine.textContent = t("printFine");
    sheet.appendChild(fine);
  }

  function printSummary() {
    if (!state.lastResult) return;
    buildPrintSheet(state.lastResult);
    window.print();
  }

  /* ------------------------------------------------------------------ */
  /* Wiring                                                              */
  /* ------------------------------------------------------------------ */
  function bind() {
    document.getElementById("modeToggle").addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-mode") === "phone" ? "desktop" : "phone";
      applyMode(next);
      try { localStorage.setItem(MODE_KEY, next); } catch (err) {}
    });

    document.getElementById("triageForm").addEventListener("change", updateRail);

    document.getElementById("langToggle").addEventListener("click", function () {
      state.lang = state.lang === "ar" ? "en" : "ar";
      localStorage.setItem(LANG_KEY, state.lang);
      applyLang();
    });

    document.getElementById("startBtn").addEventListener("click", function () {
      renderQuestions();
      show("screen-form");
    });
    document.getElementById("backBtn").addEventListener("click", function () { show("screen-start"); });
    document.getElementById("navLog").addEventListener("click", function () { renderLog(); show("screen-log"); });
    document.getElementById("logBtn").addEventListener("click", function () { renderLog(); show("screen-log"); });
    document.getElementById("navRules").addEventListener("click", function () { renderRules(); show("screen-rules"); });
    document.getElementById("rulesBack").addEventListener("click", function () { show("screen-start"); });
    document.getElementById("logBack").addEventListener("click", function () { show("screen-start"); });
    document.getElementById("againBtn").addEventListener("click", function () {
      state.answers = {};
      state.lastResult = null;
      renderQuestions();
      show("screen-form");
    });
    document.getElementById("printBtn").addEventListener("click", printSummary);
    document.getElementById("exportBtn").addEventListener("click", exportLog);
    document.getElementById("clearBtn").addEventListener("click", function () {
      if (window.confirm(t("clearConfirm"))) {
        localStorage.removeItem(LOG_KEY);
        renderLog();
      }
    });

    document.getElementById("triageForm").addEventListener("submit", function (event) {
      event.preventDefault();
      decide();
    });

    window.addEventListener("online", function () { state.offline = false; });
    window.addEventListener("offline", function () { state.offline = true; });
  }

  async function boot() {
    try {
      await loadCatalog();
    } catch (err) {
      document.getElementById("startLede").textContent =
        "Could not load the rule set. Reconnect once so the app can cache it.";
      return;
    }
    window.NadirApp = {
      show: show,
      state: state,
      t: t,
      pick: pick,
      fmtDate: fmtDate,
      buildPrintSheet: buildPrintSheet,
      answerText: answerText,
      iso: iso,
      applyMode: applyMode,
      updateRail: updateRail
    };
    applyMode(storedMode());
    applyLang();
    bind();
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(function () {});
    }
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
