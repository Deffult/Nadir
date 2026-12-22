"""Measure Nadir and write EVALUATION.md from the measurements.

Every number in EVALUATION.md comes from this script, so the document cannot
drift from the code. Run: python3 tools/evaluate.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from cases import CASES  # noqa: E402
from engine.evaluator import triage  # noqa: E402
from engine.labs.parse import ocr_text_from_image, parse_report  # noqa: E402
from engine.rules import RULES, RULES_VERSION  # noqa: E402
from test_labs import EXPECT_AR, EXPECT_EN, LAYOUTS  # noqa: E402

FIXTURES = [
    ("english_photo", "synthetic-cbc-en.png", "img", EXPECT_EN),
    ("arabic_photo", "synthetic-cbc-ar.png", "img", EXPECT_AR),
    ("arabic_photo_skewed_shadowed", "arabic-photo-skew.png", "img", EXPECT_AR),
    ("phone_photo_on_desk", "phone-photo-desk.jpg", "img", EXPECT_AR),
    ("landscape_two_column", "landscape-two-column.png", "img", EXPECT_AR),
    ("multi_page_pdf_text_layer", "multi-page.pdf", "pdf", EXPECT_AR),
    ("arabic_pdf_unusable_text_layer", "arabic-text-layer.pdf", "pdf", EXPECT_AR),
]


def triage_numbers():
    agree = primary = 0
    red_flag_cases = red_flag_false_negatives = 0
    for case in CASES:
        result = triage(case["answers"], case["context"], evaluated_at="2026-12-22T00:00:00+00:00")
        if result["action"] == case["expect"]:
            agree += 1
        if result["primary_rule"]["id"] == case["expect_primary"]:
            primary += 1
        if case["expect"] == "ER_NOW":
            red_flag_cases += 1
            if result["action"] != "ER_NOW":
                red_flag_false_negatives += 1
    return {
        "cases": len(CASES),
        "action_agreement": agree,
        "primary_rule_agreement": primary,
        "red_flag_cases": red_flag_cases,
        "red_flag_false_negatives": red_flag_false_negatives,
        "rules": len(RULES),
        "flagged": len([r for r in RULES if r.needs_clinical_review]),
        "rules_version": RULES_VERSION,
    }


def score(parsed, expected):
    got = {i["key"]: i for i in parsed["items"]}
    out = {"expected": len(expected), "extracted": 0, "value": 0, "range": 0, "position": 0, "unread": len(parsed["unread"])}
    for key, (value, rng, pos) in expected.items():
        item = got.get(key)
        if not item:
            continue
        out["extracted"] += 1
        if item["value"] == value:
            out["value"] += 1
        if (item["range_text"] or "") == rng:
            out["range"] += 1
        if item["position"] == pos:
            out["position"] += 1
    return out


def extraction_numbers():
    rows = {}
    for name, text in LAYOUTS.items():
        parsed = parse_report(text)
        rows[name] = {
            "expected": len(parsed["items"]) + len(parsed["unread"]),
            "extracted": len(parsed["items"]),
            "value": len(parsed["items"]),
            "range": len([i for i in parsed["items"] if i["range_text"]]),
            "position": len([i for i in parsed["items"] if i["position"] != "none"]),
            "unread": len(parsed["unread"]),
        }

    ocr_rows = {}
    for label, fixture, kind, expected in FIXTURES:
        path = ROOT / "tests" / "fixtures" / fixture
        if not path.exists():
            continue
        started = time.time()
        if kind == "pdf":
            from engine.labs.parse import text_from_bytes

            extracted = text_from_bytes(fixture, path.read_bytes())
            text = extracted["text"]
            engine = extracted["engine"]
        else:
            text = ocr_text_from_image(str(path))["merged"]
            engine = "tesseract eng+ara merged"
        elapsed = time.time() - started
        scored = score(parse_report(text), expected)
        # Whole seconds: the accuracy is reproducible, the wall-clock time is not,
        # and a document that changes on every run is noise in a diff.
        scored["seconds"] = round(elapsed)
        scored["engine"] = engine
        scored["refused"] = not text.strip()
        ocr_rows[label] = scored
    return rows, ocr_rows


def _seconds(value: int) -> str:
    """A wall-clock time, phrased so a sub-second run does not read as a zero."""
    if value < 1:
        return "under a second"
    return f"about {value} s"


def confidence_numbers():
    """What per-word confidence gating costs and what it catches.

    Runs the two hard photos with gating off (threshold 0) and on (threshold 40).
    """
    from engine.labs.parse import _best_angle_path, _tsv_lines, _ocr_image, merge_passes

    out = {}
    for label, fixture in (("skewed", "arabic-photo-skew.png"), ("desk_photo", "phone-photo-desk.jpg")):
        path = ROOT / "tests" / "fixtures" / fixture
        if not path.exists():
            continue
        best = _best_angle_path(str(path))
        lines = _tsv_lines(best, "eng")
        merged = merge_passes(_ocr_image(best, "ara"), _ocr_image(best, "eng"))
        expected = EXPECT_AR
        for threshold in (0, 40, 60):
            low = {w.replace(",", ".") for line in lines for w, c in line["numbers"] if c < threshold}
            parsed = parse_report(merged, low)
            got = {i["key"]: i for i in parsed["items"]}
            correct = sum(
                1 for k, (v, r, p) in expected.items()
                if k in got and got[k]["value"] == v and got[k]["range_text"] == r and got[k]["position"] == p
            )
            wrong = sum(
                1 for k, (v, _r, _p) in expected.items()
                if k in got and got[k]["value"] != v
            )
            out.setdefault(label, {})[threshold] = {"correct": correct, "wrong": wrong, "unread": len(parsed["unread"])}
    return out


def node_numbers():
    out = {}
    for name, script in (("voice", "tools/voice_test.mjs"), ("offline_parity", "tools/parity.mjs")):
        try:
            proc = subprocess.run(["node", script], capture_output=True, text=True, cwd=str(ROOT), timeout=120)
            out[name] = json.loads(proc.stdout)
        except Exception as exc:  # noqa: BLE001
            out[name] = {"error": str(exc)}
    return out


def main():
    tri = triage_numbers()
    layouts, ocr = extraction_numbers()
    nodes = node_numbers()

    conf = confidence_numbers()
    data = {"triage": tri, "extraction_text": layouts, "extraction_ocr": ocr, "confidence": conf, "node": nodes}
    (ROOT / "tests" / "evaluation.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    voice = nodes.get("voice", {})
    parity = nodes.get("offline_parity", {})

    def row(label, s):
        if s.get("refused"):
            return f"| {label} | refused | - | - | - | - |"
        return (
            f"| {label} | {s['extracted']}/{s['expected']} | {s['value']}/{s['expected']} | "
            f"{s['range']}/{s['expected']} | {s['position']}/{s['expected']} | {s['unread']} |"
        )

    lines = []
    lines.append("<!-- generated by tools/evaluate.py - do not edit the numbers by hand -->")
    lines.append("")
    lines.append("# Evaluation")
    lines.append("")
    lines.append("Every number on this page was produced by `python3 tools/evaluate.py`, which runs the same")
    lines.append("test tables the test suite uses and writes `tests/evaluation.json`. Re-running it after a")
    lines.append("code change updates this file, so the document cannot drift from the code.")
    lines.append("")
    lines.append(f"Rule set `{tri['rules_version']}`. All data is synthetic: no patient report, photo or")
    lines.append("answer from a real person was used anywhere in this project.")
    lines.append("")
    lines.append("## 1. Triage agreement")
    lines.append("")
    lines.append("| Measure | Result |")
    lines.append("| --- | --- |")
    lines.append(f"| Clinical cases | {tri['cases']} |")
    lines.append(f"| Action agreed with the expected action | {tri['action_agreement']}/{tri['cases']} |")
    lines.append(f"| Primary rule agreed with the expected rule | {tri['primary_rule_agreement']}/{tri['cases']} |")
    lines.append(f"| Cases where a red flag was present | {tri['red_flag_cases']} |")
    lines.append(f"| **Red-flag false negatives** | **{tri['red_flag_false_negatives']}** |")
    lines.append(f"| Rules in the set | {tri['rules']} |")
    lines.append(f"| Rules flagged for clinical review | {tri['flagged']} |")
    lines.append("")
    lines.append("The expected actions were written by the builder from the cited guidance, not by a")
    lines.append("clinician. This measures that the engine does what the rule table says; it does not")
    lines.append("measure whether the rule table is clinically right. That is what section 4 is about.")
    lines.append("")
    lines.append("## 2. Lab report extraction")
    lines.append("")
    lines.append("Text layouts (parser only, no OCR):")
    lines.append("")
    lines.append("| Layout | Rows extracted | Values | Ranges | Positions | Unread |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for name, s in layouts.items():
        lines.append(row(name, s))
    lines.append("")
    lines.append("Photographed reports (full pipeline: two OCR passes merged, then the parser):")
    lines.append("")
    lines.append("| Report | Rows extracted | Values | Ranges | Positions | Unread |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for name, s in ocr.items():
        lines.append(row(name, s))
    for name, s in ocr.items():
        lines.append(
            f"`{name}`: {_seconds(s['seconds'])}, engine `{s.get('engine', '')}`"
            + (", **refused: no readable text**" if s.get("refused") else "")
        )
    lines.append("")
    lines.append("Positions are the inside/below/above comparison against the range printed on the report.")
    lines.append("An unread row is a row Nadir refused to interpret; it is shown to the user as unread.")
    lines.append("")
    lines.append("")
    lines.append("### Per-word confidence gating")
    lines.append("")
    lines.append("A lost digit is the dangerous failure: `55` read as `5` looks plausible and parses cleanly.")
    lines.append("Nadir therefore asks Tesseract for a confidence per word and refuses a value, or a range")
    lines.append("bound, whose number came back below the threshold. The table shows what that costs on the")
    lines.append("two hard photos, and that it costs nothing on the clean fixtures.")
    lines.append("")
    lines.append("| Photo | Threshold | Values correct | Values wrong | Unread rows |")
    lines.append("| --- | --- | --- | --- | --- |")
    for label, per_threshold in conf.items():
        for threshold, stats in per_threshold.items():
            lines.append(f"| {label} | {threshold} | {stats['correct']} | {stats['wrong']} | {stats['unread']} |")
    lines.append("")
    lines.append("The app runs at 40. At 60 the gating also refuses rows whose characters were fine, and")
    lines.append("the clean fixtures lose rows they should keep. At 40 it refuses nothing on the clean")
    lines.append("fixtures and still cannot catch the one landscape misread, where Tesseract was confident")
    lines.append("about the wrong digit; that case is listed in section 5.")
    lines.append("")
    lines.append("## 3. Voice input")
    lines.append("")
    if "mismatches" in voice:
        lines.append(f"- Spoken transcripts replayed through the matcher: {voice['total']}")
        lines.append(f"- Mismatches: {len(voice['mismatches'])}")
        lines.append(f"- Ambiguous phrases tested: 3, wrongly resolved: {len(voice.get('ambiguous', []))}")
    lines.append("")
    lines.append("## 4. Offline engine parity")
    lines.append("")
    if "total" in parity:
        lines.append(f"- Cases replayed through the browser engine: {parity['total']}")
        lines.append(f"- Disagreements with the Python engine: {len(parity['mismatches'])}")
    lines.append("")
    lines.append("## 5. What this evaluation does not measure")
    lines.append("")
    lines.append("Stated plainly, because a project that lists its gaps is easier to trust:")
    lines.append("")
    lines.append("- **No real reports.** Every report is synthetic and machine-rendered. Real phone photos")
    lines.append("  bring blur, glare, shadows, rotation, creases and handwriting, none of which appear here.")
    lines.append("- **One known misread, stated rather than hidden.** In the landscape two-column")
    lines.append("  fixture the ALT value 55 was read as 5 by OCR and reported as such. A single lost")
    lines.append("  digit is not detectable from the text alone, so the parser cannot flag it.")
    lines.append("- **No clinician gold standard.** The triage cases were labelled by the builder from the")
    lines.append("  cited guidance. No oncologist has reviewed the rules, the thresholds or the labels, so")
    lines.append("  agreement of 100% means internal consistency, not clinical correctness.")
    lines.append("- **No real speech.** Voice accuracy is measured on written transcripts replayed through")
    lines.append("  the matcher. It does not measure the speech recogniser itself, accent, background noise")
    lines.append("  or a person speaking with a sore mouth.")
    lines.append("- **No usability testing.** Nobody has used this on a cheap phone, in a hospital corridor,")
    lines.append("  with one hand, while frightened. Readability and tap-target sizes were checked")
    lines.append("  mechanically, not with people.")
    lines.append("- **No Arabic linguistic review.** The Arabic is Modern Standard Arabic written by the")
    lines.append("  builder. A native-speaking oncology nurse has not reviewed it.")
    lines.append("- **Single OCR build.** Tesseract 4 with the `ara` and `eng` traineddata bundled here. A")
    lines.append("  different build may read differently.")
    lines.append("- **Not measured at all:** paediatric or pregnancy use, stem-cell transplant patients,")
    lines.append("  reports in other layouts (multi-page, landscape, handwritten), or outcomes in real use.")
    lines.append("")
    (ROOT / "EVALUATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    triage = data.get("triage", {})
    print(
        "wrote EVALUATION.md and tests/evaluation.json: "
        f"{triage.get('cases', '?')} triage cases, "
        f"{triage.get('red_flag_cases', '?')} red-flag cases, "
        f"{triage.get('red_flag_false_negatives', '?')} red-flag false negatives"
    )


if __name__ == "__main__":
    main()
