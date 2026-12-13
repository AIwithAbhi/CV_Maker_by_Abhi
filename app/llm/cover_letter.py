"""Generate a cover letter from a TailoredCV + JD + company profile."""
from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Any

from ..fetch.company import CompanyProfile
from ..llm.client import get_client
from ..llm.jd_parser import JDProfile
from ..schema.models import CoverLetterData, TailoredCV


def _strip_fences(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1).strip()
    return text


def _load_system_prompt() -> str:
    p = Path(__file__).parent / "prompts" / "cover_letter_system.md"
    return p.read_text(encoding="utf-8")


def generate_cover_letter(
    tailored_cv: TailoredCV,
    jd: JDProfile,
    company: CompanyProfile,
    model: str = "claude-sonnet-5-5",
) -> CoverLetterData:
    client = get_client()
    system = _load_system_prompt()
    user = (
        "TAILORED CV (JSON):\n" + tailored_cv.model_dump_json(indent=2)
        + "\n\nJOB DESCRIPTION (JSON):\n" + jd.model_dump_json(indent=2)
        + "\n\nCOMPANY PROFILE (JSON):\n" + company.model_dump_json(indent=2)
        + f"\n\nToday's date: {date.today().isoformat()}\n"
        + "\nReturn JSON with shape:\n"
        "{\n"
        '  "sender": {"name":str,"address_lines":[str],"phone":str|null,"email":str|null},\n'
        '  "recipient": {"lines":[str]},\n'
        '  "date": str,\n'
        '  "salutation": str,\n'
        '  "paragraphs": [str],\n'
        '  "closing": str\n'
        "}\n"
        "Use sender details from the CV contact. Recipient lines from company. Output JSON only."
    )
    last_err = None
    for attempt in range(2):
        msg = client.messages.create(
            model=os.getenv("COVER_LETTER_MODEL", model),
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        raw = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")
        try:
            data = json.loads(_strip_fences(raw))
            return CoverLetterData.model_validate(data)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            user = f"Previous output invalid: {exc}\nFix and return ONLY valid JSON.\n" + user
    raise RuntimeError(f"Failed to generate cover letter: {last_err}")