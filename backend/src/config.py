"""Configuration du backend ImmoTrend."""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    app_name: str = "ImmoTrend API"
    app_version: str = "1.0.0"
    debug: bool = False

    # Base de données PostgreSQL
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "immotrend"
    db_user: str = "postgres"
    db_password: str = "postgres"

    # Groq LLM
    groq_api_key: str = ""

    # ML Service (API de prédiction ML interne)
    ml_api_url: str = "http://ml:8001"

    # Sécurité JWT (pour auth future)
    secret_key: str = "change-me-in-production-please"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 24h

    @field_validator("debug", mode="before")
    @classmethod
    def normalize_debug(cls, value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "yes", "on", "debug", "dev", "development"}:
                return True
            if normalized in {"0", "false", "no", "off", "release", "prod", "production"}:
                return False
        return value

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


settings = Settings()
