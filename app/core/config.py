from pathlib import Path

from pydantic import Field, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: str = Field(validation_alias="DATABASE_URL", min_length=1)
    jwt_secret_key: SecretStr | None = Field(default=None, min_length=32)
    access_token_expire_minutes: PositiveInt = 30
    dev_task_creator_id: PositiveInt | None = None


settings = Settings()
