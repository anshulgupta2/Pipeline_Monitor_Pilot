"""Rollback-required detection and Time Travel rollback skill."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from src.integrations.snowflake_client import SnowflakeClient, SnowflakeExecutor
from src.models.incident import Incident, IncidentStatus
from src.models.task_event import TaskEvent, TaskState
from src.utils.logger import get_logger

logger = get_logger("rollback_agent")


class RollbackAgent:
    def __init__(self, sf_client: SnowflakeClient, executor: SnowflakeExecutor, rollback_policy: dict[str, Any]) -> None:
        self.sf_client = sf_client
        self.executor = executor
        self.rollback_policy = rollback_policy

    def detect_rollback_required(
        self,
        parent_event: TaskEvent,
        downstream_tasks: list[str],
    ) -> list[dict[str, Any]]:
        impacted: list[dict[str, Any]] = []
        for task_name in downstream_tasks:
            latest = self.sf_client.get_latest_task_state(task_name)
            if not latest:
                continue
            state = str(latest.get("STATE") or "").upper()
            if state in {TaskState.EXECUTING.value, TaskState.SUCCEEDED.value}:
                impacted.append(
                    {
                        "task": task_name,
                        "state": state,
                        "query_id": latest.get("QUERY_ID"),
                        "completed_time": str(latest.get("COMPLETED_TIME") or ""),
                    }
                )
        return impacted

    def compute_restore_timestamp(self, event: TaskEvent) -> str:
        offset = (
            self.rollback_policy.get("time_travel", {}).get("offset_seconds_before_completion", 60)
        )
        base = event.completed_time or event.scheduled_time
        if base is None:
            raise ValueError("Cannot compute restore timestamp without completed/scheduled time")
        restore_at = base - timedelta(seconds=int(offset))
        return restore_at.strftime("%Y-%m-%d %H:%M:%S")

    def execute_rollback(self, incident: Incident) -> list[dict[str, Any]]:
        if incident.status != IncidentStatus.ROLLBACK_APPROVED:
            raise ValueError("Rollback can only be executed after approval")
        if not incident.rollback_timestamp:
            raise ValueError("Rollback timestamp missing")

        method = self.rollback_policy.get("default_restore_method", "CLONE_REPLACE")
        restore_at = incident.rollback_timestamp.strftime("%Y-%m-%d %H:%M:%S")
        results: list[dict[str, Any]] = []
        for table in incident.rollback_tables:
            if self.rollback_policy.get("time_travel", {}).get("verify_retention", True):
                available = self.executor.verify_time_travel_available(table, restore_at)
                if not available:
                    results.append({"table": table, "status": "ERROR", "message": "Time Travel not available"})
                    continue
            msg = self.executor.time_travel_restore_table(table, restore_at, method=method)
            results.append({"table": table, "status": "SUCCESS", "message": msg})
        incident.status = IncidentStatus.ROLLBACK_COMPLETED
        incident.add_timeline("rollback_executed", {"results": results})
        logger.warning("Rollback completed for incident %s", incident.incident_id)
        return results
