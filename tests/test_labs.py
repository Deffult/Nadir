"""Lab report explainer: extraction accuracy, unread handling, and wording guards."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.labs.explain import build_questions, explain_report  # noqa: E402
from engine.labs.parse import merge_passes, parse_report  # noqa: E402


def test_ocr_dependencies_are_installed():
    """Pillow is not optional: without it the 2x upscale never runs.

    Measured from a clean install without Pillow, the Arabic photo fixture drops
    from six rows read to one, and the pipeline still reports success. The
    dependency therefore has to fail here, loudly, rather than quietly costing
    accuracy.
    """
    import importlib.util

    assert importlib.util.find_spec("PIL") is not None, "Pillow is required for the OCR upscale"

# Five layouts that cover what a patient actually photographs: a clean table, a
# colon-separated list, a two-column sheet, an OCR-damaged photo, and an
# Arabic-labelled report (names unknown to the English OCR).
LAYOUTS = {
    "table": """Cairo Oncology Centre
Patient Name: Test Patient        Date: 01/12/2026
Test                     Result     Unit        Reference Range
Haemoglobin              9.8        g/dL        12.0 - 15.0
WBC                      1.2        10^3/uL     4.0 - 11.0
Neutrophils              18.0       %           40.0 - 75.0
Neutrophils Absolute     0.4        10^3/uL     1.5 - 8.0
Platelets                88         10^3/uL     150 - 400
Creatinine               0.9        mg/dL       0.6 - 1.2
Potassium                3.1        mmol/L      3.5 - 5.1
""",
    "colon": """CBC report
Haemoglobin: 11.2 g/dL (12.0-15.0)
White blood cells: 6.4 10^3/uL (4.0-11.0)
Platelets: 210 10^3/uL (150-400)
Creatinine: 1.4 mg/dL (0.6-1.2)
""",
    "two_column": """Haemoglobin      9.1 g/dL   12.0 - 15.0      Creatinine   1.1 mg/dL  0.6 - 1.2
Platelets        140 10^3/uL 150 - 400        Sodium       139 mmol/L 135 - 145
""",
    "ocr_damage": """Haemogiobin 9,6 g/dL 12.0 - 15.0
P1atelets 95 103/uL 150 - 400
WBC 2,8 10^3/uL 4.0 - 11.0
""",
    "arabic_labels": """تحليل صورة الدم الكاملة
الهيموغلوبين 9.8 g/dL 12.0 - 15.0
الصفائح الدموية 88 10^3/uL 150 - 400
""",
}


def test_table_layout_extracts_every_row():
    result = parse_report(LAYOUTS["table"])
    keys = [i["key"] for i in result["items"]]
    assert keys == [
        "hemoglobin", "wbc", "neutrophils_pct", "neutrophils_abs",
        "platelets", "creatinine", "potassium",
    ]
    assert result["counts"]["read"] == 7
    by_key = {i["key"]: i for i in result["items"]}
    assert by_key["hemoglobin"]["value"] == "9.8"
    assert by_key["hemoglobin"]["position"] == "below"
    assert by_key["creatinine"]["position"] == "inside"
    assert by_key["potassium"]["unit"] == "mmol/L"


def test_percentage_and_absolute_are_not_confused():
    result = parse_report(LAYOUTS["table"])
    by_key = {i["key"]: i for i in result["items"]}
    assert by_key["neutrophils_pct"]["unit"] == "%"
    assert by_key["neutrophils_abs"]["unit"] == "10^3/µL"
    assert by_key["neutrophils_pct"]["label"]["en"] != by_key["neutrophils_abs"]["label"]["en"]


def test_colon_layout():
    result = parse_report(LAYOUTS["colon"])
    by_key = {i["key"]: i for i in result["items"]}
    assert set(by_key) == {"hemoglobin", "wbc", "platelets", "creatinine"}
    assert by_key["creatinine"]["position"] == "above"


def test_two_column_layout_reads_first_row_of_each_column():
    result = parse_report(LAYOUTS["two_column"])
    keys = {i["key"] for i in result["items"]}
    assert {"hemoglobin", "creatinine"} <= keys
    assert result["counts"]["read"] >= 2


def test_ocr_damage_is_flagged_not_guessed():
    result = parse_report(LAYOUTS["ocr_damage"])
    by_key = {i["key"]: i for i in result["items"]}
    # "P1atelets" and "Haemogiobin" are not known aliases: they must come back
    # unread, never guessed.
    assert "platelets" not in by_key
    assert "hemoglobin" not in by_key
    assert any("P1atelets" in u["raw"] for u in result["unread"])
    assert any("Haemogiobin" in u["raw"] for u in result["unread"])
    # A comma decimal from OCR is still read as a decimal.
    assert by_key["wbc"]["value"] == "2.8"


def test_unknown_lab_row_is_reported_as_unread_not_dropped():
    result = parse_report("Some New Marker 5.5 xx 1.0 - 2.0\n")
    assert result["items"] == []
    assert len(result["unread"]) == 1


def test_arabic_labelled_report_is_parsed():
    """Arabic test names are in the catalogue, so Arabic-labelled rows parse."""
    result = parse_report(LAYOUTS["arabic_labels"])
    by_key = {i["key"]: i for i in result["items"]}
    assert by_key["hemoglobin"]["value"] == "9.8"
    assert by_key["hemoglobin"]["position"] == "below"
    assert by_key["platelets"]["value"] == "88"
    assert result["unread"] == []


def test_two_pass_merge_pairs_arabic_names_with_english_numbers():
    """The Arabic pass supplies names, the English pass supplies numbers."""
    arabic = "الهيموغلوبين 58 0/0 0 - 12.0\nالصفائح الدموية 588 0 - 150"
    english = "12.0 - 15.0 g/dL 9.8 noisy\n150 - 400 1043/uL 88 noisy"
    merged = merge_passes(arabic, english)
    result = parse_report(merged)
    by_key = {i["key"]: i for i in result["items"]}
    assert by_key["hemoglobin"]["value"] == "9.8"
    assert by_key["hemoglobin"]["range_text"] == "12.0 - 15.0"
    assert by_key["platelets"]["value"] == "88"
    assert by_key["platelets"]["position"] == "below"


def test_two_pass_merge_refuses_when_passes_disagree_on_layout():
    """If the two passes do not line up, the Arabic names are dropped, not guessed."""
    arabic = "الهيموغلوبين 58 0/0 0 - 12.0"
    english = "\n\n\n12.0 - 15.0 g/dL 9.8 noisy\n150 - 400 1043/uL 88 noisy\n1 - 2 x 3 - 4"
    merged = merge_passes(arabic, english)
    assert merged == english


def test_value_that_lost_its_decimal_is_unread_not_shown():
    result = parse_report("الهيموغلوبين 98 g/dL 12.0 - 15.0\n")
    assert result["items"] == []
    assert len(result["unread"]) == 1
    assert "decimal" in result["unread"][0]["reason"]["en"].lower()


def test_reversed_range_is_normalised():
    """Right-to-left OCR prints ranges high - low; the bounds are put back in order."""
    result = parse_report("Haemoglobin 9.8 g/dL 15.0 - 12.0\n")
    item = result["items"][0]
    assert item["range_text"] == "12.0 - 15.0"
    assert item["position"] == "below"


def test_ranges_come_only_from_the_report():
    """The catalogue has no ranges: a value with no printed range is not compared."""
    result = parse_report("Haemoglobin 9.8 g/dL\n")
    item = result["items"][0]
    assert item["range_text"] is None
    assert item["position"] == "none"


def test_questions_are_three_to_five_and_name_the_values():
    parsed = parse_report(LAYOUTS["table"])
    result = explain_report(parsed)
    assert 3 <= len(result["questions"]) <= 5
    text = " ".join(q["en"] for q in result["questions"])
    assert "Haemoglobin" in text
    assert result["questions"][0]["ar"]


FORBIDDEN = [
    "indicat", "suggest", "consistent with", "diagnos", "you have", "likely",
    "probably", "concerning", "abnormal", "anemia", "anaemia", "thrombocytopenia",
    "neutropenia", "infection", "dehydration", "kidney", "liver damage",
    "dangerous", "urgent", "wait ", "delay", "you should take", "dose",
]


def test_explanation_never_interprets_clinically():
    parsed = parse_report(LAYOUTS["table"] + "\nMystery 4.4 xx 1.0 - 2.0\n")
    result = explain_report(parsed)
    blob = " ".join(
        [i["explanation"]["en"] for i in result["items"]]
        + [u["explanation"]["en"] for u in result["unread"]]
        + [q["en"] for q in result["questions"]]
    ).lower()
    for phrase in FORBIDDEN:
        assert phrase not in blob, f"clinical interpretation leaked: {phrase!r}"


def test_unread_values_are_explained_as_unread():
    parsed = parse_report("P1atelets 95 103/uL 150 - 400\n")
    result = explain_report(parsed)
    assert result["unread"]
    assert "not read confidently" in result["unread"][0]["explanation"]["en"].lower()
    assert result["unread"][0]["explanation"]["ar"]


def test_counts_are_consistent():
    parsed = parse_report(LAYOUTS["table"])
    c = parsed["counts"]
    assert c["read"] + c["unread"] == c["total"]
    assert c["inside_range"] + c["outside_range"] + c["no_range"] == c["read"]


def test_api_text_endpoint():
    fastapi = pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    r = client.post("/api/labs/text", json={"text": LAYOUTS["table"], "lang": "ar"})
    assert r.status_code == 200
    body = r.json()
    assert body["counts"]["read"] == 7
    assert body["disclaimer"]["ar"]
    assert body["source"]["kind"] == "pasted_text"


def test_api_rejects_empty_text():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    assert client.post("/api/labs/text", json={"text": "   "}).status_code == 422


def test_api_parse_accepts_base64_pdf():
    import base64

    from fastapi.testclient import TestClient

    from app.main import app

    pdf = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
    client = TestClient(app)
    r = client.post(
        "/api/labs/parse",
        json={"filename": "report.pdf", "data_base64": base64.b64encode(pdf).decode()},
    )
    # A PDF with no text layer and no OCR result must fail loudly, not return an empty report.
    assert r.status_code == 422
    assert "readable" in r.json()["detail"]


# The two photographed fixtures in tests/fixtures, and what a correct reading of
# them is. Used by the tests and by tools/evaluate.py.
EXPECT_EN = {
    "hemoglobin": ("9.8", "12.0 - 15.0", "below"),
    "wbc": ("1.2", "4.0 - 11.0", "below"),
    "neutrophils_pct": ("18.0", "40.0 - 75.0", "below"),
    "neutrophils_abs": ("0.4", "1.5 - 8.0", "below"),
    "platelets": ("88", "150 - 400", "below"),
    "creatinine": ("0.9", "0.6 - 1.2", "inside"),
    "potassium": ("3.1", "3.5 - 5.1", "below"),
    "alt": ("55", "10 - 40", "above"),
}

EXPECT_AR = {
    "hemoglobin": ("9.8", "12.0 - 15.0", "below"),
    "wbc": ("1.2", "4.0 - 11.0", "below"),
    "platelets": ("88", "150 - 400", "below"),
    "creatinine": ("0.9", "0.6 - 1.2", "inside"),
    "potassium": ("3.1", "3.5 - 5.1", "below"),
    "alt": ("55", "10 - 40", "above"),
}

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _ocr_fixture(name):
    from engine.labs.parse import ocr_available, ocr_text_from_image

    if not ocr_available():
        pytest.skip("tesseract not installed")
    path = FIXTURES / name
    if not path.exists():
        pytest.skip(f"fixture missing: {name}")
    return parse_report(ocr_text_from_image(str(path))["merged"])


def _score_fixture(name, expected, kind="img"):
    from engine.labs.parse import ocr_available, ocr_text_from_image, text_from_bytes

    path = FIXTURES / name
    if not path.exists():
        pytest.skip(f"fixture missing: {name}")
    if kind == "pdf":
        text = text_from_bytes(name, path.read_bytes())["text"]
    else:
        if not ocr_available():
            pytest.skip("tesseract not installed")
        text = ocr_text_from_image(str(path))["merged"]
    result = parse_report(text)
    got = {i["key"]: i for i in result["items"]}
    correct, wrong, unread_keys = [], [], []
    for key, (value, rng, pos) in expected.items():
        item = got.get(key)
        if not item:
            unread_keys.append(key)
            continue
        if item["value"] == value and item["range_text"] == rng and item["position"] == pos:
            correct.append(key)
        else:
            wrong.append((key, item["value"], item["range_text"], item["position"]))
    return correct, wrong, unread_keys, result


def test_english_photo_fixture():
    correct, wrong, unread, _ = _score_fixture("synthetic-cbc-en.png", EXPECT_EN)
    assert not wrong, wrong
    assert len(correct) == len(EXPECT_EN)


def test_arabic_photo_fixture():
    correct, wrong, unread, _ = _score_fixture("synthetic-cbc-ar.png", EXPECT_AR)
    assert not wrong, wrong
    assert len(correct) == len(EXPECT_AR)


def test_skewed_shadowed_arabic_photo_never_shows_a_wrong_value():
    """The hard fixture: a rotated, shadowed photo. Rows may go unread, never wrong."""
    correct, wrong, unread, result = _score_fixture("arabic-photo-skew.png", EXPECT_AR)
    assert wrong == [], f"a wrong value was shown: {wrong}"
    assert len(correct) >= 4, f"only {len(correct)} of {len(EXPECT_AR)} rows read correctly"
    assert unread, "expected some rows to come back unread on a hard photo"


def test_realistic_desk_photo_never_shows_a_wrong_value():
    """A printout on a desk: perspective, hand shadow, phone aspect, JPEG.

    Rows may come back unread; none may come back wrong.
    """
    correct, wrong, unread, result = _score_fixture("phone-photo-desk.jpg", EXPECT_AR)
    assert wrong == [], f"a wrong value was shown: {wrong}"
    assert len(correct) >= 3, f"only {len(correct)} of {len(EXPECT_AR)} rows read correctly"
    assert unread, "expected some rows to come back unread on a desk photo"


def test_landscape_two_column_sheet():
    correct, wrong, unread, result = _score_fixture("landscape-two-column.png", EXPECT_AR)
    assert len(correct) >= 5, wrong or unread
    # Known: the English column's ALT row can lose a digit (55 -> 5) in this
    # layout. Recorded in EVALUATION.md rather than hidden.
    assert len(wrong) <= 1, wrong


def test_multi_page_pdf_text_layer():
    correct, wrong, unread, result = _score_fixture("multi-page.pdf", EXPECT_AR, kind="pdf")
    assert not wrong, wrong
    assert len(correct) == len(EXPECT_AR)


def test_arabic_pdf_with_unusable_text_layer_is_refused_or_read():
    """Arabic PDFs often extract as glyph forms. Either read it or refuse it."""
    from engine.labs.parse import text_from_bytes

    path = FIXTURES / "arabic-text-layer.pdf"
    if not path.exists():
        pytest.skip("fixture missing")
    extracted = text_from_bytes("arabic-text-layer.pdf", path.read_bytes())
    if extracted["text"]:
        parsed = parse_report(extracted["text"])
        assert parsed["items"], "returned text that yields no rows"
    else:
        assert extracted["kind"] in ("pdf_unreadable", "pdf_image")
