"""Application settings."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_name: str = "FastAPI Starter"
    version: str = "1.0.0"
    openai_api_key: str | None = field(default_factory=lambda: os.getenv("OPENAI_API_KEY"))
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    cors_origins: list[str] = field(
        default_factory=lambda: os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    )
    # Optional regex for origins that change per deploy, e.g. Vercel preview URLs.
    cors_origin_regex: str | None = field(default_factory=lambda: os.getenv("CORS_ORIGIN_REGEX") or None)
    
    # OpenAI request timeout (seconds) and retry count; the SDK backs off between retries itself
    openai_timeout: int = field(default_factory=lambda: int(os.getenv("OPENAI_TIMEOUT", "10")))
    openai_max_retries: int = field(default_factory=lambda: int(os.getenv("OPENAI_MAX_RETRIES", "3")))


settings = Settings()
