from collections.abc import Awaitable, Callable
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.responses import AUTHENTICATION_RESPONSES
from app.constants import USERNAME_MAX_LENGTH, USERNAME_MIN_LENGTH
from app.core.exceptions import AuthenticationError, UserNotFoundError
from app.core.messages import INVALID_LOGIN, USERNAME_OR_EMAIL_EXISTS, USER_NOT_FOUND
from app.core.security import create_access_token, hash_password, verify_password
from app.crud import users
from app.db.session import get_db
from app.schemas.error import ErrorResponse
from app.schemas.user import (
    TokenResponse,
    UserProfileResponse,
    UserRegister,
    UserRegisterResponse,
)


class RegistrationRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        route_handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await route_handler(request)
            except RequestValidationError as exc:
                # Missing-field errors can include the entire credential payload.
                detail = [
                    {"type": error["type"], "loc": error["loc"], "msg": error["msg"]}
                    for error in exc.errors()
                ]
                return JSONResponse(
                    status_code=HTTPStatus.UNPROCESSABLE_ENTITY, content={"detail": detail}
                )

        return handle


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)
registration_router = APIRouter(route_class=RegistrationRoute)


@router.get("/ping", summary="Check users API availability")
def ping_users():
    return {
        "module": "users",
        "status": "ok",
    }


@registration_router.post(
    "/register",
    summary="Register a user",
    response_model=UserRegisterResponse,
    status_code=HTTPStatus.CREATED,
    responses={
        HTTPStatus.CONFLICT: {"model": ErrorResponse, "description": USERNAME_OR_EMAIL_EXISTS},
    },
)
async def register_user(
    data: UserRegister, db: Annotated[AsyncSession, Depends(get_db)]
):
    hashed_password = await run_in_threadpool(hash_password, data.password.get_secret_value())
    return await users.create_user(
        db,
        username=data.username,
        email=data.email,
        full_name=data.full_name,
        hashed_password=hashed_password,
    )


@router.post(
    "/login",
    summary="Log in and get an access token",
    response_model=TokenResponse,
    responses=AUTHENTICATION_RESPONSES,
)
async def login_user(
    response: Response,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    if len(form.username) > USERNAME_MAX_LENGTH or "\x00" in form.username:
        raise AuthenticationError(INVALID_LOGIN)
    user = await users.get_user_by_username(db, form.username)
    if user is None:
        raise AuthenticationError(INVALID_LOGIN)
    valid_password = await run_in_threadpool(verify_password, form.password, user.hashed_password)
    if not valid_password or not user.is_active:
        raise AuthenticationError(INVALID_LOGIN)

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(access_token=create_access_token(user.id))


@router.get(
    "/{username}/profile",
    summary="Get a user profile by username",
    response_model=UserProfileResponse,
    responses={
        HTTPStatus.NOT_FOUND: {"model": ErrorResponse, "description": USER_NOT_FOUND},
    },
)
async def get_user_profile(
    username: Annotated[
        str, Path(min_length=USERNAME_MIN_LENGTH, max_length=USERNAME_MAX_LENGTH)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    user = await users.get_user_by_username(db, username)
    if user is None:
        raise UserNotFoundError()
    return user


router.include_router(registration_router)
