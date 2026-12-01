from datetime import datetime
from typing import Annotated, Literal

from pydantic import ConfigDict, EmailStr, Field, SecretStr, field_validator

from app.constants import (
    EMAIL_MAX_LENGTH,
    FULL_NAME_MIN_LENGTH,
    NAME_MAX_LENGTH,
    PASSWORD_MAX_BYTES,
    PASSWORD_MIN_LENGTH,
    USERNAME_MAX_LENGTH,
    USERNAME_MIN_LENGTH,
)
from app.core.messages import INVALID_PASSWORD_ENCODING, INVALID_PASSWORD_LENGTH
from app.schemas.base import BaseSchema


class UserProfileResponse(BaseSchema):
    id: int
    username: str
    full_name: str
    created_at: datetime


class UserRegister(BaseSchema):
    model_config = ConfigDict(extra="forbid")

    username: Annotated[
        str,
        Field(
            min_length=USERNAME_MIN_LENGTH,
            max_length=USERNAME_MAX_LENGTH,
            pattern=r"^[a-zA-Z0-9_-]+$",
        ),
    ]
    email: Annotated[EmailStr, Field(max_length=EMAIL_MAX_LENGTH)]
    full_name: Annotated[
        str,
        Field(min_length=FULL_NAME_MIN_LENGTH, max_length=NAME_MAX_LENGTH, pattern=r"^[^\x00]+$"),
    ]
    password: Annotated[
        SecretStr,
        Field(
            description=f"{PASSWORD_MIN_LENGTH}+ characters, up to {PASSWORD_MAX_BYTES} UTF-8 bytes"
        ),
    ]

    @field_validator("password", mode="before")
    @classmethod
    def preserve_password_whitespace(cls, value: object) -> object:
        return SecretStr(value) if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        password = value.get_secret_value()
        try:
            length_bytes = len(password.encode("utf-8"))
        except UnicodeEncodeError as exc:
            raise ValueError(INVALID_PASSWORD_ENCODING) from exc
        if len(password) < PASSWORD_MIN_LENGTH or length_bytes > PASSWORD_MAX_BYTES:
            raise ValueError(INVALID_PASSWORD_LENGTH)
        return value


class UserRegisterResponse(UserProfileResponse):
    email: str


class TokenResponse(BaseSchema):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
