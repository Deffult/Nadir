"""Desktop-first layout, phone mode, and a measured dark palette.

These tests are static: they read the files the browser loads, and they compute
WCAG contrast from the colour tokens rather than trusting that a dark theme
"looks fine".
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "app" / "static"

HTML = (STATIC / "index.html").read_text(encoding="utf-8")
CSS = (STATIC / "styles.css").read_text(encoding="utf-8")
APP = (STATIC / "app.js").read_text(encoding="utf-8")


def _block(text: str, start_marker: str) -> str:
    start = text.index(start_marker)
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i]
    raise AssertionError("unbalanced block")


def _tokens(block: str) -> dict:
    return dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})", block))


def _luminance(hex_colour: str) -> float:
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def _contrast(a: str, b: str) -> float:
    la, lb = _luminance(a), _luminance(b)
    high, low = max(la, lb), min(la, lb)
    return (high + 0.05) / (low + 0.05)


LIGHT = _tokens(_block(CSS, ":root {"))
DARK = _tokens(_block(CSS, "@media (prefers-color-scheme: dark)"))


def test_both_palettes_define_every_token():
    required = {"ink", "ink-soft", "paper", "card", "field", "line", "er", "er-soft",
                "call", "call-soft", "accent", "accent-ink", "on-accent"}
    assert required <= set(LIGHT), required - set(LIGHT)
    assert required <= set(DARK), required - set(DARK)
    # the dark palette is a different set of values, not the light one repeated
    assert DARK["paper"] != LIGHT["paper"]
    assert DARK["accent"] != LIGHT["accent"]


def test_body_text_pairs_meet_wcag_aa():
    pairs = [
        ("ink", "paper"), ("ink", "card"), ("ink-soft", "paper"), ("ink-soft", "card"),
        ("on-accent", "accent"), ("er", "er-soft"), ("call", "call-soft"),
        ("accent-ink", "card"), ("accent-ink", "paper"),
    ]
    failures = []
    for palette_name, palette in (("light", LIGHT), ("dark", DARK)):
        for fg, bg in pairs:
            ratio = _contrast(palette[fg], palette[bg])
            if ratio < 4.5:
                failures.append(f"{palette_name} {fg} on {bg}: {ratio:.2f}")
    assert not failures, failures


def test_dark_mode_follows_the_system():
    assert "@media (prefers-color-scheme: dark)" in CSS
    # no manual theme switch: the requirement is that the OS setting drives it
    assert "data-theme" not in HTML
    assert "themeToggle" not in HTML


def test_print_stays_a_white_sheet_in_dark_mode():
    print_block = _block(CSS, "@media print")
    assert "background: #fff" in print_block
    assert "color: #000" in print_block


def test_desktop_is_the_primary_layout():
    assert "max-width: 1150px" in CSS
    assert "@media (min-width: 1000px)" in CSS
    # the wide pass actually lays the screens out in columns
    desktop = _block(CSS, "@media (min-width: 1000px)")
    for selector in (".outcomes", ".modes", ".form-grid", ".result-grid", ".lab-list", ".review-grid"):
        assert selector in desktop, selector


def test_phone_mode_wraps_the_app_in_a_390_by_844_frame():
    assert 'id="appFrame"' in HTML
    assert 'id="modeToggle"' in HTML
    phone = _block(CSS, 'html[data-mode="phone"] body')
    assert "width: 390px" in _block(CSS, 'html[data-mode="phone"] .app')
    assert "height: 844px" in _block(CSS, 'html[data-mode="phone"] .app')


def test_phone_mode_persists_and_defaults_off():
    assert 'MODE_KEY = "nadir.mode"' in APP
    assert "localStorage.setItem(MODE_KEY" in APP
    assert "applyMode(storedMode())" in APP
    # no stored value means desktop
    assert 'mode === "phone" ? "phone" : "desktop"' in APP


def test_english_is_the_default_language():
    assert 'localStorage.getItem(LANG_KEY) || "en"' in APP
    assert '<html lang="en" dir="ltr">' in HTML


def test_review_screen_is_a_list_plus_detail_pane():
    assert 'id="reviewList"' in HTML
    assert 'id="reviewDetail"' in HTML
    review_js = (STATIC / "review.js").read_text(encoding="utf-8")
    assert "renderListItem" in review_js and "renderDetail" in review_js
    assert "function select(" in review_js


def test_question_rail_exists_and_tracks_answers():
    assert 'id="railProgress"' in HTML
    assert 'id="railSummary"' in HTML
    assert "function updateRail()" in APP
    assert 'addEventListener("change", updateRail)' in APP


def test_every_ui_string_exists_in_both_languages():
    """A chip or a tooltip that only exists in English is a localisation leak.

    Every t("key") call must resolve to a key that has both an en and an ar
    value. Rule ids, citations and OCR excerpts are not translated, so they are
    not in the copy table and never go through t().
    """
    import re as _re

    for name in ("app.js", "labs.js", "review.js", "voiceui.js"):
        src = (STATIC / name).read_text(encoding="utf-8")
        # only the copy table, not any other object literal in the file
        marker = next((m for m in ("var T = {", "var TEXT = {", "var VOICE_TEXT = {") if m in src), None)
        assert marker, name
        table_start = src.index(marker)
        table_end = src.index("\n  };", table_start)
        table = src[table_start:table_end]
        defined = {}
        for match in _re.finditer(r"\n    ([A-Za-z_]+): \{", table):
            start = match.start()
            nxt = _re.search(r"\n    [A-Za-z_]+: \{", table[match.end():])
            end = match.end() + nxt.start() if nxt else len(table)
            defined[match.group(1)] = table[start:end]
        used = set(_re.findall(r'\bt\("([A-Za-z_]+)"\)', src))
        missing = sorted(k for k in used if k not in defined)
        assert not missing, (name, missing)
        untranslated = sorted(k for k, body in defined.items() if "ar:" not in body)
        assert not untranslated, (name, untranslated)
