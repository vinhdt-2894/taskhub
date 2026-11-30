from http import HTTPStatus

from app.core.messages import (
    ACCESS_TOKEN_UNAVAILABLE,
    PROJECT_NOT_FOUND,
    USERNAME_OR_EMAIL_EXISTS,
    TASK_CREATOR_UNAVAILABLE,
    USER_NOT_FOUND,
)


class AppError(Exception):
    def __init__(
        self, status_code: int, detail: str, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.headers = headers


class ProjectNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(HTTPStatus.NOT_FOUND, PROJECT_NOT_FOUND)


class UserNotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(HTTPStatus.NOT_FOUND, USER_NOT_FOUND)


class InvalidTaskReferenceError(AppError):
    def __init__(self, detail: str) -> None:
        super().__init__(HTTPStatus.UNPROCESSABLE_ENTITY, detail)


class TaskCreatorUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(HTTPStatus.SERVICE_UNAVAILABLE, TASK_CREATOR_UNAVAILABLE)


class AccessTokenUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(HTTPStatus.SERVICE_UNAVAILABLE, ACCESS_TOKEN_UNAVAILABLE)


class AuthenticationError(AppError):
    def __init__(self, detail: str) -> None:
        super().__init__(HTTPStatus.UNAUTHORIZED, detail, {"WWW-Authenticate": "Bearer"})


class UserAlreadyExistsError(AppError):
    def __init__(self) -> None:
        super().__init__(HTTPStatus.CONFLICT, USERNAME_OR_EMAIL_EXISTS)
