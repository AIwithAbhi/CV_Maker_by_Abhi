"""Fetch company pages and extract a structured CompanyProfile via Claude."""
from __future__ import annotations

import json
import os
import re
from typing import List, Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field

# imported lazily inside extract_company_profile to avoid circular imports

MAX_CHARS = 15000
TIMEOUT = 15
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
STRIP_TAGS = ["script", "style", "nav", "footer", "header", "noscript", "svg", "aside"]


class CompanyProfile(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    what_they_build: Optional[str] = None
    target_customers: Optional[str] = None
    values: List[str] = Field(default_factory=list)
    tech_stack: List[str] = Field(default_factory=list)
    tone: Optional[str] = Field(default=None, description="formal | startup-casual | technical | corporate")
    one_specific_hook: Optional[str] = None


def _clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(STRIP_TAGS):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)


def _fetch_one(url: str) -> Optional[str]:
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException:
        return None
    if "text/html" not in resp.headers.get("Content-Type", ""):
        return None
    return _clean_html(resp.text)


def fetch_company_text(url: str) -> str:
    """Fetch main page plus /about and /careers on the same domain (best effort)."""
    if not url:
        return ""
    main = _fetch_one(url)
    if main is None:
        raise RuntimeError(f"Failed to fetch {url}")
    parts = [main]
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    for path in ("/about", "/about-us", "/careers", "/jobs"):
        if sum(len(p) for p in parts) >= MAX_CHARS:
            break
        extra = _fetch_one(urljoin(base, path))
        if extra:
            parts.append(f"\n--- {path} ---\n{extra}")
    combined = "\n".join(parts)
    if len(combined) > MAX_CHARS:
        combined = combined[:MAX_CHARS] + "\n...[truncated]"
    return combined


def _strip_fences(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1).strip()
    return text


def extract_company_profile(text: str, model: str = "claude-haiku-5-5") -> CompanyProfile:
    """Call Claude to extract a structured CompanyProfile. Retry once on bad JSON."""
    if not text:
        return CompanyProfile()
    from ..llm.client import get_client

    client = get_client()
    system = (
        "You extract a structured company profile from website text. "
        "Use ONLY information present in the text. If a field is not supported by "
        "the text, return null or an empty list. Never guess. "
        "Return ONLY valid JSON matching this schema: "
        '{"name":str|null,"industry":str|null,"what_they_build":str|null,'
        '"target_customers":str|null,"values":[str],"tech_stack":[str],'
        '"tone":"formal"|"startup-casual"|"technical"|"corporate"|null,'
        '"one_specific_hook":str|null}.'
    )
    user = f"WEBSITE TEXT:\n{text}"
    last_err = None
    for attempt in range(2):
        msg = client.messages.create(
            model=os.getenv("COMPANY_MODEL", model),
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        raw = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")
        try:
            data = json.loads(_strip_fences(raw))
            return CompanyProfile.model_validate(data)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            # retry with a stricter reminder
            user = (
                f"Your previous output was invalid JSON ({exc}). "
                "Return ONLY valid JSON, no prose. WEBSITE TEXT:\n" + text
            )
    raise RuntimeError(f"Failed to extract CompanyProfile: {last_err}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m app.fetch.company <url>")
        sys.exit(1)
    url = sys.argv[1]
    txt = fetch_company_text(url)
    prof = extract_company_profile(txt)
    print(prof.model_dump_json(indent=2))