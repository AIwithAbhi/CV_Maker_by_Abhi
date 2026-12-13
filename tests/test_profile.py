from pathlib import Path

from app.schema.profile import load_master_profile, MasterProfile


def test_load_master_profile():
    profile = load_master_profile("data/master_profile.json")
    assert isinstance(profile, MasterProfile)
    assert profile.name
    assert profile.experience
    # every bullet has a stable id
    for exp in profile.experience:
        for b in exp.bullets:
            assert b.id