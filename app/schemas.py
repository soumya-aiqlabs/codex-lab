from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class TaskStatus(str, Enum):
    open = "open"
    done = "done"


class TaskPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Task(BaseModel):
    id: int
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    created_at: datetime
    completed_at: datetime | None = None


class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=80)
    description: str = Field(default="", max_length=200)
    priority: TaskPriority = TaskPriority.medium


class TaskFilters(BaseModel):
    """Optional task filters; all supplied conditions must match."""

    model_config = ConfigDict(extra="forbid")

    id: int | None = None
    title: str | None = Field(
        default=None, min_length=1, description="Case-insensitive title substring."
    )
    description: str | None = Field(
        default=None, min_length=1, description="Case-insensitive description substring."
    )
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    created_at: AwareDatetime | None = Field(
        default=None, description="Exact creation time, including a timezone."
    )
    completed_at: AwareDatetime | Literal["null"] | None = Field(
        default=None,
        description="Exact completion time with a timezone, or 'null' for no timestamp.",
    )
    q: str | None = Field(
        default=None,
        min_length=1,
        description="Case-insensitive text search across title and description.",
    )
