from pathlib import Path

from pydantic import Field, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: str = Field(validation_alias="DATABASE_URL", min_length=1)


class Settings(DatabaseSettings):
    jwt_secret_key: SecretStr = Field(validation_alias="JWT_SECRET_KEY", min_length=32)
    access_token_expire_minutes: PositiveInt = 30
