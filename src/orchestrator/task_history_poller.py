"""Poll near-real-time task status from INFORMATION_SCHEMA.TASK_HISTORY."""

from __future__ import annotations

from src.integrations.snowflake_client import SnowflakeClient
from src.models.task_event import TaskEvent
from src.state.task_cursor_store import TaskCursorStore


class TaskHistoryPoller:
    def __init__(self, sf_client: SnowflakeClient, cursor_store: TaskCursorStore, lookback_hours: int = 24) -> None:
        self.sf_client = sf_client
        self.cursor_store = cursor_store
        self.lookback_hours = lookback_hours

    def poll_new_events(self) -> list[TaskEvent]:
        rows = self.sf_client.fetch_task_history(lookback_hours=self.lookback_hours)
        events: list[TaskEvent] = []
        for row in rows:
            event = TaskEvent.from_history_row(row)
            if not event.is_terminal:
                continue
            if self.cursor_store.is_new_run(event.qualified_name, event.run_id):
                events.append(event)
        return sorted(events, key=lambda e: e.scheduled_time or e.completed_time)

    def mark_processed(self, event: TaskEvent) -> None:
        self.cursor_store.mark_processed(event.qualified_name, event.run_id)
