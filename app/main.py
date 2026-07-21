from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import AppConfig
from app.core.responses import api_error
from app.core.security import AuthError
from app.db.base import Base
from app.db.session import get_db, get_engine, init_db
from app.models import models as _models  # noqa: F401
from app.routers import (
    auth_router,
    broadcasting_router,
    chat_router,
    forms_router,
    health_router,
    settings_router,
    shop_router,
    uploads_router,
)
from app.services.chat_service import ChatService
from app.ws.router import router as ws_router


def create_app() -> FastAPI:
    config = AppConfig()
    init_db(config)

    app = FastAPI(title="backend_for_base_flutter")
    app.state.config = config

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.allow_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_router = APIRouter(prefix=config.api_prefix)
    api_router.include_router(health_router)
    api_router.include_router(settings_router)
    api_router.include_router(auth_router)
    api_router.include_router(shop_router)
    api_router.include_router(forms_router)
    api_router.include_router(chat_router)
    api_router.include_router(uploads_router)
    api_router.include_router(broadcasting_router)
    app.include_router(api_router)
    app.include_router(ws_router)

    @app.exception_handler(AuthError)
    async def _auth_error_handler(_request, exc: AuthError):
        # Contract: всегда отдаём 200 + `{data, meta}`.
        return JSONResponse(
            status_code=200,
            content=api_error(
                message=exc.message,
                invalid_access_token=exc.invalid_access_token,
            ),
        )

    @app.on_event("startup")
    async def _startup() -> None:
        engine = get_engine()
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        Path(config.upload_dir).mkdir(parents=True, exist_ok=True)

        chat_service = ChatService()
        async for db in get_db():
            await chat_service.ensure_rooms_seeded(db)
            break

    return app


app = create_app()
