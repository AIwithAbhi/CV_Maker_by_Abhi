"""Claude (Anthropic) calls and prompts."""
from .client import get_client, get_model
from .cover_letter import generate_cover_letter
from .jd_parser import JDProfile, parse_jd
from .tailor import tailor_cv, tailor_cover_letter

__all__ = ["generate_cover_letter", "get_client", "get_model", "JDProfile", "parse_jd", "tailor_cv", "tailor_cover_letter"]