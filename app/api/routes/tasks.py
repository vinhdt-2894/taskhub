from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_project_detail
from app.api.responses import AUTHENTICATION_RESPONSES, PROJECT_NOT_FOUND_RESPONSE
from app.core.messages import WORKSPACE_WRITE_FORBIDDEN
from app.crud import tasks
from app.db.session import get_db
from app.models.project import Project
from app.models.user import User
from app.schemas.error import ErrorResponse
from app.schemas.task import TaskCreate, TaskResponse

router = APIRouter(tags=["Tasks"])
project_router = APIRouter(prefix="/projects/{project_id}/tasks")


@router.get("/tasks/ping", summary="Check tasks API availability")
def ping_tasks():
    return {"module": "tasks", "status": "ok"}


@project_router.get(
    "",
    summary="List project tasks",
    response_model=list[TaskResponse],
    responses=PROJECT_NOT_FOUND_RESPONSE,
)
async def list_project_tasks(
    project: Annotated[Project, Depends(get_project_detail)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await tasks.list_tasks(db, project.id)


@project_router.post(
    "",
    summary="Create a project task",
    response_model=TaskResponse,
    status_code=HTTPStatus.CREATED,
    responses={
        **PROJECT_NOT_FOUND_RESPONSE,
        **AUTHENTICATION_RESPONSES,
        HTTPStatus.FORBIDDEN: {"model": ErrorResponse, "description": WORKSPACE_WRITE_FORBIDDEN},
        HTTPStatus.UNPROCESSABLE_ENTITY: {
            "description": "Invalid request body, assignee, or project label",
        },
    },
)
async def create_project_task(
    project_id: int,
    data: TaskCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await tasks.create_task(db, project_id, data, created_by=current_user.id)


router.include_router(project_router)
