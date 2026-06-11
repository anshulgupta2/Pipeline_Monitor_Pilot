from datetime import datetime

from src.models.task_event import TaskEvent, TaskState
from src.state.task_cursor_store import TaskCursorStore


def test_task_event_run_id_and_qualified_name():
    event = TaskEvent(
        task_name="TASK1",
        database_name="DB",
        schema_name="SCH",
        state=TaskState.SUCCEEDED,
        scheduled_time=datetime(2026, 1, 1, 10, 0, 0),
        query_start_time=datetime(2026, 1, 1, 10, 1, 0),
        completed_time=datetime(2026, 1, 1, 10, 2, 0),
    )
    assert event.qualified_name == "DB.SCH.TASK1"
    assert "TASK1|" in event.run_id or event.run_id == ""


def test_cursor_store_idempotency(tmp_path):
    store = TaskCursorStore(tmp_path / "cursors.json")
    task = "DB.SCH.TASK1"
    assert store.is_new_run(task, "r1")
    store.mark_processed(task, "r1")
    assert not store.is_new_run(task, "r1")
    assert store.is_new_run(task, "r2")
