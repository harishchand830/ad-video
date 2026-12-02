"""Health reports which configuration loaded — names, never secret values."""

from __future__ import annotations

from fastapi.testclient import TestClient

from storyline.app import create_app
from storyline.config import Settings


def test_health_returns_200_and_reports_config(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "gcp_project_id" in body["config"]["present"]
    assert body["config"]["values"]["app_env"] == "local"


def test_health_body_contains_no_configured_value_that_could_identify_a_tenant(
    settings: Settings,
) -> None:
    with TestClient(create_app(settings)) as client:
        body = client.get("/health").text
    assert settings.gcp_project_id not in body
    assert settings.spanner_database_id not in body
