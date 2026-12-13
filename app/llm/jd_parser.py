"""Parse a job description into a structured JDProfile via Claude."""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class JDProfile(BaseModel):
    job_title: Optional[str] = None
    seniority: Optional[str] = None
    must_have_skills: List[str] = Field(default_factory=list)
    nice_to_have_skills: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    keyword_synonyms: Dict[str, List[str]] = Field(default_factory=dict)


def _strip_fences(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1).strip()
    return text


def parse_jd(jd_text: str, model: str = "claude-haiku-5-5") -> JDProfile:
    from ..llm.client import get_client

    if not jd_text or not jd_text.strip():
        return JDProfile()

    client = get_client()
    system = (
        "You parse a job description into structured JSON. "
        "Rules: copy terms EXACTLY as written in the JD; do not paraphrase keywords. "
        "must_have_skills and nice_to_have_skills: exact wording from the JD. "
        "keywords: important ATS terms, exact spelling from the JD, including tools, "
        "methods and domain terms. keyword_synonyms: map each keyword to common "
        "variants (e.g. \"JavaScript\": [\"JS\"]). "
        "Return ONLY valid JSON with keys: job_title, seniority, must_have_skills, "
        "nice_to_have_skills, responsibilities, keywords, keyword_synonyms."
    )
    user = f"JOB DESCRIPTION:\n{jd_text}"
    msg = client.messages.create(
        model=os.getenv("JD_MODEL", model),
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    raw = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")
    data = json.loads(_strip_fences(raw))
    return JDProfile.model_validate(data)