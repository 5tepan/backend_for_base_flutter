from __future__ import annotations

from fastapi import APIRouter

from app.core.responses import api_ok

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return api_ok({})
