"""Application settings, loaded once at startup and validated with pydantic-settings.

APP_ENV picks the environment:
    dev (default)  -> reads .env.dev
    production     -> reads .env.production (usually absent: the hosting platform sets env vars)

Real environment variables always win over values in the .env file.
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AppEnv = Literal["dev", "production"]

# Project root (…/python-postgressql), so .env files are found no matter which folder you run from
PROJECT_ROOT = Path(__file__).resolve().parents[3]

APP_ENV = os.getenv("APP_ENV", "dev")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / f".env.{APP_ENV}",
        env_file_encoding="utf-8",
        extra="ignore",  # unrelated variables in the env file don't break startup
        frozen=True,  # settings can't be changed at runtime
        hide_input_in_errors=True,  # startup errors must never print secret values
    )

    # Environment
    APP_ENV: AppEnv = "dev"

    # Database
    DATABASE_URL: SecretStr  # contains the DB password, so hidden in logs/reprs
    POOL_SIZE: int = Field(default=5, ge=1)
    POOL_TIMEOUT: int = Field(default=30, ge=1)
    MAX_OVERFLOW: int = Field(default=10, ge=0)
    POOL_RECYCLE: int = Field(default=300, ge=1)

    # JWT
    JWT_SECRET_KEY: SecretStr
    JWT_ALGORITHM: Literal["HS256", "HS384", "HS512"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=24 * 60)

    # Redis (login sessions)
    REDIS_URL: SecretStr  # contains the Redis password, so hidden in logs/reprs
    REDIS_MAX_CONNECTIONS: int = Field(default=5, ge=1)
    REDIS_TIMEOUT_SECONDS: float = Field(default=2.5, gt=0)  # 0 would make every call fail instantly

    @property
    def DEBUG(self) -> bool:
        return self.APP_ENV == "dev"

    @property
    def IS_PRODUCTION(self) -> bool:
        return self.APP_ENV == "production"

    @model_validator(mode="after")
    def check_production(self) -> "Settings":
        # Refuse to boot production with settings that are only acceptable in dev
        if self.IS_PRODUCTION and len(self.JWT_SECRET_KEY.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # required values come from the environment


settings = get_settings()
