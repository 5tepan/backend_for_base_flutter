from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class InfoPages(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    privacy_policy: Optional[str] = Field(default=None, alias="privacy-policy")
    terms_of_use: Optional[str] = Field(default=None, alias="terms-of-use")


class AppSettings(BaseModel):
    code_length: int = Field(default=4, ge=1, le=12)
    pages: Optional[InfoPages] = None
    app_store_url: Optional[str] = None
    google_play_url: Optional[str] = None
