import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.fetch.company import CompanyProfile
from app.llm.jd_parser import JDProfile
from app.llm.tailor import tailor_cv
from app.schema.profile import load_master_profile


def test_tailor_cv_mocked():
    profile = load_master_profile("data/master_profile.json")
    jd = JDProfile(job_title="AI Engineer", must_have_skills=["Python"], keywords=["Python"])
    company = CompanyProfile(name="Acme", one_specific_hook="Builds X")
    payload = {
        "name": profile.name,
        "contact": profile.contact.model_dump(),
        "headline": "AI Engineer with Python",
        "profile": "Summary with **2** years.",
        "competencies": [{"label": "Skills", "value": "Python"}],
        "experience": [{
            "id": "exp1", "title": "Engineer", "org": "Co", "location": "Munich",
            "start": "01/2024", "end": "Present",
            "bullets": [{"id": "b1", "source_id": "exp1_b1", "text": "Built things."}],
        }],
        "education": [],
        "certifications": [],
        "gaps": ["Kubernetes"],
        "changes": [{"field": "headline", "before": None, "after": "AI Engineer", "reason": "match JD"}],
    }
    msg = MagicMock()
    msg.content = [MagicMock(type="text", text=json.dumps(payload))]
    with patch("app.llm.tailor.get_client") as gc:
        gc.return_value.messages.create.return_value = msg
        out = tailor_cv(profile, jd, company)
    assert out.gaps == ["Kubernetes"]
    assert out.experience[0].bullets[0].source_id == "exp1_b1"