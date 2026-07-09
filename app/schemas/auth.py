from __future__ import annotations

from pydantic import BaseModel, Field


class SendCodeRequest(BaseModel):
    phone: str = Field(min_length=3, max_length=32)


class VerifyCodeRequest(BaseModel):
    phone: str = Field(min_length=3, max_length=32)
    code: str = Field(min_length=1, max_length=16)


class ResendCodeRequest(BaseModel):
    phone: str = Field(min_length=3, max_length=32)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=256)


class AuthSession(BaseModel):
    access_token: str
    refresh_token: str
    phone_number: str
