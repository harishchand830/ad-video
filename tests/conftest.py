"""Shared fixtures. No test in this suite makes a live third-party or GCP call."""

from __future__ import annotations

import pytest

from storyline.config import Settings, get_settings

# Non-secret, obviously-fake configuration. Secret NAMES are not secrets.
FAKE_ENV = {
    "APP_ENV": "local",
    "LOG_LEVEL": "INFO",
    "GCP_PROJECT_ID": "test-project",
    "GCP_REGION": "asia-south1",
    "SPANNER_INSTANCE_ID": "test-instance",
    "SPANNER_DATABASE_ID": "test-db",
    "SECRET_NAME_META_AD_LIBRARY_TOKEN": "meta-ad-library-token",  # pragma: allowlist secret
    "SECRET_NAME_YOUTUBE_API_KEY": "youtube-api-key",  # pragma: allowlist secret
    "SECRET_NAME_INSTAGRAM_GRAPH_TOKEN": "instagram-graph-token",  # pragma: allowlist secret
    "SECRET_NAME_REDDIT_CLIENT_SECRET": "reddit-client-secret",  # pragma: allowlist secret
}


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> None:
    """A complete, valid environment, with no .env file bleeding in."""
    for key, value in FAKE_ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def settings(env: None) -> Settings:
    return get_settings()
