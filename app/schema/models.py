"""Pydantic models mirroring the fixed CV / cover-letter JSON shapes.

The layout (app/render) consumes these dicts unchanged, so field names here
MUST match abhishek_cv.json / cover_letter_infineon.json exactly.
"""
from __future__ import annotations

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


class Job(BaseModel):
    id: Optional[str] = None
    title: str
    org: Optional[str] = None
    location: Optional[str] = None
    start: Optional[str] = None
    end: str
    bullets: List[Bullet] = Field(default_factory=list)


class Education(BaseModel):
    id: Optional[str] = None
    degree: str
    school: Optional[str] = None
    location: Optional[str] = None
    start: Optional[str] = None
    end: str
    bullets: List[Bullet] = Field(default_factory=list)


class Competency(BaseModel):
    label: str
    value: str


class CVData(BaseModel):
    name: str
    contact: Contact
    profile: Optional[str] = None
    competencies: List[Competency] = Field(default_factory=list)
    experience: List[Job] = Field(default_factory=list)
    education: List[Education] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    section_order: Optional[List[str]] = None


class Sender(BaseModel):
    name: str
    address_lines: List[str] = Field(default_factory=list)
    phone: Optional[str] = None
    email: Optional[str] = None


class Recipient(BaseModel):
    lines: List[str] = Field(default_factory=list)


class CoverLetterData(BaseModel):
    sender: Sender
    recipient: Recipient
    date: str
    salutation: Optional[str] = "Dear Hiring Team,"
    paragraphs: List[str] = Field(default_factory=list)
    closing: Optional[str] = "Yours sincerely"


# Convenience alias used across the app (render-shaped tailored CV)
TailoredCVBase = CVData


class TailoredBullet(BaseModel):
    id: str
    source_id: str
    text: str


class TailoredJob(BaseModel):
    id: Optional[str] = None
    title: str
    org: Optional[str] = None
    location: Optional[str] = None
    start: Optional[str] = None
    end: str
    bullets: List[TailoredBullet] = Field(default_factory=list)


class TailoredEducation(BaseModel):
    id: Optional[str] = None
    degree: str
    school: Optional[str] = None
    location: Optional[str] = None
    start: Optional[str] = None
    end: str
    bullets: List[TailoredBullet] = Field(default_factory=list)


class Change(BaseModel):
    field: str
    before: Optional[str] = None
    after: Optional[str] = None
    reason: Optional[str] = None


class TailoredCV(BaseModel):
    name: str
    contact: Contact
    headline: Optional[str] = None
    profile: Optional[str] = None
    competencies: List[Competency] = Field(default_factory=list)
    experience: List[TailoredJob] = Field(default_factory=list)
    education: List[TailoredEducation] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    section_order: Optional[List[str]] = None
    gaps: List[str] = Field(default_factory=list)
    changes: List[Change] = Field(default_factory=list)