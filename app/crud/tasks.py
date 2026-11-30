from collections.abc import Sequence

from psycopg.errors import ForeignKeyViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    InvalidTaskReferenceError,
    ProjectNotFoundError,
    TaskCreatorUnavailableError,
)
from app.core.messages import TASK_ASSIGNEE_NOT_FOUND, TASK_LABELS_OUTSIDE_PROJECT
from app.models.label import Label
from app.models.task import Task
from app.models.user import User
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
        raise TaskCreatorUnavailableError()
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
    except IntegrityError as exc:
        await db.rollback()
        # The project can be deleted after the route dependency loads it.
        if (
            isinstance(exc.orig, ForeignKeyViolation)
            and exc.orig.diag.constraint_name == "tasks_project_id_fkey"
        ):
            raise ProjectNotFoundError() from exc
        raise
    return task
