"""Recommendation routes.

N7: POST /campaigns/{id}/recommendations returns a job_id and never blocks on
research. The route itself lands in F11, behind the async job pipeline.
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/campaigns", tags=["recommendations"])
