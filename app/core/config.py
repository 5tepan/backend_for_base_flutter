from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = "sqlite+aiosqlite:///./dev.db"

    jwt_secret: str = "change_me"
    access_token_ttl_seconds: int = 60 * 60
    refresh_token_ttl_seconds: int = 60 * 60 * 24 * 30

    public_base_url: str = "http://localhost:8000"

    # CORS
    allow_origins: str = "*"

    # Media
    upload_dir: str = "./uploads"

    api_prefix: str = "/api"

    ws_app_key: str = "local"
    ws_path: str = "/ws"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allow_origin_list(self) -> list[str]:
        if self.allow_origins.strip() == "*":
            return ["*"]
        return [s.strip() for s in self.allow_origins.split(",") if s.strip()]
