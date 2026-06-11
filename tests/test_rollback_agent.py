from datetime import datetime

from src.agents.rollback_agent import RollbackAgent
from src.models.incident import Incident, IncidentStatus
from src.models.task_event import TaskEvent, TaskState


class DummyClient:
    def __init__(self):
        self.latest = {}

    def get_latest_task_state(self, task):
        return self.latest.get(task)


class DummyExecutor:
    def verify_time_travel_available(self, table, restore):
        return True

    def time_travel_restore_table(self, table, restore, method="CLONE_REPLACE"):
        return f"Restored {table} at {restore}"


def test_detect_rollback_required_when_downstream_succeeded():
    client = DummyClient()
    client.latest["DB.SCH.TASK2"] = {"STATE": "SUCCEEDED", "QUERY_ID": "q1", "COMPLETED_TIME": "2026-01-01"}
    agent = RollbackAgent(client, DummyExecutor(), {"time_travel": {"offset_seconds_before_completion": 60}})
    event = TaskEvent(
        task_name="TASK1",
        database_name="DB",
        schema_name="SCH",
        state=TaskState.SUCCEEDED,
        scheduled_time=datetime(2026, 1, 1, 10, 0, 0),
        query_start_time=datetime(2026, 1, 1, 10, 1, 0),
        completed_time=datetime(2026, 1, 1, 10, 2, 0),
    )
    impacted = agent.detect_rollback_required(event, ["DB.SCH.TASK2"])
    assert len(impacted) == 1
    assert impacted[0]["state"] == "SUCCEEDED"


def test_execute_rollback_after_approval():
    incident = Incident(
        parent_task="TASK1",
        rollback_tables=["DB.SCH.TBL1"],
        rollback_timestamp=datetime(2026, 1, 1, 10, 0, 0),
        status=IncidentStatus.ROLLBACK_APPROVED,
    )
    agent = RollbackAgent(DummyClient(), DummyExecutor(), {"default_restore_method": "CLONE_REPLACE"})
    results = agent.execute_rollback(incident)
    assert results[0]["status"] == "SUCCESS"
    assert incident.status == IncidentStatus.ROLLBACK_COMPLETED
