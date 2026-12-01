from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, ProjectNotFoundError
from app.core.security import decode_access_token
from app.crud import projects
from app.db.session import get_db
from app.models.project import Project
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/users/login", auto_error=False)


async def get_project_detail(
    project_id: int, db: Annotated[AsyncSession, Depends(get_db)]
) -> Project:
    project = await projects.get_project(db, project_id)
    if project is None:
        raise ProjectNotFoundError()
    return project


async def get_project_with_tasks(
    project_id: int, db: Annotated[AsyncSession, Depends(get_db)]
) -> Project:
    project = await projects.get_project_with_tasks(db, project_id)
    if project is None:
        raise ProjectNotFoundError()
    return project


async def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if not token:
        raise AuthenticationError()
    user = await db.get(User, decode_access_token(token))
    if user is None or not user.is_active:
        raise AuthenticationError()
    return user
