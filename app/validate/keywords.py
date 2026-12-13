"""Keyword coverage scoring against a JD."""
from __future__ import annotations

import json
from typing import Any, Dict, List

from rapidfuzz import fuzz


def _to_dict(cv: Any) -> Dict[str, Any]:
    if hasattr(cv, "model_dump"):
        return cv.model_dump()
    if isinstance(cv, dict):
        return cv
    return {}


def _cv_text(cv: Any) -> str:
    return json.dumps(_to_dict(cv), ensure_ascii=False).lower()


def keyword_score(cv: Any, jd: Any) -> Dict[str, Any]:
    """Return {score_percent, matched, missing} for cv vs jd.

    Synonyms from jd.keyword_synonyms count as matches.
    """
    jd_dict = jd.model_dump() if hasattr(jd, "model_dump") else (jd if isinstance(jd, dict) else {})
    keywords: List[str] = jd_dict.get("keywords") or []
    synonyms: Dict[str, List[str]] = jd_dict.get("keyword_synonyms") or {}

    text = _cv_text(cv)
    matched: List[str] = []
    missing: List[str] = []
    for kw in keywords:
        variants = [kw] + (synonyms.get(kw) or [])
        if any(str(v).lower() in text for v in variants):
            matched.append(kw)
        else:
            missing.append(kw)

    score = (len(matched) / len(keywords) * 100.0) if keywords else 0.0
    return {
        "score_percent": round(score, 1),
        "matched": matched,
        "missing": missing,
    }