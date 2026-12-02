"""Campaign routes: create a campaign, read its context. Routes land in F11."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/campaigns", tags=["campaigns"])
