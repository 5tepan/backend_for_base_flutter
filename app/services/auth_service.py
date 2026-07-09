from __future__ import annotations

import datetime as dt
import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import AppConfig
from app.core.security import AuthError, create_access_token
from app.models.models import PendingConfirmationCode, RefreshToken, User
from app.schemas.auth import AuthSession as AuthSessionSchema


class AuthService:
    """
    Минимальная заглушка auth для локальной интеграции.

    - `send-code` / `resend-code` сохраняют pending-code в SQLite (по умолчанию "1234").
    - `verify-code` валидирует pending-code (или "1234" как fallback) и выпускает
      JWT access token + refresh token.
    - `refresh` принимает refresh token и пере-выпускает access/refresh.
    """

    DEFAULT_CODE = "1234"
    CODE_TTL = dt.timedelta(minutes=10)

    def __init__(self, *, config: AppConfig):
        self._config = config

    @staticmethod
    def _utcnow() -> dt.datetime:
        return dt.datetime.now(dt.timezone.utc)

    @staticmethod
    def _as_utc(value: dt.datetime) -> dt.datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=dt.timezone.utc)
        return value.astimezone(dt.timezone.utc)

    async def request_confirmation_code(self, *, db: AsyncSession, phone: str) -> None:
        phone = phone.strip()
        expires_at = self._utcnow() + self.CODE_TTL

        res = await db.execute(
            select(PendingConfirmationCode).where(PendingConfirmationCode.phone_number == phone)
        )
        row = res.scalar_one_or_none()
        if row is None:
            db.add(
                PendingConfirmationCode(
                    phone_number=phone,
                    code=self.DEFAULT_CODE,
                    expires_at=expires_at,
                )
            )
        else:
            row.code = self.DEFAULT_CODE
            row.expires_at = expires_at

        await db.commit()

    async def verify_code(self, *, db: AsyncSession, phone: str, code: str) -> AuthSessionSchema:
        phone = phone.strip()
        code = code.strip()

        res = await db.execute(
            select(PendingConfirmationCode).where(PendingConfirmationCode.phone_number == phone)
        )
        pending = res.scalar_one_or_none()
        if pending is None:
            # Локальная интеграция: разрешаем код DEFAULT_CODE даже без send-code.
            if code != self.DEFAULT_CODE:
                raise AuthError(message="invalidConfirmationCode", invalid_access_token=False)
        else:
            if self._utcnow() > self._as_utc(pending.expires_at) or code != pending.code:
                raise AuthError(message="invalidConfirmationCode", invalid_access_token=False)

        res = await db.execute(select(User).where(User.phone_number == phone))
        user = res.scalar_one_or_none()
        if user is None:
            user = User(id=secrets.token_hex(16), phone_number=phone)
            db.add(user)
            await db.flush()

        # Ревокаем refresh токены пользователя (гарантируем 1 действующий).
        await db.execute(
            RefreshToken.__table__.delete().where(RefreshToken.user_id == user.id)  # type: ignore[attr-defined]
        )

        now = self._utcnow()
        access_token = create_access_token(
            config=self._config, subject=user.id, now_ts=now.timestamp()
        )
        refresh_token_value = secrets.token_urlsafe(48)
        expires_at = now + dt.timedelta(seconds=int(self._config.refresh_token_ttl_seconds))

        refresh = RefreshToken(token=refresh_token_value, user_id=user.id, expires_at=expires_at)
        db.add(refresh)
        await db.commit()

        return AuthSessionSchema(
            access_token=access_token,
            refresh_token=refresh_token_value,
            phone_number=phone,
        )

    async def refresh_tokens(self, *, db: AsyncSession, refresh_token: str) -> AuthSessionSchema:
        refresh_token = refresh_token.strip()
        if not refresh_token:
            raise AuthError(message="sessionExpired", invalid_access_token=False)

        res = await db.execute(select(RefreshToken).where(RefreshToken.token == refresh_token))
        token_row = res.scalar_one_or_none()
        now = self._utcnow()

        if token_row is None or self._as_utc(token_row.expires_at) <= now:
            raise AuthError(message="sessionExpired", invalid_access_token=False)

        user_id = token_row.user_id
        res = await db.execute(select(User).where(User.id == user_id))
        user = res.scalar_one()

        # Issue new refresh token, revoke old one.
        await db.execute(RefreshToken.__table__.delete().where(RefreshToken.token == refresh_token))  # type: ignore[attr-defined]

        access_token = create_access_token(
            config=self._config, subject=user.id, now_ts=now.timestamp()
        )
        new_refresh = secrets.token_urlsafe(48)
        new_refresh_expires_at = now + dt.timedelta(
            seconds=int(self._config.refresh_token_ttl_seconds)
        )
        db.add(
            RefreshToken(
                token=new_refresh,
                user_id=user.id,
                expires_at=new_refresh_expires_at,
            )
        )
        await db.commit()

        return AuthSessionSchema(
            access_token=access_token,
            refresh_token=new_refresh,
            phone_number=user.phone_number,
        )
