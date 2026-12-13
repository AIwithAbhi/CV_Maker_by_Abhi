"""Backwards-compatible wrapper around app.fetch.company."""
from __future__ import annotations

from .company import fetch_company_text


def fetch_company_page(url: str, timeout: int = 15, max_chars: int = 6000) -> str:
    return fetch_company_text(url)[:max_chars]


def fetch_company_profile(url: str) -> str:
    if not url:
        return ""
    return fetch_company_text(url)