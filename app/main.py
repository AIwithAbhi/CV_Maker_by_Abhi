"""End-to-end CLI: tailor a CV to a JD + company profile URL."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.fetch.company import extract_company_profile, fetch_company_text
from app.llm.jd_parser import parse_jd
from app.llm.tailor import tailor_cv
from app.render.build_pdf import build_pdf
from app.schema.profile import load_master_profile
from app.validate.keywords import keyword_score
from app.validate.roundtrip import roundtrip
from app.validate.truth import truth_check


def _read_jd(arg: str) -> str:
    p = Path(arg)
    if p.exists():
        return p.read_text(encoding="utf-8")
    return arg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jd", required=True, help="job description text or path to file")
    ap.add_argument("--company", default="", help="company profile URL")
    ap.add_argument("--master", default="data/master_profile.json")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    profile = load_master_profile(args.master)
    jd_text = _read_jd(args.jd)
    jd = parse_jd(jd_text)

    company_text = fetch_company_text(args.company) if args.company else ""
    company = extract_company_profile(company_text) if company_text else extract_company_profile("")

    master_dict = profile.model_dump()
    before = keyword_score(master_dict, jd)

    tailored = tailor_cv(profile, jd, company)
    tr = truth_check(tailored.model_dump(), master_dict)
    if tr:
        print("Truth violations found; attempting one automatic fix...")
        tailored = tailor_cv(profile, jd, company, feedback=tr)
        tr = truth_check(tailored.model_dump(), master_dict)

    after = keyword_score(tailored.model_dump(), jd)

    # output filename
    if args.out:
        out_path = args.out
    else:
        first, last = (profile.name.split() + ["", ""])[:2]
        title = (jd.job_title or "CV").replace(" ", "_")
        out_path = f"{first}-{last}-{title}.pdf"

    build_pdf(tailored, out_path)

    rr = roundtrip(out_path, tailored)

    print(f"Keyword score before: {before['score_percent']}%")
    print(f"Keyword score after:  {after['score_percent']}%")
    print(f"Gaps: {tailored.gaps}")
    print("Truth violations:", tr if tr else "none")
    print(f"Round-trip: {'PASS' if rr['passed'] else 'FAIL'}")
    if rr["problems"]:
        for p in rr["problems"]:
            print("  -", p)
    print(f"Output PDF: {out_path}")


if __name__ == "__main__":
    main()