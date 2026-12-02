"""Feedback routes: structured rejection reasons, choice and outcome. Routes land in F13."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/feedback", tags=["feedback"])
