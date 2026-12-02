"""Liveness and configuration-report endpoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from storyline.config import Settings, get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, object]:
    """Report liveness and which configuration loaded — names, never secret values."""
    return {"status": "ok", "version": "0.1.0", "config": settings.describe()}
