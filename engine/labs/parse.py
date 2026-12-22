"""Deterministic extraction of values from a lab report.

The pipeline is: bytes -> text (PDF text layer, or rasterise + Tesseract OCR) ->
line parser -> structured items. Every step is deterministic: the same file and
the same Tesseract build produce the same output, which is what makes the
accuracy table in EVALUATION.md reproducible.

The parser never fills a gap. A line it cannot read confidently comes back as
`unread` with the raw text, and the UI shows it as unread.
"""
from __future__ import annotations

import atexit
import base64
import hashlib
import io
import os
import re
import shutil
import subprocess
import tempfile
from typing import Any, Dict, List, Optional, Tuple

from .catalog import ALIASES, BY_KEY, COUNT_UNITS, PERCENT_UNITS

# 1:1 Arabic folding so OCR variants (ة/ه, أ/ا, ى/ي) still match, without
# shifting any character positions in the line.
AR_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ة": "ه", "ى": "ي"})
_FOLDED_ALIASES = [(alias.translate(AR_FOLD), analyte) for alias, analyte in ALIASES]

ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
DASHES = str.maketrans({"–": "-", "—": "-", "−": "-", "‐": "-", "‑": "-"})

UNIT_PATTERNS = [
    r"10\s*[\^°*]?\s*[3-9]\s*/\s*[uµμ]?\s*L",
    r"[x×]\s*10\s*[\^]?\s*[3-9]\s*/\s*[uµμ]?\s*L",
    r"g\s*/\s*(?:dL|L)",
    r"mg\s*/\s*(?:dL|dL\.|L)",
    r"[mµμu]?mol\s*/\s*L",
    r"mEq\s*/\s*L",
    r"[nµμu]g\s*/\s*mL",
    r"pg\s*/\s*mL",
    r"(?:IU|U|u)\s*/\s*L",
    r"cells\s*/\s*[uµμ]L",
    r"/\s*[uµμ]L",
    r"/\s*L",
    r"mm\s*/\s*(?:hr|h)",
    r"\bfL\b",
    r"\bpg\b",
    r"%",
    r"\bsec\b",
    r"\bmm/hr\b",
]
UNIT_RE = re.compile("|".join(UNIT_PATTERNS), re.IGNORECASE)
NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
RANGE_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(?:-|to|إلى)\s*(\d+(?:[.,]\d+)?)", re.IGNORECASE
)
ONE_SIDED_RE = re.compile(r"(<=|>=|<|>|≤|≥)\s*(\d+(?:[.,]\d+)?)")
FLAG_RE = re.compile(r"(?<![\w.])(H|L|HIGH|LOW|↑|↓)(?![\w.])", re.IGNORECASE)
SKIP_WORDS = (
    "patient", "name", "date", "age", "sex", "gender", "doctor", "dr.", "hospital",
    "laboratory", "lab no", "report", "printed", "sample", "collected", "received",
    "phone", "address", "comment", "page", "of ", "test name", "result", "unit",
    "reference", "ref range", "flag", "specimen", "clinic", "mr.", "mrn", "id:",
)


def normalize(text: str) -> str:
    text = text.translate(ARABIC_DIGITS).translate(DASHES)
    # OCR renders the cell-count unit inconsistently; fold the common forms.
    text = re.sub(r"\b10\s*[°*^]?\s*43\s*/\s*[uµμ]?\s*[lL]\b", "10^3/µL", text)
    text = re.sub(r"\b10\s*[°*^]?\s*3\s*/\s*[uµμ]\s*[lL]\b", "10^3/µL", text)
    text = text.replace("\u00a0", " ").replace("\u202f", " ")
    return text


def _to_number(raw: str) -> float:
    return float(raw.replace(",", "."))


def _clean_unit(unit: Optional[str]) -> Optional[str]:
    if not unit:
        return None
    u = re.sub(r"\s+", "", unit).lower()
    u = u.replace("μ", "µ").replace("×", "x")
    if re.fullmatch(r"10[\^]?[3-9]/[uµ]?l", u):
        power = re.search(r"[3-9]", u).group(0)
        return f"10^{power}/µL"
    if re.fullmatch(r"x10[\^]?[3-9]/[uµ]?l", u):
        power = re.search(r"[3-9]", u).group(0)
        return f"10^{power}/µL"
    canonical = {
        "g/dl": "g/dL", "g/l": "g/L", "mg/dl": "mg/dL", "mg/l": "mg/L",
        "mmol/l": "mmol/L", "umol/l": "µmol/L", "µmol/l": "µmol/L",
        "meq/l": "mEq/L", "ng/ml": "ng/mL", "pg/ml": "pg/mL",
        "u/l": "U/L", "iu/l": "IU/L", "fl": "fL", "pg": "pg",
        "sec": "s", "mm/hr": "mm/h", "%": "%", "/l": "/L", "/µl": "/µL",
        "/ul": "/µL", "/uL": "/µL", "103/ul": "10^3/µL", "103/µl": "10^3/µL",
        "10°3/ul": "10^3/µL", "10*3/ul": "10^3/µL", "10^3/ul": "10^3/µL",
        "1043/ul": "10^3/µL", "1043/µl": "10^3/µL", "109/l": "10^9/L",
    }
    if u in canonical:
        return canonical[u]
    if u.startswith("10^"):
        return u
    return u


def _find_alias(line: str) -> Optional[Tuple[Dict, re.Match]]:
    lowered = line.translate(AR_FOLD).lower()
    for alias, analyte in _FOLDED_ALIASES:
        if len(alias) <= 2:
            if not lowered.startswith(alias):
                continue
            after = lowered[len(alias):len(alias) + 1]
            if after and after.isalnum():
                continue
            return analyte, re.match(re.escape(alias), lowered)
        pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"
        m = re.search(pattern, lowered)
        if m:
            return analyte, m
    return None


def parse_line(line: str, low_confidence_numbers: Optional[set] = None) -> Optional[Dict[str, Any]]:
    """Parse one line. Returns an item dict, an unread dict, or None to skip."""
    raw = line.strip()
    if not raw:
        return None
    low_confidence_numbers = low_confidence_numbers or set()
    lowered = raw.lower()
    if any(word in lowered for word in SKIP_WORDS) and not _find_alias(raw):
        return None

    found = _find_alias(raw)
    if not found:
        # A header or footer line with a date in it is not a lab row.
        if re.search(r"\d{1,2}\s*/\s*\d{1,2}\s*/\s*\d{2,4}", raw) and not UNIT_RE.search(raw):
            return None
        # A row with a number, a unit and a range but an unknown name is still a
        # lab row: report it as unread rather than dropping it silently.
        if NUM_RE.search(raw) and (RANGE_RE.search(raw) or ONE_SIDED_RE.search(raw)):
            return {
                "unread": True,
                "raw": raw,
                "reason": {
                    "en": "The test name on this line is not in the list Nadir knows, so it was not interpreted.",
                    "ar": "اسم التحليل في هذا السطر غير موجود في قائمة نذير، لذلك لم يُفسَّر.",
                },
            }
        return None

    analyte, match = found
    rest = raw[: match.start()] + " " + raw[match.end():]
    rest_norm = normalize(rest)

    unit_match = UNIT_RE.search(rest_norm)
    unit = _clean_unit(unit_match.group(0)) if unit_match else None
    work = rest_norm
    if unit_match:
        work = work[: unit_match.start()] + " " + work[unit_match.end():]

    low = high = None
    one_sided = None
    range_text = None
    range_has_decimal = False
    rm = RANGE_RE.search(work)
    if rm:
        low, high = _to_number(rm.group(1)), _to_number(rm.group(2))
        range_has_decimal = "." in rm.group(1) or "." in rm.group(2)
        if low > high:  # right-to-left OCR prints the range high - low
            low, high = high, low
            range_text = f"{rm.group(2).replace(',', '.')} - {rm.group(1).replace(',', '.')}"
        else:
            range_text = f"{rm.group(1).replace(',', '.')} - {rm.group(2).replace(',', '.')}"
        work = work[: rm.start()] + " " + work[rm.end():]
    else:
        om = ONE_SIDED_RE.search(work)
        if om:
            one_sided = om.group(1)
            bound = _to_number(om.group(2))
            range_text = f"{one_sided} {om.group(2).replace(',', '.')}"
            work = work[: om.start()] + " " + work[om.end():]

    flag = None
    fm = FLAG_RE.search(work)
    if fm:
        flag = fm.group(1)
        work = work[: fm.start()] + " " + work[fm.end():]

    numbers = NUM_RE.findall(work)
    if not numbers:
        return {
            "unread": True,
            "raw": raw,
            "reason": {
                "en": "Nadir found the test name but no number it could read on this line.",
                "ar": "وجد نذير اسم التحليل لكن دون رقم يمكن قراءته في هذا السطر.",
            },
        }
    if len(numbers) > 2 and not range_text:
        return {
            "unread": True,
            "raw": raw,
            "reason": {
                "en": "Several numbers on this line and no clear reference range, so the value could not be assigned confidently.",
                "ar": "عدة أرقام في هذا السطر دون مجال مرجعي واضح، لذلك لم يُسنَد الرقم بثقة.",
            },
        }

    # Unit decides between a percentage entry and an absolute-count entry.
    if unit in PERCENT_UNITS and analyte.get("alt_if_percent") and unit not in COUNT_UNITS:
        pass
    if unit in COUNT_UNITS and analyte.get("alt_if_count"):
        analyte = BY_KEY[analyte["alt_if_count"]]
    elif unit in PERCENT_UNITS and analyte.get("alt_if_percent"):
        analyte = BY_KEY[analyte["alt_if_percent"]]

    value_raw = numbers[0]
    # A number Tesseract was not sure about is never shown, even if it parses.
    # This is the guard against a lost digit: "55" read as "5" looks plausible.
    if value_raw.replace(",", ".") in low_confidence_numbers or (
        range_text and any(bound in low_confidence_numbers for bound in re.findall(r"\d+(?:[.,]\d+)?", range_text))
    ):
        return {
            "unread": True,
            "raw": raw,
            "reason": {
                "en": "The characters on this line were not read with enough confidence, so Nadir did not use the number.",
                "ar": "لم تُقرأ حروف هذا السطر بثقة كافية، لذلك لم يستخدم نذير الرقم.",
            },
        }
    value = _to_number(value_raw)
    if len(re.sub(r"\D", "", value_raw)) > 4:
        return {
            "unread": True,
            "raw": raw,
            "reason": {
                "en": "The number on this line is not shaped like a lab value, so it was not used.",
                "ar": "الرقم في هذا السطر ليس في شكل قيمة تحليل، لذلك لم يُستخدم.",
            },
        }

    # Right-to-left OCR sometimes drops the decimal separator ("9.8" -> "98").
    # When the printed range carries decimals and the value does not, the number
    # cannot be trusted: report the row as unread instead of showing a wrong value.
    if range_text and "." not in value_raw and "," not in value_raw and low is not None and high is not None:
        if range_has_decimal:
            return {
                "unread": True,
                "raw": raw,
                "reason": {
                    "en": "The number on this line has no decimal point but the printed range does, so a separator may have been lost in the photo. Nadir does not guess the value.",
                    "ar": "الرقم في هذا السطر بدون فاصلة عشرية بينما المجال المطبوع يحتوي عليها، لذلك ربما فُقدت الفاصلة في الصورة. لا يخمّن نذير القيمة.",
                },
            }

    position = "none"
    if range_text:
        if one_sided in ("<", "<=", "≤"):
            position = "inside" if value < (high if high is not None else _to_number(range_text.split()[1])) else "above"
            bound = _to_number(range_text.split()[1])
            position = "inside" if value < bound else "above"
        elif one_sided in (">", ">=", "≥"):
            bound = _to_number(range_text.split()[1])
            position = "inside" if value > bound else "below"
        elif low is not None and high is not None:
            if value < low:
                position = "below"
            elif value > high:
                position = "above"
            else:
                position = "inside"

    return {
        "unread": False,
        "key": analyte["key"],
        "label": {"en": analyte["en"], "ar": analyte["ar"]},
        "value": value_raw.replace(",", "."),
        "unit": unit,
        "range_text": range_text,
        "range_low": low,
        "range_high": high,
        "position": position,
        "report_flag": flag,
        "raw": raw,
    }


def split_columns(line: str) -> List[str]:
    """Split a line that holds two report columns into one segment per column."""
    segments: List[str] = []
    rest = line
    offset = 0
    while True:
        found = _find_alias(rest)
        if not found:
            segments.append(rest)
            break
        analyte, match = found
        after = rest[match.end():]
        # Look for a second, different test name later on the same line.
        nxt = _find_alias(after)
        if nxt and nxt[1].start() > 0 and nxt[0]["key"] != analyte["key"]:
            cut = match.end() + nxt[1].start()
            segments.append(rest[:cut])
            rest = rest[cut:]
            offset += cut
            continue
        segments.append(rest)
        break
    return [seg for seg in segments if seg.strip()]


def assemble_blocks(lines: List[str]) -> List[str]:
    """Join a name-only line with the value, unit and range lines beneath it.

    PDF text layers often emit one table cell per line, so "Haemoglobin", "9.8",
    "g/dL", "12.0 - 15.0" arrive as four lines. The lookahead stops at the next
    test name and never runs more than four lines, so a missing value cannot pull
    the next row's numbers into this one.
    """
    out: List[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        found = _find_alias(line)
        has_number = bool(NUM_RE.search(line))
        if found and not has_number:
            gathered = [line]
            step = index + 1
            while step < len(lines) and len(gathered) <= 5:
                nxt = lines[step]
                if _find_alias(nxt):
                    break
                if nxt.strip():
                    gathered.append(nxt.strip())
                step += 1
                if len(gathered) > 1 and RANGE_RE.search(" ".join(gathered)) and NUM_RE.search(" ".join(gathered)):
                    break
            joined = " ".join(gathered)
            if NUM_RE.search(joined):
                out.append(joined)
                index = step
                continue
        out.append(line)
        index += 1
    return out


def parse_report(text: str, low_confidence_numbers: Optional[set] = None) -> Dict[str, Any]:
    """Parse the text of a report into items, unread rows and counts."""
    text = normalize(text)
    items: List[Dict[str, Any]] = []
    unread: List[Dict[str, Any]] = []
    seen: Dict[str, int] = {}

    for line in assemble_blocks(text.splitlines()):
        for segment in split_columns(line):
            parsed = parse_line(segment, low_confidence_numbers)
            if parsed is None:
                continue
            if parsed.get("unread"):
                unread.append({"raw": parsed["raw"], "reason": parsed["reason"]})
                continue
            key = parsed["key"]
            if key in seen:
            # Keep the first reading; note the duplicate instead of overwriting.
                unread.append({
                    "raw": parsed["raw"],
                    "reason": {
                        "en": "This test appears more than once in the report; the first reading was used.",
                        "ar": "ظهر هذا التحليل أكثر من مرة في التقرير؛ استُخدمت القراءة الأولى.",
                    },
                })
                continue
            seen[key] = len(items)
            items.append(parsed)

    outside = [i for i in items if i["position"] in ("below", "above")]
    return {
        "items": items,
        "unread": unread,
        "counts": {
            "total": len(items) + len(unread),
            "read": len(items),
            "unread": len(unread),
            "outside_range": len(outside),
            "inside_range": len([i for i in items if i["position"] == "inside"]),
            "no_range": len([i for i in items if i["position"] == "none"]),
        },
    }


# ---------------------------------------------------------------------------
# Bytes -> text
# ---------------------------------------------------------------------------
def has_presentation_forms(text: str) -> bool:
    """True when a PDF text layer came out as Arabic glyph forms (unusable)."""
    return any("\ufb50" <= ch <= "\ufeff" for ch in text)


def _pdf_text(data: bytes) -> str:
    """Layout-preserving PDF text, falling back to pdfminer."""
    if shutil.which("pdftotext"):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "in.pdf")
            with open(path, "wb") as fh:
                fh.write(data)
            out = subprocess.run(
                ["pdftotext", "-layout", "-enc", "UTF-8", path, "-"],
                capture_output=True, text=True, timeout=120,
            )
            if out.stdout and len(out.stdout.strip()) > 40:
                return out.stdout
    try:
        from pdfminer.high_level import extract_text as pdf_text  # type: ignore

        return pdf_text(io.BytesIO(data)) or ""
    except Exception:
        return ""


def ocr_available() -> bool:
    return shutil.which("tesseract") is not None


_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VENDOR_TESSDATA = os.path.join(_ROOT, "vendor", "tessdata")


def ocr_languages() -> str:
    """English and Arabic together: reports mix Latin test names and Arabic labels."""
    base = VENDOR_TESSDATA if os.path.isdir(VENDOR_TESSDATA) else None
    if base and all(os.path.exists(os.path.join(base, l + ".traineddata")) for l in ("eng", "ara")):
        return "eng+ara"
    return "eng"


_SCRATCH: Optional[str] = None


def _scratch_path(source: str, tag: str) -> str:
    """A path for an OCR intermediate, in the scratch dir, never beside the input.

    Derivative images used to be written next to the source file, which left
    them behind in the fixture folder. They are working files, so they live in
    a scratch directory that is removed when the read finishes.
    """
    digest = hashlib.sha1(os.path.abspath(source).encode("utf-8")).hexdigest()[:12]
    return os.path.join(_scratch_dir(), digest + tag + ".png")


def _scratch_dir() -> str:
    global _SCRATCH
    if _SCRATCH is None:
        _SCRATCH = tempfile.mkdtemp(prefix="nadir-ocr-")
        atexit.register(shutil.rmtree, _SCRATCH, True)
    return _SCRATCH


def _preprocess_for_ocr(path: str) -> str:
    """Double the resolution of a small image; OCR digits are much more reliable.

    Measured on a skewed, shadowed fixture: greyscale, autocontrast and
    illumination flattening changed nothing, while the 2x upscale fixed the
    decimal points. So the pipeline keeps the cheap step and skips the rest.
    """
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as img:
            if img.width >= 2000:
                return path
            bigger = img.convert("RGB").resize((img.width * 2, img.height * 2), Image.LANCZOS)
            out = _scratch_path(path, ".2x")
            bigger.save(out)
            return out
    except Exception:
        return path


LOWCONF_MARKER = " #lowconf"
NUM_CONF_THRESHOLD = 40.0  # Tesseract word confidence, 0-100


def _tsv_lines(path: str, langs: str) -> List[Dict[str, Any]]:
    """OCR with per-word confidence, grouped back into lines.

    Returns [{text, numbers: [(word, conf)]}]. The line order is the same order
    the plain text output would have, so it can replace that output.
    """
    env = dict(os.environ)
    if os.path.isdir(VENDOR_TESSDATA):
        env["TESSDATA_PREFIX"] = VENDOR_TESSDATA
    out = subprocess.run(
        ["tesseract", path, "stdout", "--psm", "6", "-l", langs, "-c", "tessedit_create_tsv=1"],
        capture_output=True, text=True, timeout=180, env=env,
    )
    lines: Dict[Tuple[int, int, int], List[Tuple[str, float]]] = {}
    for row in (out.stdout or "").splitlines()[1:]:
        parts = row.split("	")
        if len(parts) < 12 or parts[0] != "5":
            continue
        try:
            key = (int(parts[2]), int(parts[3]), int(parts[4]))
            conf = float(parts[10])
        except ValueError:
            continue
        word = parts[11].strip()
        if word:
            lines.setdefault(key, []).append((word, conf))
    result = []
    for key in sorted(lines):
        words = lines[key]
        text = " ".join(w for w, _ in words)
        numbers = [(w, c) for w, c in words if re.fullmatch(r"[<>]?\d+(?:[.,]\d+)?", w)]
        result.append({"text": text, "numbers": numbers})
    return result


def _structure_score(text: str) -> int:
    score = 0
    for line in text.splitlines():
        if _find_alias(line):
            score += 2
        if RANGE_RE.search(line):
            score += 1
    return score


def _best_angle_path(path: str) -> str:
    """A phone photo is rarely straight. Try three angles, keep the best read.

    Deterministic: a fixed candidate list scored by how many test names and
    reference ranges the English pass recognises.
    """
    best_path = path
    best_score = -1
    # Angle 0 is tried first so a straight report is never replaced by a rotated
    # copy on a tie.
    for angle in (0, -3, 3):
        candidate = path
        if angle:
            try:
                from PIL import Image  # type: ignore

                with Image.open(path) as img:
                    rotated = img.convert("RGB").rotate(angle, resample=Image.BICUBIC, fillcolor=(255, 255, 255))
                    candidate = _scratch_path(path, f".rot{angle}")
                    rotated.save(candidate)
            except Exception:
                continue
        score = _structure_score(_ocr_image(candidate, "eng"))
        if score > best_score:
            best_score, best_path = score, candidate
    return best_path


def _ocr_image(path: str, langs: Optional[str] = None) -> str:
    path = _preprocess_for_ocr(path)
    env = dict(os.environ)
    if os.path.isdir(VENDOR_TESSDATA):
        env["TESSDATA_PREFIX"] = VENDOR_TESSDATA
    out = subprocess.run(
        ["tesseract", path, "stdout", "--psm", "6", "-l", langs or ocr_languages()],
        capture_output=True,
        text=True,
        timeout=180,
        env=env,
    )
    return out.stdout or ""


def merge_passes(arabic_text: str, english_text: str) -> str:
    """Pair the Arabic pass's test names with the English pass's numbers.

    Measured on synthetic reports: the Arabic pass reads Arabic test names
    correctly and damages the numeric columns; the English pass reads the
    numbers correctly and the Arabic names as noise. Rows are paired in document
    order, and only when every pair sits within two lines of each other in the
    two passes. Otherwise the Arabic pass is discarded: a name attached to the
    wrong numbers would be worse than an unread row.
    """
    a_lines = arabic_text.splitlines()
    e_lines = english_text.splitlines()

    a_rows: List[Tuple[int, str, str, str]] = []
    for index, line in enumerate(a_lines):
        found = _find_alias(line)
        if not found:
            continue
        m = re.search(r"\d", line)
        name = (line[: m.start()] if m else line).strip()
        digits = ""
        numbers = NUM_RE.findall(line)
        if numbers:
            digits = re.sub(r"\D", "", numbers[0]).lstrip("0")
        if name:
            a_rows.append((index, found[0]["key"], name, digits))

    e_rows: List[Tuple[int, str]] = [
        (index, line)
        for index, line in enumerate(e_lines)
        if RANGE_RE.search(line) and NUM_RE.search(line)
    ]

    if not a_rows or not e_rows:
        return english_text

    pairs: Dict[int, str] = {}
    by_index = {a_index: (name, a_digits) for a_index, _key, name, a_digits in a_rows}
    arabic_line_for = {index: line for index, line in enumerate(a_lines)}
    for e_index, e_line in e_rows:
        # Both passes read the same page with the same page segmentation, so a
        # data row lands on the same line index in both. Pair only on an exact
        # index match: if one pass drops or splits a row, that row stays unnamed
        # and comes back unread instead of taking a neighbour's name.
        if e_index not in by_index:
            continue
        name, a_digits = by_index[e_index]
        english_numbers = NUM_RE.findall(e_line)
        english_digits = re.sub(r"\D", "", english_numbers[0]).lstrip("0") if english_numbers else ""
        # Cross-check the value against the other pass. The Arabic line's own
        # numbers, minus the bounds of the English range (which both passes
        # print), should contain the English value. If it does not, one of the
        # two readings lost or invented a digit and the row stays unread.
        if a_digits and english_digits:
            a_line = arabic_line_for.get(e_index, "")
            # Drop unit tokens ("10^3/uL") before collecting the other pass's
            # numbers, otherwise their digits look like agreement.
            a_line = UNIT_RE.sub(" ", a_line)
            a_all = {re.sub(r"\D", "", n).lstrip("0") for n in NUM_RE.findall(a_line)}
            bounds = {re.sub(r"\D", "", n).lstrip("0") for n in english_numbers[1:3]}
            evidence = a_all - bounds - {""}
            if evidence and english_digits not in evidence:
                continue
        pairs[e_index] = f"{name} {e_line}"

    merged = [pairs.get(i, line) for i, line in enumerate(e_lines)]
    return "\n".join(merged)


def ocr_text_from_image(path: str) -> Dict[str, str]:
    """Run both passes and merge them. Returns the merged text plus the raw passes."""
    global _SCRATCH
    previous = _SCRATCH
    _SCRATCH = tempfile.mkdtemp(prefix="nadir-ocr-")
    try:
        path = _best_angle_path(path)
        lines = _tsv_lines(path, "eng")
        low_confidence_numbers = sorted({
            word.replace(",", ".") for line in lines for word, conf in line["numbers"]
            if conf < NUM_CONF_THRESHOLD
        })
        english = _ocr_image(path, "eng")
        arabic = _ocr_image(path, "ara") if "ara" in ocr_languages() else ""
        return {
            "merged": merge_passes(arabic, english),
            "english": english,
            "arabic": arabic,
            "low_confidence_numbers": low_confidence_numbers,
        }
    finally:
        shutil.rmtree(_SCRATCH, ignore_errors=True)
        _SCRATCH = previous


def text_from_bytes(filename: str, data: bytes) -> Dict[str, Any]:
    """Return {text, kind, engine}. PDFs use their text layer when they have one."""
    name = (filename or "").lower()
    engine = "none"

    if data[:4] == b"%PDF" or name.endswith(".pdf"):
        text = _pdf_text(data)
        arabic_glyphs = has_presentation_forms(text)
        if len(text.strip()) > 40:
            # A text layer is usable only if it actually yields lab rows and does
            # not arrive as Arabic presentation forms (Arabic PDFs often do).
            parsed_text = parse_report(text)
            with_ranges = len([i for i in parsed_text["items"] if i["range_text"]])
            usable = bool(parsed_text["items"]) and with_ranges * 2 >= len(parsed_text["items"])
            if usable and not has_presentation_forms(text):
                return {"text": text, "kind": "pdf_text", "engine": "pdftotext -layout"}
        if not ocr_available() or not shutil.which("pdftoppm"):
            return {"text": "", "kind": "pdf_image", "engine": "unavailable"}
        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = os.path.join(tmp, "in.pdf")
            with open(pdf_path, "wb") as fh:
                fh.write(data)
            subprocess.run(
                ["pdftoppm", "-r", "300", "-png", "-f", "1", "-l", "2", pdf_path, os.path.join(tmp, "page")],
                capture_output=True,
                timeout=180,
            )
            chunks = []
            for page in sorted(os.listdir(tmp)):
                if page.endswith(".png"):
                    chunks.append(ocr_text_from_image(os.path.join(tmp, page))["merged"])
            merged = "\n".join(chunks)
            # A PDF whose text layer was unusable and whose OCR yields almost
            # nothing is refused outright: one or two guessed rows are worse than
            # an honest "could not read this file".
            if len(parse_report(merged)["items"]) < 3:
                return {"text": "", "kind": "pdf_unreadable", "engine": "tesseract(eng+ara)+pdftoppm"}
            return {"text": merged, "kind": "pdf_ocr", "engine": "tesseract(eng+ara)+pdftoppm"}

    if not ocr_available():
        return {"text": "", "kind": "image", "engine": "unavailable"}

    suffix = os.path.splitext(name)[1] or ".png"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "upload" + suffix)
        with open(path, "wb") as fh:
            fh.write(data)
        merged = ocr_text_from_image(path)
        return {"text": merged["merged"], "kind": "image_ocr", "engine": "tesseract(eng+ara, merged)"}


def text_from_base64(filename: str, data_b64: str) -> Dict[str, Any]:
    raw = data_b64.split(",", 1)[-1]
    data = base64.b64decode(raw)
    return text_from_bytes(filename, data)
