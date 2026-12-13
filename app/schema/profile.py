"""Pydantic models for the canonical MasterProfile.

This is the rich, source-of-truth profile. It is intentionally broader than the
render schema (app/schema/models.py::CVData): the tailoring step maps a
MasterProfile down to the fixed CV layout. Bullet ids are stable so every
rewritten bullet can be traced back to its source.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field


class Link(BaseModel):
    label: str
    url: str


class Contact(BaseModel):
    location: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    links: List[Link] = Field(default_factory=list)


class Bullet(BaseModel):
    id: str
    text: str


class Experience(BaseModel):
    id: Optional[str] = None
    company: str
    title: str
    location: Optional[str] = None
    start: Optional[str] = None
    end: str
    bullets: List[Bullet] = Field(default_factory=list)
    tech: List[str] = Field(default_factory=list)


class Project(BaseModel):
    id: Optional[str] = None
    name: str
    description: Optional[str] = None
    tech: List[str] = Field(default_factory=list)
    link: Optional[str] = None


class Education(BaseModel):
    id: Optional[str] = None
    degree: str
    school: Optional[str] = None
    location: Optional[str] = None
    start: Optional[str] = None
    end: str
    bullets: List[Bullet] = Field(default_factory=list)


class SkillGroup(BaseModel):
    group: str
    items: List[str] = Field(default_factory=list)


class MasterProfile(BaseModel):
    name: str
    contact: Contact
    headline: Optional[str] = None
    summary: Optional[str] = None
    experience: List[Experience] = Field(default_factory=list)
    projects: List[Project] = Field(default_factory=list)
    education: List[Education] = Field(default_factory=list)
    skills: List[SkillGroup] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    section_order: Optional[List[str]] = None


def load_master_profile(path: str | Path) -> MasterProfile:
    """Load and validate a MasterProfile from a JSON file."""
    import json

    raw = Path(path).read_text(encoding="utf-8")
    return MasterProfile.model_validate(json.loads(raw))