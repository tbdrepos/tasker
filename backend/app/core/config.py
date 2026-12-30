from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    app_name: str = "Tasker API"

    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite+aiosqlite:///./tasker.db"

    jwt_secret_key: SecretStr = SecretStr(
        "e665c0932dc3356c4db3207710f607dac1607c466ad21ef2c69b3eb3202810c3"
    )
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "Tasker backend"
    jwt_audience: str = "Tasker frontend"
    # Short access token. The refresh token below is what keeps a session alive.
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:9b"


@lru_cache
def get_settings() -> Settings:
    return Settings()
