"""Truth checks: tailored CV must trace back to the master profile."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from rapidfuzz import fuzz, process


def _to_dict(obj: Any) -> Dict[str, Any]:
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if isinstance(obj, dict):
        return obj
    return {}


def _master_bullet_ids(master: Dict[str, Any]) -> set:
    ids: set = set()
    for sec in ("experience", "education", "projects"):
        for item in master.get(sec, []) or []:
            for b in item.get("bullets", []) or []:
                if isinstance(b, dict) and b.get("id"):
                    ids.add(b["id"])
    return ids


def _master_skills(master: Dict[str, Any]) -> List[str]:
    skills: List[str] = []
    for g in master.get("skills", []) or []:
        if isinstance(g, dict):
            skills += [str(x) for x in (g.get("items") or [])]
        else:
            skills.append(str(g))
    for exp in master.get("experience", []) or []:
        skills += [str(x) for x in (exp.get("tech") or [])]
    skills += [str(x) for x in (master.get("certifications") or [])]
    # competencies (if present)
    for c in master.get("competencies", []) or []:
        if isinstance(c, dict) and c.get("value"):
            skills += [x.strip() for x in str(c["value"]).split(",")]
    return [s for s in skills if s.strip()]


def _numbers(text: str) -> set:
    # extract digit groups (including decimals)
    return set(re.findall(r"\d+(?:\.\d+)?", text or ""))


def truth_check(tailored: Any, master: Any) -> List[str]:
    t = _to_dict(tailored)
    m = _to_dict(master)
    violations: List[str] = []

    master_ids = _master_bullet_ids(m)
    master_skills = _master_skills(m)

    # 1. source_id existence
    for sec in ("experience", "education"):
        for item in t.get(sec, []) or []:
            for b in item.get("bullets", []) or []:
                if not isinstance(b, dict):
                    continue
                sid = b.get("source_id")
                if not sid:
                    violations.append(f"Bullet missing source_id: {b.get('text','')[:60]}")
                    continue
                if sid not in master_ids:
                    violations.append(f"Unknown source_id (not in master): {sid}")

    # 2. numbers in tailored must appear in source bullet
    # build map source_id -> text
    src_text: Dict[str, str] = {}
    for sec in ("experience", "education", "projects"):
        for item in m.get(sec, []) or []:
            for b in item.get("bullets", []) or []:
                if isinstance(b, dict) and b.get("id"):
                    src_text[b["id"]] = b.get("text", "")
    for sec in ("experience", "education"):
        for item in t.get(sec, []) or []:
            for b in item.get("bullets", []) or []:
                if not isinstance(b, dict):
                    continue
                sid = b.get("source_id")
                text = b.get("text", "") or ""
                src = src_text.get(sid, "")
                for num in _numbers(text):
                    if num not in _numbers(src):
                        violations.append(
                            f"Number '{num}' in tailored bullet not found in source ({sid}): {text[:60]}"
                        )

    # 3. skills in tailored must exist in master (fuzzy >= 90)
    tailored_skills: List[str] = []
    for c in t.get("competencies", []) or []:
        if isinstance(c, dict) and c.get("value"):
            tailored_skills += [x.strip() for x in str(c["value"]).split(",") if x.strip()]
    # also skills if present
    for g in t.get("skills", []) or []:
        if isinstance(g, dict):
            tailored_skills += [str(x) for x in (g.get("items") or [])]
        else:
            tailored_skills.append(str(g))

    if master_skills:
        for sk in tailored_skills:
            best = process.extractOne(sk, master_skills, scorer=fuzz.WRatio)
            score = best[1] if best else 0
            if score < 90:
                violations.append(f"Skill not in master (score {score}): {sk}")

    return violations