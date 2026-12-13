"""Pydantic models for CV data."""
# Render-shaped models (fixed CV/cover-letter layout)
from .models import (
    Bullet as CVBullet,
    CVData,
    Change,
    Competency,
    Contact as CVContact,
    CoverLetterData,
    Education as CVEducation,
    Job,
    Link as CVLink,
    Recipient,
    Sender,
    TailoredBullet,
    TailoredCV,
    TailoredCVBase,
    TailoredEducation,
    TailoredJob,
)
# Canonical master profile models
from .profile import (
    Bullet,
    Contact,
    Education,
    Experience,
    Link,
    MasterProfile,
    Project,
    SkillGroup,
    load_master_profile,
)

__all__ = [
    "CVBullet", "CVData", "Change", "Competency", "CVContact", "CoverLetterData",
    "CVEducation", "Job", "CVLink", "Recipient", "Sender", "TailoredBullet",
    "TailoredCV", "TailoredCVBase", "TailoredEducation", "TailoredJob",
    "Bullet", "Contact", "Education", "Experience", "Link", "MasterProfile",
    "Project", "SkillGroup", "load_master_profile",
]