/* Nadir offline rule engine.
 *
 * This is a line-for-line mirror of engine/evaluator.py over the same JSON rule
 * data. It exists so the app still works with no signal: the rule table is
 * cached by the service worker and interpreted here.
 *
 * tests/test_js_parity.py replays every clinical case through this file and
 * compares the result with the Python engine, so the two cannot drift silently.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.NadirEngine = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var ACTIONS = ["ER_NOW", "CONTACT_TODAY"];
  var SEVERITY = { ER_NOW: 3, CONTACT_TODAY: 2 };

  function AnswerError(message) {
    this.name = "AnswerError";
    this.message = message;
  }
  AnswerError.prototype = Object.create(Error.prototype);

  function cmp(op, left, right) {
    switch (op) {
      case "gte": return left !== null && left !== undefined && left >= right;
      case "gt": return left !== null && left !== undefined && left > right;
      case "lte": return left !== null && left !== undefined && left <= right;
      case "lt": return left !== null && left !== undefined && left < right;
      case "eq": return left === right;
      case "in": return Array.isArray(right) && right.indexOf(left) !== -1;
      case "is_null": return left === null || left === undefined;
      case "not_null": return !(left === null || left === undefined);
      default: throw new Error("unknown operator: " + op);
    }
  }

  function create(catalog) {
    var questions = catalog.questions;
    var contextFields = catalog.context_fields;
    var allowed = catalog.allowed;
    var rules = catalog.rules.slice().sort(function (a, b) { return a.order - b.order; });
    var defaults = { respondent: "patient" };

    function get(assessment, key) {
      if (Object.prototype.hasOwnProperty.call(assessment.answers, key)) return assessment.answers[key];
      return assessment.context[key];
    }

    function matches(condition, assessment) {
      if (Object.prototype.hasOwnProperty.call(condition, "all")) {
        return condition.all.every(function (c) { return matches(c, assessment); });
      }
      if (Object.prototype.hasOwnProperty.call(condition, "any")) {
        return condition.any.some(function (c) { return matches(c, assessment); });
      }
      if (Object.prototype.hasOwnProperty.call(condition, "not")) {
        return !matches(condition.not, assessment);
      }
      return cmp(condition.op, get(assessment, condition.field), condition.value);
    }

    function validate(answers, context) {
      if (!answers || typeof answers !== "object") throw new AnswerError("answers must be an object");
      var clean = {};
      questions.forEach(function (q) {
        if (!Object.prototype.hasOwnProperty.call(answers, q.id)) {
          throw new AnswerError("missing answer: " + q.id);
        }
        var raw = answers[q.id];
        if (q.kind === "temperature") {
          if (raw === null || raw === undefined || raw === "" || raw === "unknown") {
            clean[q.id] = null;
            return;
          }
          var value = Number(raw);
          if (!isFinite(value)) throw new AnswerError(q.id + " must be a number or null");
          if (value < q.min || value > q.max) throw new AnswerError(q.id + " out of range");
          clean[q.id] = Math.round(value * 10) / 10;
          return;
        }
        if (allowed[q.id].indexOf(raw) === -1) throw new AnswerError(q.id + " must be one of " + allowed[q.id].join(", "));
        clean[q.id] = raw;
      });

      var ctx = Object.assign({}, defaults, { days_since_chemo: null });
      context = context || {};
      if (context.respondent !== undefined) {
        if (allowed.respondent.indexOf(context.respondent) === -1) throw new AnswerError("bad respondent");
        ctx.respondent = context.respondent;
      }
      if (context.days_since_chemo !== undefined && context.days_since_chemo !== null && context.days_since_chemo !== "") {
        var days = Number(context.days_since_chemo);
        if (!isFinite(days) || Math.floor(days) !== days) throw new AnswerError("days_since_chemo must be a whole number");
        if (days < 0 || days > 365) throw new AnswerError("days_since_chemo out of range");
        ctx.days_since_chemo = days;
      }
      return { answers: clean, context: ctx };
    }

    function evaluate(assessment) {
      var fired = rules.filter(function (r) { return matches(r.condition, assessment); });
      var specific = fired.filter(function (r) { return !r.fallback; });
      if (specific.length) fired = specific;
      fired.sort(function (a, b) {
        var d = SEVERITY[b.action] - SEVERITY[a.action];
        return d !== 0 ? d : a.order - b.order;
      });
      return fired;
    }

    function uuid() {
      if (typeof crypto !== "undefined" && crypto.randomUUID) return crypto.randomUUID();
      return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
        var r = (Math.random() * 16) | 0;
        return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
      });
    }

    function triage(answers, context, opts) {
      opts = opts || {};
      var assessment = validate(answers, context);
      var fired = evaluate(assessment);
      if (!fired.length) throw new Error("no rule fired - rule set is malformed");
      var primary = fired[0];

      return {
        schema: "nadir.decision/1",
        audit_id: opts.auditId || uuid(),
        evaluated_at: opts.evaluatedAt || new Date().toISOString(),
        lang: opts.lang || "en",
        rules_version: catalog.rules_version,
        engine_version: catalog.engine_version,
        action: primary.action,
        action_label: catalog.action_labels[primary.action],
        action_short: catalog.action_short[primary.action],
        primary_rule: primary,
        matched_rules: fired,
        answers: assessment.answers,
        context: assessment.context,
        disclaimer: catalog.disclaimer,
        prototype_notice: catalog.prototype_notice,
        needs_clinical_review: fired
          .filter(function (r) { return r.needs_clinical_review; })
          .map(function (r) { return r.id; })
          .filter(function (v, i, a) { return a.indexOf(v) === i; })
          .sort(),
        source: "offline"
      };
    }

    function auditRecord(result) {
      return {
        schema: "nadir.audit/1",
        id: result.audit_id,
        ts: result.evaluated_at,
        rules_version: result.rules_version,
        engine_version: result.engine_version,
        lang: result.lang,
        action: result.action,
        primary_rule: result.primary_rule.id,
        matched_rules: result.matched_rules.map(function (r) { return r.id; }),
        answers: result.answers,
        context: result.context
      };
    }

    return { triage: triage, validate: validate, evaluate: evaluate, auditRecord: auditRecord, ACTIONS: ACTIONS };
  }

  return { create: create, ACTIONS: ACTIONS, AnswerError: AnswerError };
});
