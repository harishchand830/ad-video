"""config.py is the only env reader, and it fails loudly rather than defaulting."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from storyline.config import Settings, get_settings


def test_loads_a_complete_environment(settings: Settings) -> None:
    assert settings.gcp_project_id == "test-project"
    assert settings.app_env == "local"


def test_missing_required_setting_raises(monkeypatch: pytest.MonkeyPatch, env: None) -> None:
    monkeypatch.delenv("GCP_PROJECT_ID")
    get_settings.cache_clear()
    with pytest.raises(ValidationError):
        get_settings()


def test_required_setting_never_defaults_to_empty_string(
    monkeypatch: pytest.MonkeyPatch, env: None
) -> None:
    monkeypatch.setenv("SPANNER_DATABASE_ID", "")
    get_settings.cache_clear()
    with pytest.raises(ValidationError):
        get_settings()


def test_unreadable_credentials_path_raises(
    monkeypatch: pytest.MonkeyPatch, env: None, tmp_path
) -> None:
    """Path B: a set-but-missing keyfile is an error, never a silent fall back to ADC."""
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(tmp_path / "nope.json"))
    get_settings.cache_clear()
    with pytest.raises(ValidationError):
        get_settings()


def test_unknown_key_in_an_env_file_is_rejected(tmp_path, env: None) -> None:
    """A typo in a .env key must not pass silently as an ignored extra."""
    env_file = tmp_path / ".env"
    env_file.write_text("SPANNER_DATABSE_ID=typo\n", encoding="utf-8")
    with pytest.raises(ValidationError):
        Settings(_env_file=str(env_file))  # type: ignore[call-arg]


def test_describe_reports_names_and_no_sensitive_values(settings: Settings) -> None:
    described = settings.describe()
    assert "gcp_project_id" in described["present"]
    assert "vertex_generation_model_id" in described["missing"]
    # Only publishable settings carry a value through /health.
    assert set(described["values"]) <= {"app_env", "log_level", "gcp_region", "vertex_location"}


def test_secret_names_are_names_not_values(settings: Settings) -> None:
    assert settings.secret_names == (
        "instagram-graph-token",
        "meta-ad-library-token",
        "reddit-client-secret",
        "youtube-api-key",
    )
