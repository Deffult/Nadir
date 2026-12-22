// Replay the clinical case table through the offline JS engine.
// Used by tests/test_js_parity.py so the browser cannot drift from the server.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const NadirEngine = require("../app/static/engine.js");

const catalog = JSON.parse(readFileSync(new URL("../app/static/data/catalog.json", import.meta.url)));
const cases = JSON.parse(readFileSync(new URL("../tests/cases.json", import.meta.url)));

const engine = NadirEngine.create(catalog);
const mismatches = [];

for (const c of cases) {
  let result;
  try {
    result = engine.triage(c.answers, c.context, { evaluatedAt: "2026-12-22T00:00:00+00:00" });
  } catch (err) {
    mismatches.push({ name: c.name, error: String(err), expect: c.expect });
    continue;
  }
  if (result.action !== c.expect) {
    mismatches.push({ name: c.name, got: result.action, expect: c.expect });
  } else if (c.expect_primary && result.primary_rule.id !== c.expect_primary) {
    mismatches.push({ name: c.name, got_primary: result.primary_rule.id, expect: c.expect_primary });
  }
}

process.stdout.write(JSON.stringify({ total: cases.length, mismatches }));
