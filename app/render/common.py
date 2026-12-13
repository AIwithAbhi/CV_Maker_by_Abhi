"""Shared pieces for the CV and cover letter templates: fonts, colours, text helpers, ATS check."""

import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ---------------------------------------------------------------- fonts
# Liberation Sans = free font with the same metrics as Arial (what the Google Docs
# originals use). Embedded TTFs extract cleanly, so bullets/symbols survive ATS parsing.
FONT_DIR = Path(__file__).parent / "fonts"
_files = {
    "Sans": "LiberationSans-Regular.ttf",
    "Sans-Bold": "LiberationSans-Bold.ttf",
    "Sans-Italic": "LiberationSans-Italic.ttf",
    "Sans-BoldItalic": "LiberationSans-BoldItalic.ttf",
}
for name, file in _files.items():
    pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / file)))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold",
                              italic="Sans-Italic", boldItalic="Sans-BoldItalic")

FONT, FONT_BOLD, FONT_ITALIC = "Sans", "Sans-Bold", "Sans-Italic"

# ---------------------------------------------------------------- colours (sampled from the originals)
NAVY = colors.HexColor("#1A2A48")   # name + section headings
RULE_BLUE = colors.HexColor("#2361EB")  # lines under section headings
LINK_BLUE = colors.HexColor("#0000FF")  # CV contact links
LETTER_LINK = colors.HexColor("#0563C1")  # cover letter email link
INK = colors.black
GREY = colors.HexColor("#555555")


# ---------------------------------------------------------------- text helpers
def rich(text: str) -> str:
    """Escape for ReportLab, then **bold** -> <b>bold</b>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(text or ""))


def plain(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text or "")


def link(url: str, label: str, color: str = "#0000FF") -> str:
    href = url if re.match(r"^(https?:|mailto:)", url) else f"https://{url}"
    return f'<a href="{escape(href)}" color="{color}"><u>{escape(label)}</u></a>'


def safe_filename(*parts: str) -> str:
    words = []
    for p in parts:
        if p:
            words.append(re.sub(r"[^A-Za-z0-9]+", "_", p).strip("_"))
    return "_".join(words) + ".pdf"


# ---------------------------------------------------------------- ATS round-trip check
def roundtrip_check(pdf_path: str, must_contain: list[str], ordered: list[str] | None = None,
                    max_pages: int = 2) -> dict:
    """Read the PDF back like an ATS would.
    must_contain: strings that must be found (bullets, email, phone...).
    ordered: strings that must appear in this order (section headings)."""
    import pdfplumber

    with pdfplumber.open(pdf_path) as pdf:
        pages = len(pdf.pages)
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)

    norm = lambda s: re.sub(r"\s+", " ", plain(s)).strip().lower()
    flat = norm(text)
    problems = []

    if "(cid:" in text:
        problems.append("Unmapped glyphs '(cid:..)' found: a symbol won't parse in ATS")
    for s in must_contain:
        probe = norm(s)[:60]  # line wraps keep order, so the first 60 chars must match
        if probe and probe not in flat:
            problems.append(f"Not found intact: {plain(s)[:70]}")
    if ordered:
        pos = [flat.find(norm(h)) for h in ordered]
        for h, p in zip(ordered, pos):
            if p < 0:
                problems.append(f"Heading missing: {h}")
        found = [p for p in pos if p >= 0]
        if found != sorted(found):
            problems.append("Headings are out of order in extracted text")
    if pages > max_pages:
        problems.append(f"{pages} pages (max {max_pages})")

    return {"pages": pages, "passed": not problems, "problems": problems}


def print_check(result: dict):
    print(f"Pages: {result['pages']}  |  ATS round-trip: {'PASS' if result['passed'] else 'FAIL'}")
    for p in result["problems"]:
        print("  -", p)
