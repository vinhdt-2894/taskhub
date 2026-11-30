from datetime import date, datetime
from typing import Annotated

from pydantic import ConfigDict, Field, PositiveInt, field_validator

from app.constants import TASK_TITLE_MAX_LENGTH, TASK_TITLE_MIN_LENGTH
from app.core.messages import TASK_DUE_DATE_IN_PAST
from app.enums import TaskPriority, TaskStatus
from app.schemas.base import BaseSchema
from app.schemas.label import LabelResponse


class TaskCreate(BaseSchema):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[
        str, Field(min_length=TASK_TITLE_MIN_LENGTH, max_length=TASK_TITLE_MAX_LENGTH)
    ]
    description: str | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: date | None = None
    assignee_id: PositiveInt | None = None
    label_ids: list[PositiveInt] = Field(default_factory=list)

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: date | None) -> date | None:
        if value is not None and value < date.today():
            raise ValueError(TASK_DUE_DATE_IN_PAST)
        return value


class TaskResponse(BaseSchema):
    id: int
    project_id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    created_by: int
    assignee_id: int | None
    created_at: datetime
    labels: list[LabelResponse]
