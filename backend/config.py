"""Application configuration and settings."""

from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Centralized configuration for the biotech research engine."""

    # LLM
    GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    GEMINI_DEEP_MODEL: str = os.getenv("GEMINI_DEEP_MODEL", "gemini-4-hydrogen")
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # SEC
    SEC_USER_AGENT: str = os.getenv(
        "SEC_USER_AGENT", "BiotechResearchEngine/1.0 (contact@example.com)"
    )

    # App
    APP_TITLE: str = "Biotech Multi-Agent Research Engine"
    APP_VERSION: str = "0.3.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    @classmethod
    def llm_provider(cls) -> str:
        if cls.GEMINI_API_KEY:
            return "gemini"
        if cls.OPENAI_API_KEY:
            return "openai"
        return "heuristic"


settings = Settings()
