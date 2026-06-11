"""Normalized Snowflake task history events."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class TaskState(str, Enum):
    SCHEDULED = "SCHEDULED"
    EXECUTING = "EXECUTING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    SKIPPED = "SKIPPED"
    FAILED_AND_AUTO_SUSPENDED = "FAILED_AND_AUTO_SUSPENDED"


@dataclass
class TaskEvent:
    task_name: str
    database_name: str
    schema_name: str
    state: TaskState
    scheduled_time: datetime | None
    query_start_time: datetime | None
    completed_time: datetime | None
    query_id: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    run_id: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def is_terminal(self) -> bool:
        return self.state in {
            TaskState.SUCCEEDED,
            TaskState.FAILED,
            TaskState.CANCELLED,
            TaskState.SKIPPED,
            TaskState.FAILED_AND_AUTO_SUSPENDED,
        }

    @property
    def is_success(self) -> bool:
        return self.state == TaskState.SUCCEEDED

    @property
    def qualified_name(self) -> str:
        return f"{self.database_name}.{self.schema_name}.{self.task_name}"

    @classmethod
    def from_history_row(cls, row: dict[str, Any]) -> TaskEvent:
        name = row.get("NAME") or row.get("name") or ""
        db = row.get("DATABASE_NAME") or row.get("database_name") or ""
        schema = row.get("SCHEMA_NAME") or row.get("schema_name") or ""
        state_raw = (row.get("STATE") or row.get("state") or "SCHEDULED").upper()
        try:
            state = TaskState(state_raw)
        except ValueError:
            state = TaskState.SCHEDULED

        scheduled = row.get("SCHEDULED_TIME") or row.get("scheduled_time")
        started = row.get("QUERY_START_TIME") or row.get("query_start_time")
        completed = row.get("COMPLETED_TIME") or row.get("completed_time")
        run_id = f"{name}|{scheduled}"

        return cls(
            task_name=name,
            database_name=db,
            schema_name=schema,
            state=state,
            scheduled_time=scheduled,
            query_start_time=started,
            completed_time=completed,
            query_id=row.get("QUERY_ID") or row.get("query_id"),
            error_code=str(row.get("ERROR_CODE") or row.get("error_code") or ""),
            error_message=str(row.get("ERROR_MESSAGE") or row.get("error_message") or ""),
            run_id=run_id,
            raw=dict(row),
        )
