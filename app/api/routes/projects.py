from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_project_with_tasks
from app.api.responses import PROJECT_NOT_FOUND_RESPONSE
from app.crud import projects
from app.db.session import get_db
from app.models.project import Project
from app.schemas.project import ProjectDetailResponse, ProjectResponse

router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
)

@router.get("/ping", summary="Check projects API availability")
def ping_projects():
    return {"module": "projects", "status": "ok"}


@router.get("", summary="List projects", response_model=list[ProjectResponse])
async def list_projects(db: Annotated[AsyncSession, Depends(get_db)]):
    return await projects.list_projects(db)


@router.get(
    "/{project_id}",
    summary="Get project details",
    response_model=ProjectDetailResponse,
    responses=PROJECT_NOT_FOUND_RESPONSE,
)
async def get_project(project: Annotated[Project, Depends(get_project_with_tasks)]):
    return project
