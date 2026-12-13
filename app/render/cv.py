"""
CV template: Abhishek Hingu's format (rebuilt from the Google Docs PDF).

Layout is FIXED. Only the JSON content changes, so the tailoring step
(Claude) outputs a JSON in the same shape as data/abhishek_cv.json.

  - A4, single column, Arial-equivalent font (embedded Liberation Sans)
  - centred NAME (navy, underlined) + one contact line with links
  - section headings: navy bold + blue rule underneath
  - role line: Title (bold) | Org (italic) | Location (grey) ........ dates (bold, right)
  - **double asterisks** in any text = bold (use for numbers/results)

Usage:
    python cv.py data/abhishek_cv.json --check
    python cv.py tailored.json --company "Phlair" -o out.pdf
"""

import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, Frame, HRFlowable, KeepTogether,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

try:
    from .common import (FONT, FONT_BOLD, GREY, INK, NAVY, RULE_BLUE, link, plain,
                        print_check, rich, roundtrip_check, safe_filename)
except ImportError:
    from common import (FONT, FONT_BOLD, GREY, INK, NAVY, RULE_BLUE, link, plain,
                        print_check, rich, roundtrip_check, safe_filename)

# ---------------------------------------------------------------- page geometry
PAGE = A4
MARGIN_L = MARGIN_R = 24
MARGIN_T, MARGIN_B = 14, 18
WIDTH = PAGE[0] - MARGIN_L - MARGIN_R
MAX_PAGES = 2

# ---------------------------------------------------------------- headings (ATS-standard words)
HEADINGS = {
    "profile": "Profile",
    "competencies": "Core Competencies",
    "experience": "Work Experience",
    "education": "Education",
    "certifications": "Certifications",
}
SECTION_ORDER = ["profile", "competencies", "experience", "education", "certifications"]

EXPERIENCE_BULLET = "●"   # as in the original
OTHER_BULLET = "•"         # education + certifications in the original

# ---------------------------------------------------------------- styles
S = {
    "name": ParagraphStyle("name", fontName=FONT_BOLD, fontSize=14, leading=17,
                           textColor=NAVY, alignment=TA_CENTER),
    "contact": ParagraphStyle("contact", fontName=FONT, fontSize=8, leading=11,
                              textColor=INK, alignment=TA_CENTER, spaceBefore=4),
    "heading": ParagraphStyle("heading", fontName=FONT_BOLD, fontSize=12, leading=15,
                              textColor=NAVY, leftIndent=6, spaceBefore=10),
    "profile": ParagraphStyle("profile", fontName=FONT, fontSize=9.8, leading=12.2,
                              textColor=INK, alignment=TA_JUSTIFY, leftIndent=4, rightIndent=2),
    "comp_label": ParagraphStyle("comp_label", fontName=FONT_BOLD, fontSize=9.5, leading=12.5, textColor=INK),
    "comp_value": ParagraphStyle("comp_value", fontName=FONT, fontSize=9.5, leading=12.5, textColor=INK),
    "role": ParagraphStyle("role", fontName=FONT_BOLD, fontSize=10.5, leading=13.5, textColor=INK),
    "date": ParagraphStyle("date", fontName=FONT_BOLD, fontSize=9.5, leading=13.5,
                           textColor=INK, alignment=TA_RIGHT),
    "bullet": ParagraphStyle("bullet", fontName=FONT, fontSize=9.5, leading=12,
                             textColor=INK, leftIndent=20, bulletIndent=9, spaceBefore=1.8,
                             bulletFontName=FONT, bulletFontSize=8),
}


# ---------------------------------------------------------------- building blocks
def heading(key):
    return [
        Paragraph(HEADINGS[key], S["heading"]),
        HRFlowable(width="100%", thickness=0.9, color=RULE_BLUE, spaceBefore=3, spaceAfter=6),
    ]


def role_line(title, org, location, start, end):
    """Title | Org | Location ............ start – end (single-row table keeps ATS reading order)."""
    left = f"{escape(title)}"
    if org:
        left += f" <font name='{FONT}' size='9.5'>|</font> <i><font name='Sans-Italic' size='9.5'>{escape(org)}</font></i>"
    if location:
        left += f" <font name='{FONT}' size='9.5' color='#555555'>| {escape(location)}</font>"
    dates = f"{start} – {end}" if start else end
    t = Table([[Paragraph(left, S["role"]), Paragraph(escape(dates), S["date"])]],
              colWidths=[WIDTH * 0.78, WIDTH * 0.22])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (0, 0), 4),
        ("LEFTPADDING", (1, 0), (1, 0), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    return t


def bullet_list(items, char):
    return [Paragraph(rich(b["text"] if isinstance(b, dict) else b), S["bullet"], bulletText=char)
            for b in items]


# ---------------------------------------------------------------- sections
def build_header(d):
    c = d.get("contact", {})
    parts = []
    if c.get("location"):
        parts.append(escape(c["location"]))
    if c.get("phone"):
        parts.append(f"<font color='#0000FF'>{escape(c['phone'])}</font>")
    if c.get("email"):
        parts.append(link(f"mailto:{c['email']}", c["email"]))
    for l in c.get("links", []):
        parts.append(link(l["url"], l["label"]))
    return [
        Paragraph(f"<u>{escape(d['name'].upper())}</u>", S["name"]),
        Paragraph(" | ".join(parts), S["contact"]),
    ]


def build_profile(d):
    if not d.get("profile"):
        return []
    return heading("profile") + [Paragraph(rich(d["profile"]), S["profile"])]


def build_competencies(d):
    rows = d.get("competencies") or []
    if not rows:
        return []
    data = [[Paragraph(escape(r["label"]) + ":", S["comp_label"]),
             Paragraph(rich(r["value"]), S["comp_value"])] for r in rows]
    t = Table(data, colWidths=[128, WIDTH - 128])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (0, -1), 4),
        ("LEFTPADDING", (1, 0), (1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0.5),
    ]))
    return heading("competencies") + [t]


def build_experience(d):
    jobs = d.get("experience") or []
    if not jobs:
        return []
    out = heading("experience")
    for i, j in enumerate(jobs):
        block = [role_line(j["title"], j.get("org"), j.get("location"), j.get("start"), j["end"]),
                 Spacer(1, 2)]
        block += bullet_list(j.get("bullets", []), EXPERIENCE_BULLET)
        if i < len(jobs) - 1:
            block.append(Spacer(1, 7))
        out.append(KeepTogether(block))
    return out


def build_education(d):
    edu = d.get("education") or []
    if not edu:
        return []
    out = heading("education")
    for i, e in enumerate(edu):
        block = [role_line(e["degree"], e.get("school"), e.get("location"), e.get("start"), e["end"]),
                 Spacer(1, 2)]
        block += bullet_list(e.get("bullets", []), OTHER_BULLET)
        if i < len(edu) - 1:
            block.append(Spacer(1, 5))
        out.append(KeepTogether(block))
    return out


def build_certifications(d):
    certs = d.get("certifications") or []
    if not certs:
        return []
    return heading("certifications") + bullet_list(certs, OTHER_BULLET)


BUILDERS = {
    "profile": build_profile,
    "competencies": build_competencies,
    "experience": build_experience,
    "education": build_education,
    "certifications": build_certifications,
}


# ---------------------------------------------------------------- render
def render(d: dict, out_path: str) -> str:
    doc = BaseDocTemplate(out_path, pagesize=PAGE,
                          title=f"{d['name']} - CV", author=d["name"])
    frame = Frame(MARGIN_L, MARGIN_B, WIDTH, PAGE[1] - MARGIN_T - MARGIN_B,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="cv", frames=[frame])])
    story = build_header(d)
    for key in (d.get("section_order") or SECTION_ORDER):
        story += BUILDERS[key](d)
    doc.build(story)
    return out_path


def check(d: dict, pdf_path: str) -> dict:
    must = [d["contact"].get("email", ""), d["contact"].get("phone", "")]
    for sec in ("experience", "education"):
        for item in d.get(sec, []):
            must += [b["text"] for b in item.get("bullets", [])]
    order = [HEADINGS[k] for k in (d.get("section_order") or SECTION_ORDER) if d.get(k)]
    return roundtrip_check(pdf_path, must, order, MAX_PAGES)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("data", help="CV JSON")
    ap.add_argument("-o", "--out")
    ap.add_argument("--company", help="added to the file name, e.g. Phlair")
    ap.add_argument("--check", action="store_true", help="run ATS round-trip test")
    a = ap.parse_args()

    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    out = a.out or safe_filename(data["name"], "CV", a.company)
    render(data, out)
    print(f"PDF: {out}")
    if a.check:
        print_check(check(data, out))
