from datetime import UTC, datetime, timedelta
from http import HTTPStatus

import bcrypt
import jwt

from app.constants import JWT_ALGORITHM, PASSWORD_MAX_BYTES, PASSWORD_MIN_LENGTH
from app.core.config import settings
from app.core.exceptions import AccessTokenUnavailableError, AppError
from app.core.messages import INVALID_PASSWORD_LENGTH

def hash_password(password: str) -> str:
    try:
        password_bytes = password.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise AppError(HTTPStatus.UNPROCESSABLE_ENTITY, INVALID_PASSWORD_LENGTH) from exc
    if len(password) < PASSWORD_MIN_LENGTH or len(password_bytes) > PASSWORD_MAX_BYTES:
        raise AppError(HTTPStatus.UNPROCESSABLE_ENTITY, INVALID_PASSWORD_LENGTH)
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        password_bytes = password.encode("utf-8")
        if len(password_bytes) > PASSWORD_MAX_BYTES:
            return False
        return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))
    except ValueError:
        return False


def get_jwt_secret() -> str:
    if settings.jwt_secret_key is None:
        raise AccessTokenUnavailableError()
    return settings.jwt_secret_key.get_secret_value()


def create_access_token(user_id: int) -> str:
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": expires_at},
        get_jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )
