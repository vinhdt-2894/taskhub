from http import HTTPStatus

from app.core.messages import PROJECT_NOT_FOUND
from app.schemas.error import ErrorResponse


PROJECT_NOT_FOUND_RESPONSE = {
    HTTPStatus.NOT_FOUND: {"model": ErrorResponse, "description": PROJECT_NOT_FOUND},
}

AUTHENTICATION_RESPONSES = {
    HTTPStatus.UNAUTHORIZED: {
        "model": ErrorResponse,
        "headers": {"WWW-Authenticate": {"schema": {"type": "string"}}},
    },
}
