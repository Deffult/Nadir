/* Voice answers for the symptom check, with a mandatory confirmation step. */
(function () {
  "use strict";

  var VOICE_TEXT = {
    answer: { en: "Answer by voice", ar: "أجب بالصوت" },
    listening: { en: "Listening...", ar: "أستمع..." },
    heard: { en: "I heard", ar: "سمعت" },
    isRight: { en: "Is that right?", ar: "هل هذا صحيح؟" },
    yes: { en: "Yes, use this", ar: "نعم، استخدمها" },
    retry: { en: "Say it again", ar: "أعد القول" },
    type: { en: "Type it instead", ar: "سأكتب بدلًا من ذلك" },
    unsupported: { en: "Voice is not available in this browser. Type your answer.", ar: "الصوت غير متاح في هذا المتصفح. اكتب إجابتك." },
    failed: { en: "I did not catch that. Try again or type it.", ar: "لم أسمع ذلك بوضوح. أعد المحاولة أو اكتبها." },
    notUnderstood: { en: "I heard you but could not match it to an answer. Please choose below.", ar: "سمعتك لكن لم أستطع مطابقتها بإجابة. اختر من الأسفل." }
  };

  function lang() {
    return (window.NadirApp && window.NadirApp.state && window.NadirApp.state.lang) || "en";
  }

  function t(key) {
    var entry = VOICE_TEXT[key];
    return entry ? (lang() === "ar" ? entry.ar : entry.en) : key;
  }

  function optionLabel(q, value) {
    if (q.kind === "temperature") return value + " °C";
    var opt = (q.options || []).filter(function (o) { return o.value === value; })[0];
    return opt ? window.NadirApp.pick(opt.label) : String(value);
  }

  function apply(q, value) {
    var app = window.NadirApp;
    app.state.answers[q.id] = value;
    if (q.kind === "temperature") {
      var input = document.getElementById("tempInput");
      if (input) input.value = value;
      var unknown = document.getElementById("tempUnknown");
      if (unknown) unknown.checked = false;
      app.state.answers.touched_temp = true;
      return;
    }
    var radio = document.getElementById("q_" + q.id + "_" + value);
    if (radio) {
      radio.checked = true;
      radio.dispatchEvent(new Event("change", { bubbles: true }));
    }
  }

  function attach(block, q) {
    var voice = window.NadirVoice.create({});
    if (!voice.supported) return;

    var bar = document.createElement("div");
    bar.className = "voice-bar";

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "voice-btn";
    btn.innerHTML = '<span aria-hidden="true">🎙</span> <span>' + t("answer") + "</span>";
    bar.appendChild(btn);
    block.appendChild(bar);

    var panel = null;

    function clearPanel() {
      if (panel && panel.parentNode) panel.parentNode.removeChild(panel);
      panel = null;
    }

    function start() {
      clearPanel();
      btn.disabled = true;
      btn.querySelector("span:last-child").textContent = t("listening");
      voice.listen(window.NadirApp.state.lang === "ar" ? "ar-EG" : "en-US", function (result) {
        btn.disabled = false;
        btn.querySelector("span:last-child").textContent = t("answer");
        var heard = result.heard;
        var match = null;
        for (var i = 0; i < result.alternatives.length && !match; i++) {
          match = voice.match(q.id, result.alternatives[i]);
          if (match) heard = result.alternatives[i];
        }
        showConfirm(heard, match);
      }, function (err) {
        btn.disabled = false;
        btn.querySelector("span:last-child").textContent = t("answer");
        showConfirm("", null, err === "unsupported" ? "unsupported" : "failed");
      });
    }

    function showConfirm(heard, match, kind) {
      clearPanel();
      panel = document.createElement("div");
      panel.className = "voice-panel";

      var line = document.createElement("p");
      line.className = "voice-heard";
      if (kind) {
        line.textContent = kind === "unsupported" ? t("unsupported") : t("failed");
      } else if (!match) {
        line.textContent = t("notUnderstood") + ' ("' + heard + '")';
      } else {
        line.textContent = t("heard") + ': "' + heard + '" → ' + optionLabel(q, match.value) + ". " + t("isRight");
      }
      panel.appendChild(line);

      var row = document.createElement("div");
      row.className = "voice-actions";

      if (match) {
        var yes = document.createElement("button");
        yes.type = "button";
        yes.className = "primary small-btn";
        yes.textContent = t("yes");
        yes.addEventListener("click", function () {
          apply(q, match.value);
          clearPanel();
        });
        row.appendChild(yes);
      }

      var retry = document.createElement("button");
      retry.type = "button";
      retry.className = "ghost";
      retry.textContent = t("retry");
      retry.addEventListener("click", start);
      row.appendChild(retry);

      var typeBtn = document.createElement("button");
      typeBtn.type = "button";
      typeBtn.className = "ghost";
      typeBtn.textContent = t("type");
      typeBtn.addEventListener("click", clearPanel);
      row.appendChild(typeBtn);

      panel.appendChild(row);
      bar.parentNode.insertBefore(panel, bar.nextSibling);
    }

    btn.addEventListener("click", start);
  }

  // Test hook: render the confirmation panel for a given transcript without a
  // microphone. Used by the screenshot suite; never called in normal use.
  function simulate(qid, transcript) {
    var voice = window.NadirVoice.create({});
    var match = voice.match(qid, transcript);
    var blocks = document.querySelectorAll("#questions fieldset");
    for (var i = 0; i < blocks.length; i++) {
      if (blocks[i].querySelector('[id^="q_' + qid + '_"]') || (qid === "temp_c" && blocks[i].querySelector("#tempInput"))) {
        var fake = { id: qid, kind: qid === "temp_c" ? "temperature" : "choice", options: (window.NadirApp.state.catalog.questions.filter(function (q) { return q.id === qid; })[0] || {}).options };
        var bar = blocks[i].querySelector(".voice-bar");
        var panel = document.createElement("div");
        panel.className = "voice-panel";
        var line = document.createElement("p");
        line.className = "voice-heard";
        var label = match ? (fake.kind === "temperature" ? match.value + " °C" : (fake.options.filter(function (o) { return o.value === match.value; })[0] || {label:{en:match.value}}).label[window.NadirApp.state.lang === "ar" ? "ar" : "en"]) : "";
        line.textContent = match
          ? t("heard") + ': "' + transcript + '" → ' + label + ". " + t("isRight")
          : t("notUnderstood") + ' ("' + transcript + '")';
        panel.appendChild(line);
        var row = document.createElement("div");
        row.className = "voice-actions";
        if (match) {
          var yes = document.createElement("button");
          yes.type = "button"; yes.className = "primary small-btn"; yes.textContent = t("yes");
          yes.addEventListener("click", function () { apply(fake, match.value); panel.remove(); });
          row.appendChild(yes);
        }
        var retry = document.createElement("button");
        retry.type = "button"; retry.className = "ghost"; retry.textContent = t("retry");
        row.appendChild(retry);
        var typeBtn = document.createElement("button");
        typeBtn.type = "button"; typeBtn.className = "ghost"; typeBtn.textContent = t("type");
        row.appendChild(typeBtn);
        panel.appendChild(row);
        bar.parentNode.insertBefore(panel, bar.nextSibling);
        return true;
      }
    }
    return false;
  }

  window.NadirVoiceUI = { attach: attach, apply: apply, simulate: simulate };
})();
