"""
Cover letter template: Abhishek Hingu's format (rebuilt from the Google Docs PDF).

Layout is FIXED. Only the JSON content changes (see data/cover_letter_infineon.json):
  - sender block top right (bold name, address, phone, email link)
  - recipient block left (bold)
  - date right (bold)
  - bold salutation, body paragraphs, closing, bold name
  - Arial-equivalent font, 11 pt body, 1-inch margins

Usage:
    python cover_letter.py data/cover_letter_infineon.json --company Infineon --check
    python cover_letter.py letter.json --letter      (US Letter instead of A4)
"""

import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer

try:
    from .common import (FONT, FONT_BOLD, INK, link, print_check, rich, roundtrip_check,
                        safe_filename)
except ImportError:
    from common import (FONT, FONT_BOLD, INK, link, print_check, rich, roundtrip_check,
                        safe_filename)

MARGIN = 72          # 1 inch, as in the original
TOP_MARGIN = 62
MAX_WORDS = 400      # warn above this

S = {
    "sender_name": ParagraphStyle("sender_name", fontName=FONT_BOLD, fontSize=12, leading=14.5,
                                  textColor=INK, alignment=TA_RIGHT),
    "sender": ParagraphStyle("sender", fontName=FONT, fontSize=11, leading=13.5,
                             textColor=INK, alignment=TA_RIGHT),
    "recipient": ParagraphStyle("recipient", fontName=FONT_BOLD, fontSize=11, leading=14,
                                textColor=INK, alignment=TA_LEFT),
    "date": ParagraphStyle("date", fontName=FONT_BOLD, fontSize=11, leading=14,
                           textColor=INK, alignment=TA_RIGHT),
    "salutation": ParagraphStyle("salutation", fontName=FONT_BOLD, fontSize=10.6, leading=14,
                                 textColor=INK),
    "body": ParagraphStyle("body", fontName=FONT, fontSize=11, leading=13.5,
                           textColor=INK, spaceAfter=12),
    "closing": ParagraphStyle("closing", fontName=FONT, fontSize=10.5, leading=13, textColor=INK),
    "closing_name": ParagraphStyle("closing_name", fontName=FONT_BOLD, fontSize=10.5, leading=13,
                                   textColor=INK),
}


def build(d):
    s = d["sender"]
    story = [Paragraph(escape(s["name"]), S["sender_name"])]
    for line in s.get("address_lines", []):
        story.append(Paragraph(escape(line), S["sender"]))
    if s.get("phone"):
        story.append(Paragraph(escape(s["phone"]), S["sender"]))
    if s.get("email"):
        story.append(Paragraph(link(f"mailto:{s['email']}", s["email"], "#0563C1"), S["sender"]))

    story += [Spacer(1, 2)]
    for line in d["recipient"]["lines"]:
        story.append(Paragraph(escape(line), S["recipient"]))

    story += [Spacer(1, 12), Paragraph(escape(d["date"]), S["date"]), Spacer(1, 13),
              Paragraph(escape(d.get("salutation", "Dear Hiring Team,")), S["salutation"]),
              Spacer(1, 10)]

    for p in d["paragraphs"]:
        story.append(Paragraph(rich(p), S["body"]))

    story += [Paragraph(escape(d.get("closing", "Yours sincerely")), S["closing"]),
              Spacer(1, 12),
              Paragraph(escape(s["name"]), S["closing_name"])]
    return story


def render(d: dict, out_path: str, page=A4) -> str:
    doc = BaseDocTemplate(out_path, pagesize=page,
                          title=f"{d['sender']['name']} - Cover Letter", author=d["sender"]["name"])
    frame = Frame(MARGIN, MARGIN, page[0] - 2 * MARGIN, page[1] - TOP_MARGIN - MARGIN,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="letter", frames=[frame])])
    doc.build(build(d))
    return out_path


def check(d: dict, pdf_path: str) -> dict:
    must = [d["sender"].get("email", ""), d["sender"].get("phone", "")] + d["paragraphs"]
    result = roundtrip_check(pdf_path, must, None, max_pages=1)
    words = sum(len(p.split()) for p in d["paragraphs"])
    if words > MAX_WORDS:
        result["problems"].append(f"{words} words in body (keep under {MAX_WORDS})")
        result["passed"] = False
    result["words"] = words
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("data", help="cover letter JSON")
    ap.add_argument("-o", "--out")
    ap.add_argument("--company", help="added to the file name, e.g. Infineon")
    ap.add_argument("--letter", action="store_true", help="US Letter page instead of A4")
    ap.add_argument("--check", action="store_true", help="run ATS round-trip test")
    a = ap.parse_args()

    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    out = a.out or safe_filename(data["sender"]["name"], "Cover_Letter", a.company)
    render(data, out, LETTER if a.letter else A4)
    print(f"PDF: {out}")
    if a.check:
        r = check(data, out)
        print_check(r)
        print(f"Body words: {r['words']}")
