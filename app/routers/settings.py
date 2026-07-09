from __future__ import annotations

from fastapi import APIRouter

from app.core.responses import api_ok
from app.services.settings_service import SettingsService

router = APIRouter()
service = SettingsService()


@router.get("/app/settings")
async def load_settings() -> dict:
    # Contract: Flutter expects `data.settings`.
    return api_ok({"settings": service.load_settings()})
