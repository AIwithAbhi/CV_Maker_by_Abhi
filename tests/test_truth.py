import json
from pathlib import Path

from app.validate.truth import truth_check


def test_truth_passes_for_master():
    data = json.loads(Path("data/master_profile.json").read_text())
    # simulate a tailored CV by adding source_id to each bullet
    tailored = json.loads(Path("data/master_profile.json").read_text())
    for sec in ("experience", "education"):
        for item in tailored.get(sec, []):
            for b in item.get("bullets", []):
                b["source_id"] = b["id"]
    # convert competencies? skills already; ensure skills exist in master via fuzzy
    res = truth_check(tailored, data)
    assert res == [], res


def test_truth_catches_unknown_source():
    master = json.loads(Path("data/master_profile.json").read_text())
    tailored = json.loads(Path("data/master_profile.json").read_text())
    if tailored["experience"] and tailored["experience"][0]["bullets"]:
        tailored["experience"][0]["bullets"][0]["id"] = "exp999_b1"
        # truth_check uses source_id, not id; set source_id if present
    # Build a minimal tailored dict with bad source_id
    tailored2 = {
        "experience": [{"bullets": [{"source_id": "nope", "text": "Built things."}]}],
        "education": [],
    }
    res = truth_check(tailored2, master)
    assert any("source_id" in v or "Unknown source_id" in v for v in res), res