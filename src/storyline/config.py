"""The only module in this project that reads environment variables.

Environment carries secret *names* and non-sensitive config. Secret *values* come
from Secret Manager via secrets.py. Nothing here defaults to an empty string: a
missing required setting raises at startup rather than failing later in a lane.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AppEnv = Literal["local", "dev", "prod"]

# Settings whose *values* are safe to surface (they are names or enum labels, not
# credentials). Everything else is reported as set/unset only. See /health.
PUBLISHABLE_SETTINGS = frozenset(
    {
        "app_env",
        "log_level",
        "gcp_region",
        "vertex_location",
    }
)


class Settings(BaseSettings):
    """Process configuration, read once at startup."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
        frozen=True,
    )

    app_env: AppEnv = "local"
    log_level: str = "INFO"

    gcp_project_id: str = Field(min_length=1)
    gcp_region: str = Field(min_length=1)

    spanner_instance_id: str = Field(min_length=1)
    spanner_database_id: str = Field(min_length=1)

    # Path B (§5.2) only. Unset means Application Default Credentials — the
    # preferred path in every deployed environment.
    google_application_credentials: Path | None = None

    secret_name_meta_ad_library_token: str = Field(min_length=1)
    secret_name_youtube_api_key: str = Field(min_length=1)
    secret_name_instagram_graph_token: str = Field(min_length=1)
    secret_name_reddit_client_secret: str = Field(min_length=1)

    # N9: model IDs are config, verified against the live catalog and dated in
    # docs/external-apis.md. They are unset until F3 confirms them.
    vertex_location: str = ""
    vertex_generation_model_id: str = ""
    vertex_vision_model_id: str = ""
    vertex_embedding_model_id: str = ""

    @field_validator("google_application_credentials")
    @classmethod
    def credentials_file_must_be_readable(cls, value: Path | None) -> Path | None:
        """A set-but-unusable keyfile is a configuration error, never a fallback."""
        if value is None:
            return None
        if not value.is_file():
            raise ValueError(
                "GOOGLE_APPLICATION_CREDENTIALS is set but no file exists at that path"
            )
        if not os.access(value, os.R_OK):
            raise ValueError("GOOGLE_APPLICATION_CREDENTIALS is set but the file is not readable")
        return value

    @property
    def secret_names(self) -> tuple[str, ...]:
        """Every Secret Manager name this process expects to resolve at startup."""
        return tuple(
            getattr(self, field)
            for field in sorted(self.__class__.model_fields)
            if field.startswith("secret_name_")
        )

    def describe(self) -> dict[str, object]:
        """Report which configuration loaded. Names always; values only if publishable.

        Used by /health. A credential or secret value must never pass through here.
        """
        present: list[str] = []
        missing: list[str] = []
        values: dict[str, str] = {}
        for field in sorted(self.__class__.model_fields):
            raw = getattr(self, field)
            if raw is None or raw == "":
                missing.append(field)
                continue
            present.append(field)
            if field in PUBLISHABLE_SETTINGS:
                values[field] = str(raw)
        return {"present": present, "missing": missing, "values": values}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load settings once per process. Raises pydantic.ValidationError if incomplete."""
    return Settings()  # type: ignore[call-arg]  # values come from env, not the call site
