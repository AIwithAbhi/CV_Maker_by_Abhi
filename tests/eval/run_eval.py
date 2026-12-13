"""Evaluate the full tailoring pipeline across sample JDs.

Usage:
    python tests/eval/run_eval.py
"""
from __future__ import annotations

import csv
import json
import os
import tempfile
import time
from datetime import date
from pathlib import Path

from app.fetch.company import extract_company_profile, fetch_company_text
from app.llm.jd_parser import parse_jd
from app.llm.tailor import tailor_cv
from app.render.build_pdf import build_pdf
from app.schema.profile import load_master_profile
from app.validate.keywords import keyword_score
from app.validate.roundtrip import roundtrip
from app.validate.truth import truth_check

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "tests" / "samples" / "samples.json"
OUT_DIR = Path(__file__).resolve().parent


def run_one(sample: dict, profile) -> dict:
    start = time.perf_counter()
    row = {
        "name": sample.get("name", ""),
        "company_url": sample.get("company_url", ""),
        "before_score": "",
        "after_score": "",
        "truth_violations": "",
        "roundtrip": "",
        "pages": "",
        "time_s": "",
        "error": "",
    }
    try:
        if sample.get("jd_path"):
            jd_text = (ROOT / sample["jd_path"]).read_text(encoding="utf-8")
        else:
            jd_text = sample.get("jd", "")
        jd = parse_jd(jd_text)

        company_url = sample.get("company_url", "")
        company_text = fetch_company_text(company_url) if company_url else ""
        company = extract_company_profile(company_text) if company_text else extract_company_profile("")

        master_dict = profile.model_dump()
        before = keyword_score(master_dict, jd)
        row["before_score"] = before["score_percent"]

        tailored = tailor_cv(profile, jd, company)
        tr = truth_check(tailored.model_dump(), master_dict)
        if tr:
            tailored = tailor_cv(profile, jd, company, feedback=tr)
            tr = truth_check(tailored.model_dump(), master_dict)
        row["truth_violations"] = len(tr)

        after = keyword_score(tailored.model_dump(), jd)
        row["after_score"] = after["score_percent"]

        fd, path = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        build_pdf(tailored, path)
        rr = roundtrip(path, tailored)
        row["roundtrip"] = "PASS" if rr["passed"] else "FAIL"
        row["pages"] = rr.get("pages", "")
        try:
            os.remove(path)
        except OSError:
            pass
    except Exception as exc:  # noqa: BLE001
        row["error"] = str(exc)
    row["time_s"] = round(time.perf_counter() - start, 2)
    return row


def main():
    if not SAMPLES.exists():
        print(f"Missing {SAMPLES}")
        return
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    profile = load_master_profile(ROOT / "data" / "master_profile.json")

    rows = [run_one(s, profile) for s in samples]

    out_path = OUT_DIR / f"results_{date.today().isoformat()}.csv"
    fieldnames = ["name", "company_url", "before_score", "after_score", "truth_violations",
                  "roundtrip", "pages", "time_s", "error"]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    # summary table
    print(f"{'Name':20} {'Before':>7} {'After':>7} {'Viol':>5} {'RT':>6} {'Pages':>6} {'Time':>6}")
    for r in rows:
        print(f"{r['name'][:20]:20} {str(r['before_score']):>7} {str(r['after_score']):>7} "
              f"{str(r['truth_violations']):>5} {str(r['roundtrip']):>6} {str(r['pages']):>6} {str(r['time_s']):>6}")
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()