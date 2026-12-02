"""ASGI application factory. Wiring only — no business logic lives here."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from storyline.api import campaigns, feedback, health, recommendations
from storyline.config import Settings, get_settings
from storyline.logging import configure_logging
from storyline.secrets import SecretStore

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Startup resolves secrets so a missing one fails before serving."""
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        store = SecretStore(resolved.gcp_project_id)
        # Local development runs without Secret Manager access; every deployed
        # environment resolves every name up front and refuses to serve otherwise.
        if resolved.app_env != "local":
            store.prefetch(resolved.secret_names)
        app.state.secrets = store
        logger.info("startup", extra={"fields": {"app_env": resolved.app_env}})
        yield

    app = FastAPI(title="Ad Storyline Engine", version="0.1.0", lifespan=lifespan)
    app.state.settings = resolved
    app.include_router(health.router)
    app.include_router(campaigns.router)
    app.include_router(recommendations.router)
    app.include_router(feedback.router)
    return app
