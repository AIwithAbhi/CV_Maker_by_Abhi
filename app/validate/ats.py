"""ATS validation: round-trip + rule checks."""
from __future__ import annotations

import os
import re
from typing import Any, Dict, List

from ..render.common import print_check, roundtrip_check


STANDARD_HEADINGS = {"Profile", "Core Competencies", "Work Experience", "Education", "Certifications"}
DATE_RE = re.compile(r"^\d{2}/\d{4}$")


def _to_dict(obj: Any) -> Dict[str, Any]:
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if isinstance(obj, dict):
        return obj
    return {}


def ats_check_cv(cv_data: Any, pdf_path: str) -> Dict[str, Any]:
    cv = _to_dict(cv_data)
    must = []
    if cv.get("contact", {}).get("email"):
        must.append(cv["contact"]["email"])
    if cv.get("contact", {}).get("phone"):
        must.append(cv["contact"]["phone"])
    for sec in ("experience", "education"):
        for item in cv.get(sec, []) or []:
            for b in item.get("bullets", []) or []:
                must.append(b["text"] if isinstance(b, dict) else b)
    order = None
    if cv.get("section_order"):
        from ..render.cv import HEADINGS
        order = [HEADINGS[k] for k in cv["section_order"] if k in HEADINGS and cv.get(k)]
    return roundtrip_check(pdf_path, must, order, max_pages=2)


def ats_check_cover_letter(cl_data: Any, pdf_path: str) -> Dict[str, Any]:
    cl = _to_dict(cl_data)
    must = []
    s = cl.get("sender", {})
    if s.get("email"):
        must.append(s["email"])
    if s.get("phone"):
        must.append(s["phone"])
    must += cl.get("paragraphs", []) or []
    return roundtrip_check(pdf_path, must, None, max_pages=1)


def ats_rule_checks(cv_data: Any, pdf_path: str = "", filename: str = "", max_pages: int = 2) -> List[str]:
    """Rule-based ATS checks. Returns list of violations."""
    cv = _to_dict(cv_data)
    violations: List[str] = []

    # standard section headings present (no empty sections)
    headings_used = []
    for key in (cv.get("section_order") or ["profile", "competencies", "experience", "education", "certifications"]):
        if cv.get(key):
            headings_used.append(key)
    # map to standard heading words
    from ..render.cv import HEADINGS
    for key in headings_used:
        if key in HEADINGS and HEADINGS[key] not in STANDARD_HEADINGS:
            violations.append(f"Non-standard heading: {HEADINGS.get(key, key)}")

    # no empty sections: if a section key present but empty list/None -> skip (not violation),
    # but if section_order lists it and data missing -> violation
    for key in (cv.get("section_order") or []):
        if key in ("profile", "competencies", "experience", "education", "certifications"):
            val = cv.get(key)
            if val is None or val == [] or val == "":
                violations.append(f"Empty section in section_order: {key}")

    # consistent date format: start/end should be MM/YYYY
    for sec in ("experience", "education"):
        for item in cv.get(sec, []) or []:
            for field in ("start", "end"):
                v = item.get(field)
                if v and v not in ("Present",) and not DATE_RE.match(str(v)):
                    violations.append(f"Inconsistent date format: {v}")

    # page count within limit
    if pdf_path:
        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                if len(pdf.pages) > max_pages:
                    violations.append(f"{len(pdf.pages)} pages (max {max_pages})")
        except Exception:  # noqa: BLE001
            pass

    # file name format Firstname-Lastname-JobTitle.pdf
    if filename:
        base = os.path.basename(filename)
        if not re.match(r"^[A-Za-z]+-[A-Za-z]+-.+\.pdf$", base):
            violations.append(f"File name not in 'Firstname-Lastname-JobTitle.pdf' format: {base}")

    return violations


def ats_check(cv_data: Any, pdf_path: str = "", filename: str = "") -> List[str]:
    """Convenience: rule checks only."""
    return ats_rule_checks(cv_data, pdf_path, filename)