"""Application configuration: the only place that reads environment variables.

Values come from the process environment first, then from processor/.env (local
development), then from the defaults below. Every call creates a fresh object;
nothing is cached between calls. See processor/.env.example for all variables.
"""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# processor/.env, independent of the current working directory
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

# Local Vite dev server (frontend default port 5173)
DEFAULT_CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


class _Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore")


class ApplicationSettings(_Settings):
    app_host: str = Field("127.0.0.1", min_length=1)
    app_port: int = Field(8000, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    # comma-separated list, e.g. "http://localhost:5173,http://127.0.0.1:5173"
    cors_origins: Annotated[list[str], NoDecode] = DEFAULT_CORS_ORIGINS

    @field_validator("log_level", mode="before")
    @classmethod
    def _upper_log_level(cls, value):
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


class SmtpSettings(_Settings):
    # "smtp" sends real email; "log" only logs that nothing was sent (local development)
    smtp_mode: Literal["smtp", "log"] = "smtp"
    smtp_host: str | None = None
    smtp_port: int = Field(25, ge=1, le=65535)
    smtp_from: str = "noreply@localhost"
    smtp_timeout: float = Field(10, gt=0)

    @field_validator("smtp_mode", mode="before")
    @classmethod
    def _lower_mode(cls, value):
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("smtp_host", mode="before")
    @classmethod
    def _empty_host_is_none(cls, value):
        if isinstance(value, str):
            return value.strip() or None
        return value

    @field_validator("smtp_from")
    @classmethod
    def _check_from(cls, value: str) -> str:
        value = value.strip()
        if "@" not in value:
            raise ValueError("SMTP_FROM must be an email address")
        return value

    @model_validator(mode="after")
    def _require_host_for_smtp(self) -> "SmtpSettings":
        if self.smtp_mode == "smtp" and self.smtp_host is None:
            raise ValueError("SMTP_HOST is required when SMTP_MODE=smtp (use SMTP_MODE=log for local simulation)")
        return self
