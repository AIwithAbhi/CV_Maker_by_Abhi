"""Anthropic (Claude) client, configured from environment."""
from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()  # loads .env from cwd / project root

from anthropic import Anthropic


def get_client() -> Anthropic:
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key or key.startswith("sk-ant-REPLACE"):
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Put it in .env (see .env.example)."
        )
    return Anthropic(api_key=key)


def get_model() -> str:
    return os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")