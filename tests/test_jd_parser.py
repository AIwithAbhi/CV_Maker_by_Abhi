import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.llm.jd_parser import parse_jd, JDProfile


def test_parse_jd_mocked():
    sample = Path("tests/samples/jd_1.txt").read_text()
    payload = {
        "job_title": "Senior AI Engineer",
        "seniority": "Senior",
        "must_have_skills": ["Python", "Machine Learning", "LLM APIs", "SQL", "FastAPI"],
        "nice_to_have_skills": ["n8n", "Docker", "Kubernetes"],
        "responsibilities": ["Build ML pipelines", "Design REST APIs"],
        "keywords": ["Python", "Machine Learning", "LLM", "SQL", "FastAPI", "REST API"],
        "keyword_synonyms": {"Machine Learning": ["ML"], "JavaScript": ["JS"]},
    }
    msg = MagicMock()
    msg.content = [MagicMock(type="text", text=json.dumps(payload))]
    with patch("app.llm.client.get_client") as gc:
        gc.return_value.messages.create.return_value = msg
        prof = parse_jd(sample)
    assert isinstance(prof, JDProfile)
    assert prof.job_title == "Senior AI Engineer"
    assert "Python" in prof.keywords
    assert prof.keyword_synonyms.get("Machine Learning") == ["ML"]