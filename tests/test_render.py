import json
from pathlib import Path

from app.render import render_cv, check_cv, render_cover_letter, check_cover_letter
from app.schema.models import CVData, CoverLetterData


def _cv_data():
    return {
        "name": "Test User",
        "contact": {"location": "Munich", "phone": "+49 000", "email": "t@e.com", "links": []},
        "profile": "A short profile.",
        "competencies": [{"label": "Skills", "value": "Python, FastAPI"}],
        "experience": [{
            "id": "exp1", "title": "Engineer", "org": "Co", "location": "Munich",
            "start": "01/2024", "end": "Present",
            "bullets": [{"id": "exp1_b1", "text": "Built things."}],
        }],
        "education": [{
            "id": "edu1", "degree": "MSc", "school": "Uni", "location": "Munich",
            "start": "09/2023", "end": "Present",
            "bullets": [{"id": "edu1_b1", "text": "Studied."}],
        }],
        "certifications": ["Cert A"],
    }


def test_render_cv_roundtrip(tmp_path):
    cv = CVData.model_validate(_cv_data())
    out = tmp_path / "cv.pdf"
    render_cv(cv.model_dump(), str(out))
    assert out.exists() and out.stat().st_size > 0
    res = check_cv(cv.model_dump(), str(out))
    assert res["passed"], res["problems"]


def test_render_cover_letter_roundtrip(tmp_path):
    p = Path("/tmp/scratchpad/cv_tool/cv_tool/data/cover_letter_infineon.json")
    if not p.exists():
        return
    data = json.loads(p.read_text())
    cl = CoverLetterData.model_validate(data)
    out = tmp_path / "cl.pdf"
    render_cover_letter(cl.model_dump(), str(out))
    assert out.exists()
    res = check_cover_letter(cl.model_dump(), str(out))
    assert res["passed"], res["problems"]