from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_config
from app.core.responses import api_error, api_ok
from app.core.security import AuthError
from app.db.session import get_db
from app.schemas.auth import (
    RefreshTokenRequest,
    ResendCodeRequest,
    SendCodeRequest,
    VerifyCodeRequest,
)
from app.services.auth_service import AuthService

router = APIRouter()
db_dep = Depends(get_db)


def get_auth_service(request: Request) -> AuthService:
    return AuthService(config=get_config(request))


@router.post("/auth/send-code")
async def send_code(
    body: SendCodeRequest,
    request: Request,
    db: AsyncSession = db_dep,
) -> dict:
    try:
        svc = get_auth_service(request)
        await svc.request_confirmation_code(db=db, phone=body.phone)
        return api_ok({})
    except AuthError as e:
        return api_error(message=e.message, invalid_access_token=e.invalid_access_token)


@router.post("/auth/verify-code")
async def verify_code(
    body: VerifyCodeRequest,
    request: Request,
    db: AsyncSession = db_dep,
) -> dict:
    svc = get_auth_service(request)
    try:
        session = await svc.verify_code(db=db, phone=body.phone, code=body.code)
        return api_ok({"session": session.model_dump()})
    except AuthError as e:
        return api_error(message=e.message, invalid_access_token=e.invalid_access_token)


@router.post("/auth/resend-code")
async def resend_code(
    body: ResendCodeRequest,
    request: Request,
    db: AsyncSession = db_dep,
) -> dict:
    try:
        svc = get_auth_service(request)
        await svc.request_confirmation_code(db=db, phone=body.phone)
        return api_ok({})
    except AuthError as e:
        return api_error(message=e.message, invalid_access_token=e.invalid_access_token)


@router.post("/auth/refresh")
async def refresh(
    body: RefreshTokenRequest,
    request: Request,
    db: AsyncSession = db_dep,
) -> dict:
    svc = get_auth_service(request)
    try:
        session = await svc.refresh_tokens(db=db, refresh_token=body.refresh_token)
        return api_ok({"session": session.model_dump()})
    except AuthError as e:
        return api_error(message=e.message, invalid_access_token=e.invalid_access_token)
