from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    AuthenticationError,
    InvalidTaskReferenceError,
    ProjectNotFoundError,
    WorkspaceWriteForbiddenError,
)
from app.core.messages import TASK_ASSIGNEE_NOT_FOUND, TASK_LABELS_OUTSIDE_PROJECT
from app.enums import WorkspaceRole
from app.models.label import Label
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceMember
from app.schemas.task import TaskCreate


async def list_tasks(db: AsyncSession, project_id: int) -> Sequence[Task]:
    statement = (
        select(Task)
        .where(Task.project_id == project_id)
        .order_by(Task.id)
        .options(selectinload(Task.labels))
    )
    result = await db.scalars(statement)
    return result.all()


async def create_task(
    db: AsyncSession, project_id: int, data: TaskCreate, *, created_by: int
) -> Task:
    result = await db.execute(
        select(Workspace.id, Workspace.owner_id)
        .join(Project, Project.workspace_id == Workspace.id)
        .where(Project.id == project_id)
        .with_for_update(read=True)
    )
    workspace = result.one_or_none()
    if workspace is None:
        raise ProjectNotFoundError()
    if workspace.owner_id != created_by:
        role = await db.scalar(
            select(WorkspaceMember.role)
            .where(
                WorkspaceMember.workspace_id == workspace.id,
                WorkspaceMember.user_id == created_by,
            )
            .with_for_update(read=True)
        )
        if role != WorkspaceRole.EDITOR:
            raise WorkspaceWriteForbiddenError()

    user_ids = {created_by}
    if data.assignee_id is not None:
        user_ids.add(data.assignee_id)
    users = await db.scalars(
        select(User.id)
        .where(User.id.in_(user_ids))
        .order_by(User.id)
        .with_for_update(read=True, key_share=True)
    )
    existing_ids = set(users)
    if created_by not in existing_ids:
        raise AuthenticationError()
    if data.assignee_id is not None and data.assignee_id not in existing_ids:
        raise InvalidTaskReferenceError(TASK_ASSIGNEE_NOT_FOUND)

    label_ids = set(data.label_ids)
    labels = []
    if label_ids:
        result = await db.scalars(
            select(Label)
            .where(Label.project_id == project_id, Label.id.in_(label_ids))
            .order_by(Label.id)
            .with_for_update(read=True)
        )
        labels = list(result)
        if len(labels) != len(label_ids):
            raise InvalidTaskReferenceError(TASK_LABELS_OUTSIDE_PROJECT)

    task = Task(
        project_id=project_id,
        created_by=created_by,
        labels=labels,
        **data.model_dump(exclude={"label_ids"}),
    )
    db.add(task)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise
    return task
