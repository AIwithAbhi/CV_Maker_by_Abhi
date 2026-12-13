"""CLI: tailor CV to a JD + company profile URL."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.fetch.company import extract_company_profile, fetch_company_text
from app.llm.jd_parser import parse_jd
from app.llm.tailor import tailor_cv
from app.render import render_cv, check_cv
from app.schema.profile import load_master_profile
from app.validate.truth import truth_check
from app.validate.ats import ats_check_cv, print_check


def _read_jd(arg: str) -> str:
    p = Path(arg)
    if p.exists():
        return p.read_text(encoding="utf-8")
    return arg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jd", required=True, help="job description text or path to file")
    ap.add_argument("--company-url", default="", help="company profile URL")
    ap.add_argument("--company", default="", help="company name (for file name)")
    ap.add_argument("--master", default="data/master_profile.json")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    profile = load_master_profile(args.master)
    jd_text = _read_jd(args.jd)
    jd = parse_jd(jd_text)

    company_text = fetch_company_text(args.company_url) if args.company_url else ""
    company = extract_company_profile(company_text) if company_text else extract_company_profile("")

    master_dict = profile.model_dump()
    tailored = tailor_cv(profile, jd, company)

    # keyword scores before/after
    from app.validate.keywords import keyword_score
    before = keyword_score(master_dict, jd)
    after = keyword_score(tailored.model_dump(), jd)
    print(f"Keyword score before: {before['score_percent']}%  after: {after['score_percent']}%")

    tr = truth_check(tailored.model_dump(), master_dict)
    if tr:
        print("Truth violations found; attempting one automatic fix...")
        tailored = tailor_cv(profile, jd, company, feedback=tr)
        tr = truth_check(tailored.model_dump(), master_dict)

    if tr:
        print("Truth check: FAIL")
        for v in tr:
            print("  -", v)
    else:
        print("Truth check: PASS")

    out = args.out or (f"Abhishek_Hingu_CV_{args.company}.pdf" if args.company else "Abhishek_Hingu_CV.pdf")
    # render expects template-shaped dict; TailoredCV is compatible (extra fields ignored)
    render_cv(tailored.model_dump(), out)
    print("PDF:", out)
    res = ats_check_cv(tailored.model_dump(), out)
    print_check(res)


if __name__ == "__main__":
    main()