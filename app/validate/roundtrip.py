"""Round-trip check: read the PDF back and verify content survived."""
from __future__ import annotations

import re
from typing import Any, Dict, List

import pdfplumber

from ..render.cv import HEADINGS


def _to_dict(obj: Any) -> Dict[str, Any]:
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if isinstance(obj, dict):
        return obj
    return {}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip().lower()


def roundtrip(pdf_path: str, tailored_cv: Any) -> Dict[str, Any]:
    cv = _to_dict(tailored_cv)
    problems: List[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        pages = len(pdf.pages)
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)
    flat = _norm(text)

    # unmapped glyphs
    if "(cid:" in text:
        problems.append("Unmapped glyphs '(cid:..)' found")

    # headings in order
    expected = []
    for key in (cv.get("section_order") or ["profile", "competencies", "experience", "education", "certifications"]):
        if cv.get(key):
            expected.append(HEADINGS.get(key, key))
    positions = []
    for h in expected:
        pos = flat.find(_norm(h))
        positions.append(pos)
        if pos < 0:
            problems.append(f"Heading missing: {h}")
    found = [p for p in positions if p >= 0]
    if found != sorted(found):
        problems.append("Headings are out of order in extracted text")

    # bullets
    bullets: List[str] = []
    for sec in ("experience", "education"):
        for item in cv.get(sec, []) or []:
            for b in item.get("bullets", []) or []:
                bullets.append(b.get("text") if isinstance(b, dict) else str(b))
    for b in bullets:
        probe = _norm(b)[:60]
        if probe and probe not in flat:
            problems.append(f"Bullet not found intact: {b[:70]}")

    # contact
    contact = cv.get("contact", {}) or {}
    if contact.get("email") and _norm(contact["email"]) not in flat:
        problems.append(f"Email not found: {contact['email']}")
    if contact.get("phone") and _norm(contact["phone"]) not in flat:
        problems.append(f"Phone not found: {contact['phone']}")

    if pages > 2:
        problems.append(f"{pages} pages (max 2)")

    return {"passed": not problems, "problems": problems, "pages": pages}