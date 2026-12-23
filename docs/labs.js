/* Lab report explainer screen.
 *
 * Sends the file to /api/labs/parse (OCR + deterministic parser) or the pasted
 * text to /api/labs/text, then renders values, the report's own ranges, an
 * inside/outside badge, unread lines, and questions to ask the team.
 */
(function () {
  "use strict";

  var TEXT = {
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
    labsPastePlaceholder: { en: "Haemoglobin 9.8 g/dL 12.0 - 15.0", ar: "الهيموغلوبين 9.8 g/dL 12.0 - 15.0" },
    labsPasteBtn: { en: "Explain this text", ar: "اشرح هذا النص" },
    labsResultTitle: { en: "What your report says", ar: "ما يقوله تقريرك" },
    labsUnreadTitle: { en: "Not read confidently", ar: "لم تُقرأ بثقة" },
    labsUnreadHint: { en: "Nadir does not guess. Check these lines with your team.", ar: "لا يخمّن نذير. راجع هذه الأسطر مع فريقك." },
    labsQuestionsTitle: { en: "Questions to ask your oncology team", ar: "أسئلة تسألها لفريق الأورام" },
    labsPrint: { en: "Print this explanation", ar: "اطبع هذا الشرح" },
    again: { en: "Start again", ar: "ابدأ من جديد" },
    inside: { en: "inside the range on your report", ar: "داخل المجال في تقريرك" },
    below: { en: "below the range on your report", ar: "أقل من المجال في تقريرك" },
    above: { en: "above the range on your report", ar: "أعلى من المجال في تقريرك" },
    none: { en: "no range printed for this value", ar: "لا يوجد مجال مطبوع لهذه القيمة" },
    range: { en: "Range on the report", ar: "المجال في التقرير" },
    value: { en: "Value", ar: "القيمة" },
    reading: { en: "Reading the file...", ar: "أقرأ الملف..." },
    failed: { en: "Could not read this file. Try a clearer photo, or paste the text.", ar: "لم أستطع قراءة هذا الملف. جرّب صورة أوضح أو الصق النص." },
    empty: { en: "No lab values were recognised in this file.", ar: "لم يُتعرَّف على أي قيم تحاليل في هذا الملف." },
    lowYield: {
      en: "Nadir could not read this report reliably. Take the photo again straight on in good light, or paste the text of the report.",
      ar: "لم يستطع نذير قراءة هذا التقرير بثقة. أعد تصويره مستقيمًا وفي إضاءة جيدة، أو الصق نص التقرير."
    },
    countsLine: { en: "{read} values read, {outside} outside the printed range, {unread} not read.", ar: "{read} قيمة مقروءة، {outside} خارج المجال المطبوع، {unread} لم تُقرأ." },
    printTitle: { en: "Lab report explained - patient summary", ar: "شرح تقرير التحاليل - ملخص المريض" },
    printSub: { en: "Generated from the patient's own report. Nadir repeats values and ranges; it does not interpret them.", ar: "أُنشئ من تقرير المريض نفسه. يكرر نذير القيم والمجالات ولا يفسّرها." },
    printQuestions: { en: "Questions for the oncology team", ar: "أسئلة لفريق الأورم" }
  };

  function iso(text) {
    return window.NadirApp && window.NadirApp.iso ? window.NadirApp.iso(text) : String(text);
  }

  function t(key) {
    var e = TEXT[key];
    if (!e) return key;
    return iso(window.NadirApp.state.lang === "ar" ? e.ar : e.en);
  }

  // Turn an isolated numeric run into a nowrap span so a printed range never
  // breaks across two lines ("(12.0 - 15.0" / "g/dL)"). The isolate marks stay,
  // so the digits keep their order; the span only stops the line break.
  function rich(text) {
    var frag = document.createDocumentFragment();
    var parts = String(text).split(/(\u2066[^\u2069]*\u2069)/);
    parts.forEach(function (part) {
      if (!part) return;
      if (part.charAt(0) === "\u2066") {
        // A short run is a value or a printed range: keep it on one line. A long
        // run is a whole sentence that happens to contain digits; it still needs
        // the isolate for ordering, but it must be allowed to wrap.
        var node;
        if (part.trim().length <= 24) {
          node = document.createElement("span");
          node.className = "ltr-run";
        } else {
          node = document.createElement("bdi");
        }
        node.textContent = part;
        frag.appendChild(node);
      } else {
        frag.appendChild(document.createTextNode(part));
      }
    });
    return frag;
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  var lastResult = null;

  function render(result) {
    if (result.items.length < 2 && result.unread.length === 0) {
      error(t("lowYield"));
      return;
    }
    lastResult = result;
    var app = window.NadirApp;
    var isAr = app.state.lang === "ar";

    var counts = result.counts;
    document.getElementById("labsCounts").textContent = t("countsLine")
      .replace("{read}", counts.read)
      .replace("{outside}", counts.outside_range)
      .replace("{unread}", counts.unread);

    var host = document.getElementById("labsItems");
    host.innerHTML = "";
    result.items.forEach(function (item) {
      var card = el("article", "lab-item");
      var head = el("div", "lab-head");
      head.appendChild(el("span", "lab-name", isAr ? item.label.ar : item.label.en));
      var badge = el("span", "lab-badge " + item.position,
        t(item.position === "none" ? "none" : item.position));
      head.appendChild(badge);
      card.appendChild(head);

      var numbers = el("p", "lab-numbers");
      numbers.appendChild(el("bdi", null, iso(item.value + (item.unit ? " " + item.unit : ""))));
      card.appendChild(numbers);

      if (item.range_text) {
        var range = el("p", "lab-range");
        range.appendChild(document.createTextNode(t("range") + ": "));
        var rng = el("bdi", null, iso(item.range_text + (item.unit ? " " + item.unit : "")));
        range.appendChild(rng);
        card.appendChild(range);
      }

      var explain = el("p", "lab-explain");
      explain.appendChild(rich(iso(item.explanation[isAr ? "ar" : "en"])));
      card.appendChild(explain);
      host.appendChild(card);
    });

    var unreadBox = document.getElementById("labsUnreadBox");
    var unreadList = document.getElementById("labsUnread");
    unreadList.innerHTML = "";
    if (result.unread.length) {
      result.unread.forEach(function (row) {
        var li = el("li", null, iso(row.explanation[isAr ? "ar" : "en"]));
        unreadList.appendChild(li);
      });
      unreadBox.hidden = false;
    } else {
      unreadBox.hidden = true;
    }

    var qList = document.getElementById("labsQuestions");
    qList.innerHTML = "";
    result.questions.forEach(function (q) {
      var li = document.createElement("li");
      li.appendChild(rich(iso(q[isAr ? "ar" : "en"])));
      qList.appendChild(li);
    });

    document.getElementById("labsDisclaimer").textContent =
      iso(result.disclaimer[isAr ? "ar" : "en"] + " " + app.state.catalog.prototype_notice[isAr ? "ar" : "en"]);

    app.show("screen-labs-result");
  }

  function error(message) {
    var box = document.getElementById("labsError");
    box.textContent = message;
    box.hidden = false;
  }

  async function sendFile(file) {
    var box = document.getElementById("labsError");
    box.hidden = true;
    box.textContent = t("reading");
    box.hidden = false;
    var reader = new FileReader();
    reader.onload = async function () {
      try {
        var res = await fetch("./no-api/labs/parse", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            filename: file.name,
            data_base64: reader.result,
            lang: window.NadirApp.state.lang
          })
        });
        if (!res.ok) {
          var detail = await res.json().catch(function () { return {}; });
          box.textContent = (detail.hint || t("failed"));
          return;
        }
        box.hidden = true;
        render(await res.json());
      } catch (err) {
        box.textContent = t("failed");
      }
    };
    reader.readAsDataURL(file);
  }

  async function sendText(text) {
    var box = document.getElementById("labsError");
    if (!text.trim()) return;
    box.hidden = true;
    try {
      var res = await fetch("./no-api/labs/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text, lang: window.NadirApp.state.lang })
      });
      if (!res.ok) {
        box.textContent = t("failed");
        box.hidden = false;
        return;
      }
      var data = await res.json();
      if (!data.items.length && !data.unread.length) {
        box.textContent = t("empty");
        box.hidden = false;
        return;
      }
      render(data);
    } catch (err) {
      box.textContent = t("failed");
      box.hidden = false;
    }
  }

  function buildPrint(result) {
    var isAr = window.NadirApp.state.lang === "ar";
    var sheet = document.getElementById("printSheet");
    sheet.innerHTML = "";
    var h1 = el("h1", null, "Nadir - " + t("printTitle"));
    sheet.appendChild(h1);
    sheet.appendChild(el("p", null, t("printSub")));
    var when = el("p", null, window.NadirApp.fmtDate(new Date().toISOString()));
    when.style.fontSize = "9pt";
    sheet.appendChild(when);

    var table = el("div", "print-labs");
    result.items.forEach(function (item) {
      var row = el("div", "print-lab-row");
      row.appendChild(el("strong", null, isAr ? item.label.ar : item.label.en));
      row.appendChild(el("span", null, iso(item.value + (item.unit ? " " + item.unit : ""))));
      row.appendChild(el("span", null, iso(item.range_text ? t("range") + ": " + item.range_text : "-")));
      row.appendChild(el("span", "print-pos", t(item.position === "none" ? "none" : item.position)));
      table.appendChild(row);
    });
    sheet.appendChild(table);

    if (result.unread.length) {
      sheet.appendChild(el("p", "print-unread", t("labsUnreadTitle") + ": " +
        result.unread.map(function (u) { return u.raw; }).join(" | ")));
    }

    var qh = el("p", null, t("printQuestions"));
    qh.style.fontWeight = "700";
    sheet.appendChild(qh);
    var ol = el("ol", null);
    result.questions.forEach(function (q) { ol.appendChild(el("li", null, q[isAr ? "ar" : "en"])); });
    sheet.appendChild(ol);

    sheet.appendChild(el("p", "fine", result.disclaimer[isAr ? "ar" : "en"] + " " +
      window.NadirApp.state.catalog.prototype_notice[isAr ? "ar" : "en"]));
  }

  function bind() {
    document.getElementById("labsBtn").addEventListener("click", function () {
      window.NadirApp.show("screen-labs");
    });
    document.getElementById("labsBack").addEventListener("click", function () {
      window.NadirApp.show("screen-start");
    });
    document.getElementById("labsFile").addEventListener("change", function (event) {
      var file = event.target.files && event.target.files[0];
      if (!file) return;
      if (file.type.indexOf("image") === 0) {
        var preview = document.getElementById("labsPreview");
        preview.src = URL.createObjectURL(file);
        preview.hidden = false;
      }
      sendFile(file);
    });
    document.getElementById("labsTextBtn").addEventListener("click", function () {
      sendText(document.getElementById("labsText").value);
    });
    document.getElementById("labsAgainBtn").addEventListener("click", function () {
      window.NadirApp.show("screen-labs");
    });
    document.getElementById("labsPrintBtn").addEventListener("click", function () {
      if (!lastResult) return;
      buildPrint(lastResult);
      window.print();
    });
    window.addEventListener("nadir:lang", function () {
      if (lastResult && document.getElementById("screen-labs-result").classList.contains("active")) {
        render(lastResult);
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bind);
  } else {
    bind();
  }
})();
