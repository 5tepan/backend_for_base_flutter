from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, Response

from app.core.deps import get_config

router = APIRouter()


@router.get("/uploads/{filename}")
async def get_upload(filename: str, request: Request):
    config = get_config(request)
    path = Path(config.upload_dir) / filename
    if not path.exists() or not path.is_file():
        # raw endpoint: just 404.
        return Response(status_code=404)
    return FileResponse(path)
