from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_project_detail
from app.api.responses import PROJECT_NOT_FOUND_RESPONSE
from app.crud import labels
from app.db.session import get_db
from app.models.project import Project
from app.schemas.label import LabelResponse

router = APIRouter(prefix="/projects/{project_id}/labels", tags=["Labels"])


@router.get(
    "",
    summary="List project labels",
    response_model=list[LabelResponse],
    responses=PROJECT_NOT_FOUND_RESPONSE,
)
async def list_project_labels(
    project: Annotated[Project, Depends(get_project_detail)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return await labels.list_labels(db, project.id)
