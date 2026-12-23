/* Clinician review screen: read the rule, record accept / edit / reject. */
(function () {
  "use strict";

  var T = {
    accept: { en: "Accept", ar: "قبول" },
    edit: { en: "Edit", ar: "تعديل" },
    reject: { en: "Reject", ar: "رفض" },
    note: { en: "Note (required for edit and reject)", ar: "ملاحظة (مطلوبة للتعديل والرفض)" },
    save: { en: "Save decision", ar: "احفظ القرار" },
    saved: { en: "Saved", ar: "تم الحفظ" },
    pending: { en: "Pending review", ar: "بانتظار المراجعة" },
    flagged: { en: "Needs clinical review", ar: "تحتاج مراجعة سريرية" },
    reviewerRequired: { en: "Add your name first.", ar: "أضف اسمك أولًا." },
    noteRequired: { en: "A note is required for edit or reject.", ar: "الملاحظة مطلوبة للتعديل أو الرفض." },
    failed: { en: "Could not save that decision.", ar: "لم أستطع حفظ القرار." },
    summary: { en: "{a} accepted, {e} edits, {r} rejected, {p} pending of {t}. {f} rules are flagged for clinical review.", ar: "{a} مقبولة، {e} تعديلات، {r} مرفوضة، {p} بانتظار المراجعة من أصل {t}. {f} قاعدة مُعلَّمة للمراجعة السريرية." },
    stale: { en: "Reviewed against an older rule set; needs re-review.", ar: "رُوجعت على إصدار قديم من القواعد؛ تحتاج مراجعة جديدة." }
  };

  function iso(text) {
    return window.NadirApp && window.NadirApp.iso ? window.NadirApp.iso(text) : String(text);
  }

  function t(key) {
    var e = T[key];
    return iso(e ? (window.NadirApp.state.lang === "ar" ? e.ar : e.en) : key);
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }

  var NAME_KEY = "nadir.reviewer";

  async function load() {
    var res = await fetch("./no-api/review");
    if (!res.ok) throw new Error("review load failed");
    return res.json();
  }

  function renderSummary(summary) {
    var c = summary.counts;
    document.getElementById("reviewSummary").textContent = t("summary")
      .replace("{a}", c.accept).replace("{e}", c.edit).replace("{r}", c.reject)
      .replace("{p}", c.pending).replace("{t}", summary.total_rules)
      .replace("{f}", summary.flagged_for_review);
  }

  var state = { data: null, catalog: null, selected: null };

  function renderDetail(rule, decision, stale) {
    var card = el("article", "rule-item review-item");
    var head = el("div", "review-head");
    head.appendChild(el("h3", null, rule.id + " - " + rule.title[window.NadirApp.state.lang === "ar" ? "ar" : "en"]));
    var status = el("span", "review-status " + (decision ? decision.status : "pending"),
      decision ? t(decision.status) : t("pending"));
    head.appendChild(status);
    card.appendChild(head);

    card.appendChild(el("p", null, rule.rationale[window.NadirApp.state.lang === "ar" ? "ar" : "en"]));
    card.appendChild(el("p", "src", iso(rule.source.citation + " " + rule.source.locator)));
    if (rule.needs_clinical_review) {
      card.appendChild(el("span", "flag", t("flagged")));
      if (rule.review_note && rule.review_note.en) {
        card.appendChild(el("p", "review-note", iso(rule.review_note[window.NadirApp.state.lang === "ar" ? "ar" : "en"] || rule.review_note.en)));
      }
    }
    if (decision && decision.note) {
      card.appendChild(el("p", "review-note", iso("“" + decision.note + "” - " + decision.reviewer + ", " + decision.updated_at)));
    }
    if (stale) card.appendChild(el("p", "review-stale", t("stale")));

    var form = el("div", "review-form");
    var note = el("input", "review-note-input");
    note.type = "text";
    note.placeholder = t("note");
    form.appendChild(note);

    ["accept", "edit", "reject"].forEach(function (status) {
      var btn = el("button", "ghost review-btn " + status, t(status));
      btn.type = "button";
      btn.addEventListener("click", async function () {
        var reviewer = document.getElementById("reviewerName").value.trim();
        if (!reviewer) {
          alert(t("reviewerRequired"));
          return;
        }
        if (status !== "accept" && !note.value.trim()) {
          alert(t("noteRequired"));
          return;
        }
        btn.disabled = true;
        try {
          var res = await fetch("./no-api/review", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ rule_id: rule.id, status: status, reviewer: reviewer, note: note.value.trim() })
          });
          if (!res.ok) throw new Error("save failed");
          var data = await res.json();
          renderSummary(data.summary);
          await refresh();
        } catch (err) {
          alert(t("failed"));
        } finally {
          btn.disabled = false;
        }
      });
      form.appendChild(btn);
    });

    card.appendChild(form);
    return card;
  }

  function renderListItem(rule, decision, stale) {
    var row = el("article", "rule-item");
    row.setAttribute("role", "listitem");
    row.dataset.ruleId = rule.id;
    if (rule.id === state.selected) row.classList.add("selected");
    var head = el("div", "review-head");
    head.appendChild(el("h3", null, rule.id + " - " + rule.title[window.NadirApp.state.lang === "ar" ? "ar" : "en"]));
    head.appendChild(el("span", "review-status " + (decision ? decision.status : "pending"),
      decision ? t(decision.status) : t("pending")));
    row.appendChild(head);
    if (stale) row.appendChild(el("p", "review-stale", t("stale")));
    row.addEventListener("click", function () { select(rule.id); });
    return row;
  }

  function select(ruleId) {
    state.selected = ruleId;
    var catalog = state.catalog;
    var data = state.data;
    document.querySelectorAll("#reviewList .rule-item").forEach(function (row) {
      row.classList.toggle("selected", row.dataset.ruleId === ruleId);
    });
    var host = document.getElementById("reviewDetail");
    host.innerHTML = "";
    var rule = catalog.rules.filter(function (r) { return r.id === ruleId; })[0];
    if (!rule) {
      host.appendChild(el("p", "empty", t("pending")));
      return;
    }
    var decision = data.decisions[rule.id];
    var stale = decision && decision.rules_version !== catalog.rules_version;
    host.appendChild(renderDetail(rule, decision, stale));
  }

  async function refresh() {
    var data = await load();
    renderSummary(data.summary);
    var catalog = window.NadirApp.state.catalog;
    state.data = data;
    state.catalog = catalog;
    var host = document.getElementById("reviewList");
    host.innerHTML = "";
    catalog.rules.forEach(function (rule) {
      var decision = data.decisions[rule.id];
      var stale = decision && decision.rules_version !== catalog.rules_version;
      host.appendChild(renderListItem(rule, decision, stale));
    });
    var known = catalog.rules.some(function (r) { return r.id === state.selected; });
    select(known ? state.selected : (catalog.rules[0] && catalog.rules[0].id));
  }

  async function open() {
    window.NadirApp.show("screen-review");
    try {
      await refresh();
    } catch (err) {
      document.getElementById("reviewList").textContent = t("failed");
    }
  }

  function bind() {
    document.getElementById("navReview").addEventListener("click", open);
    document.getElementById("reviewBack").addEventListener("click", function () {
      window.NadirApp.show("screen-rules");
    });
    var nameInput = document.getElementById("reviewerName");
    nameInput.value = localStorage.getItem(NAME_KEY) || "";
    nameInput.addEventListener("input", function () {
      localStorage.setItem(NAME_KEY, nameInput.value);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bind);
  } else {
    bind();
  }
})();
