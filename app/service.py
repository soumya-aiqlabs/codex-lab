from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .store import load_tasks, next_task_id, save_tasks


def _matches_filter(task: dict[str, Any], field: str, expected: Any) -> bool:
    actual = task[field]
    if field in ("title", "description"):
        return expected.casefold() in actual.casefold()
    if field == "completed_at" and expected == "null":
        return actual is None
    if isinstance(expected, datetime):
        return actual is not None and datetime.fromisoformat(actual) == expected
    return actual == expected


def list_tasks(
    status: str | None = None, q: str | None = None, **filters: Any
) -> list[dict[str, Any]]:
    """Return tasks matching every field filter and optional text search."""
    if status is not None:
        filters["status"] = status
    search = q.casefold() if q is not None else None

    return [
        task
        for task in load_tasks()
        if all(_matches_filter(task, field, value) for field, value in filters.items())
        and (
            search is None
            or any(search in task[field].casefold() for field in ("title", "description"))
        )
    ]


def get_task(task_id: int) -> dict[str, Any] | None:
    """Find a single task by ID."""
    tasks = load_tasks()
    return next((task for task in tasks if task["id"] == task_id), None)


def create_task(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a new task and persist it."""
    tasks = load_tasks()
    task = {
        "id": next_task_id(tasks),
        "title": payload["title"],
        "description": payload["description"],
        "status": "open",
        "priority": payload["priority"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
    }
    tasks.append(task)
    save_tasks(tasks)
    return task


def complete_task(task_id: int) -> dict[str, Any] | None:
    """Mark a task as completed and persist the updated task list."""
    tasks = load_tasks()

    for task in tasks:
        if task["id"] == task_id:
            task["status"] = "done"
            task["completed_at"] = datetime.now(timezone.utc).isoformat()
            save_tasks(tasks)
            return task

    return None
