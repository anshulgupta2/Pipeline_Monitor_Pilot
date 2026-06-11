"""Downstream termination/suspension skill."""

from __future__ import annotations

from src.integrations.snowflake_client import SnowflakeClient
from src.models.task_event import TaskState
from src.utils.logger import get_logger

logger = get_logger("terminate_agent")


class TerminateAgent:
    def __init__(self, sf_client: SnowflakeClient) -> None:
        self.sf_client = sf_client

    def terminate_or_suspend(self, task_full_names: list[str]) -> list[dict]:
        actions: list[dict] = []
        for task in task_full_names:
            latest = self.sf_client.get_latest_task_state(task) or {}
            state = str(latest.get("STATE") or latest.get("state") or "").upper()
            query_id = str(latest.get("QUERY_ID") or latest.get("query_id") or "")
            if state == TaskState.EXECUTING.value and query_id:
                self.sf_client.cancel_query(query_id)
                self.sf_client.suspend_task(task)
                actions.append({"task": task, "action": "cancel_query_and_suspend", "query_id": query_id})
                logger.info("Cancelled in-progress and suspended %s", task)
            else:
                self.sf_client.suspend_task(task)
                actions.append({"task": task, "action": "suspend_only", "state": state})
                logger.info("Suspended downstream task %s", task)
        return actions
