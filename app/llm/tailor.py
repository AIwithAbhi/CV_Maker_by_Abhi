"""Orchestrate Claude tailoring calls and parse/validate JSON output."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict

from ..fetch.company import CompanyProfile
from ..schema.models import TailoredCV
from ..schema.profile import MasterProfile
from .client import get_client
from .jd_parser import JDProfile


def _strip_fences(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1).strip()
    return text


def _load_system_prompt() -> str:
    p = Path(__file__).parent / "prompts" / "tailor_system.md"
    return p.read_text(encoding="utf-8")


def _tailored_cv_schema() -> str:
    return (
        "Return JSON with this shape:\n"
        "{\n"
        '  "name": str,\n'
        '  "contact": {"location":str|null,"phone":str|null,"email":str|null,"links":[{"label":str,"url":str}]},\n'
        '  "headline": str|null,\n'
        '  "profile": str|null,   // 2-3 line summary\n'
        '  "competencies": [{"label":str,"value":str}],\n'
        '  "experience": [{"id":str|null,"title":str,"org":str|null,"location":str|null,"start":str|null,"end":str,"bullets":[{"id":str,"source_id":str,"text":str}]}],\n'
        '  "education": [{"id":str|null,"degree":str,"school":str|null,"location":str|null,"start":str|null,"end":str,"bullets":[{"id":str,"source_id":str,"text":str}]}],\n'
        '  "certifications": [str],\n'
        '  "section_order": ["profile","competencies","experience","education","certifications"] or null,\n'
        '  "gaps": [str],\n'
        '  "changes": [{"field":str,"before":str|null,"after":str|null,"reason":str|null}]\n'
        "}\n"
    )


def tailor_cv(
    profile: MasterProfile,
    jd: JDProfile,
    company: CompanyProfile,
    model: str = "claude-sonnet-5-5",
    feedback: list[str] | None = None,
) -> TailoredCV:
    client = get_client()
    system = _load_system_prompt()
    user = (
        "MASTER PROFILE (JSON, source of truth):\n"
        + profile.model_dump_json(indent=2)
        + "\n\nJOB DESCRIPTION PROFILE (JSON):\n"
        + jd.model_dump_json(indent=2)
        + "\n\nCOMPANY PROFILE (JSON):\n"
        + company.model_dump_json(indent=2)
        + "\n\n" + _tailored_cv_schema()
        + "\nTailor now. Output JSON only."
    )
    if feedback:
        user += "\n\nPREVIOUS ATTEMPT VIOLATIONS (fix these):\n" + "\n".join(f"- {v}" for v in feedback)
    last_err = None
    for attempt in range(2):
        msg = client.messages.create(
            model=os.getenv("TAILOR_MODEL", model),
            max_tokens=4096,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        raw = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")
        try:
            data = json.loads(_strip_fences(raw))
            return TailoredCV.model_validate(data)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            user = (
                f"Your previous output failed validation: {exc}\n"
                "Fix and return ONLY valid JSON matching the schema.\n"
                + user
            )
    raise RuntimeError(f"Failed to tailor CV: {last_err}")


def tailor_cover_letter(master: Dict[str, Any], jd: str, company_url: str = "") -> Dict[str, Any]:
    """Legacy cover-letter tailoring (text in/out)."""
    from .prompts import COVER_LETTER_SYSTEM, COVER_LETTER_USER_TEMPLATE
    from ..fetch.company_fetcher import fetch_company_profile

    company_text = fetch_company_profile(company_url)
    user = COVER_LETTER_USER_TEMPLATE.format(
        master_json=json.dumps(master, indent=2, ensure_ascii=False),
        jd=jd,
        company_url=company_url or "(none)",
        company_text=company_text or "(no company page fetched)",
    )
    client = get_client()
    msg = client.messages.create(
        model=get_model() if False else os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5"),
        max_tokens=2048,
        system=COVER_LETTER_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    raw = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")
    from ..schema.models import CoverLetterData

    data = json.loads(_strip_fences(raw))
    return CoverLetterData.model_validate(data).model_dump()