"""Scheduled DQ runner: poll task success and trigger DQM validation on a weekly window."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from src.agents.notification_agent import NotificationAgent
from src.config.policy_loader import get_scheduled_job, load_task_policy
from src.config.settings import settings
from src.integrations.snowflake_client import SnowflakeClient
from src.state.task_cursor_store import TaskCursorStore
from src.utils.dqm_result_parser import evaluate_dqm_result
from src.utils.logger import get_logger
from src.utils.schedule import in_schedule_window

logger = get_logger("scheduled_dq_runner")


class ScheduledDQRunner:
    """Polls TASK_Execution_Status_Today and runs DQM validation when conditions are met."""

    def __init__(self, job_key: str = "LYNKUET_LAAD_DQ") -> None:
        self.task_policy = load_task_policy()
        self.job_key = job_key
        self.job_cfg = get_scheduled_job(self.task_policy, job_key)
        if not self.job_cfg:
            raise ValueError(f"Scheduled job not found in task_policy.yaml: {job_key}")

        self.sf_client = SnowflakeClient(
            database=self.task_policy.get("database") or settings.snowflake.DATABASE,
            schema=self.task_policy.get("schema") or settings.snowflake.SCHEMA,
        )
        self.cursor_store = TaskCursorStore(settings.state_dir / f"scheduled_{job_key.lower()}.json")
        self.notification_agent = NotificationAgent()
        self._schedule = self.job_cfg.get("schedule", {})

    def run_forever(self) -> None:
        poll_sec = int(self.job_cfg.get("poll_interval_sec") or settings.monitor.POLL_INTERVAL_SEC)
        logger.info(
            "Starting scheduled DQ runner job=%s poll=%ss window=%s after %s %s",
            self.job_key,
            poll_sec,
            self._schedule.get("day_of_week", "friday"),
            self._schedule.get("after_time", "17:00"),
            self._schedule.get("timezone", "Asia/Kolkata"),
        )
        try:
            while True:
                self.run_once()
                time.sleep(poll_sec)
        finally:
            self.sf_client.close()

    def run_once(self) -> dict[str, Any] | None:
        if not self.job_cfg.get("enabled", True):
            logger.info("Scheduled job %s is disabled", self.job_key)
            return None

        if not self._in_schedule_window():
            logger.info("Outside schedule window for %s; skipping poll", self.job_key)
            return {"status": "SKIPPED", "reason": "outside_schedule_window"}

        task_name = self.job_cfg["task_name"]
        status_row = self.sf_client.get_task_execution_status_today(task_name)
        if not status_row:
            logger.info("No completed run found yet for task %s", task_name)
            return {"status": "WAITING", "reason": "no_completed_run"}

        execution_status = str(status_row.get("TASK_EXECUTION_STATUS_TODAY") or status_row.get("Task_Execution_Status_Today") or "")
        logger.info(
            "Task %s latest state=%s status_today=%s completed=%s",
            task_name,
            status_row.get("STATE"),
            execution_status,
            status_row.get("COMPLETED_TIME"),
        )

        if execution_status != "Successful":
            return {
                "status": "WAITING",
                "reason": "task_not_successful_today",
                "task_status": execution_status,
            }

        run_id = self._build_run_id(status_row)
        if not self.cursor_store.is_new_run(self.job_key, run_id):
            logger.info("DQM already executed for run %s", run_id)
            return {"status": "SKIPPED", "reason": "already_processed", "run_id": run_id}

        dqm_cfg = self.job_cfg.get("on_task_success", {})
        call_sql = dqm_cfg.get("call_sql", "")
        if not call_sql:
            raise ValueError(f"Missing on_task_success.call_sql for scheduled job {self.job_key}")

        logger.info("Task succeeded today; executing DQM validation for %s", self.job_key)
        dqm_result = self.sf_client.call_procedure(call_sql)
        dqm_eval = evaluate_dqm_result(dqm_result)

        logger.info(
            "DQM result: executed=%s pass=%s fail=%s validation_passed=%s",
            dqm_eval.get("executed"),
            dqm_eval.get("pass"),
            dqm_eval.get("fail"),
            dqm_eval.get("validation_passed"),
        )

        validation_passed = bool(dqm_eval.get("validation_passed"))
        outcome = {
            "status": "SUCCESS" if validation_passed else "FAIL",
            "job": self.job_key,
            "task_name": task_name,
            "run_id": run_id,
            "task_row": status_row,
            "dqm_result": dqm_result,
            "dqm_evaluation": dqm_eval,
        }

        if not validation_passed:
            self.notification_agent.notify_failure(
                {
                    "incident_type": "scheduled_dq_failure",
                    "job": self.job_key,
                    "task_name": task_name,
                    "run_id": run_id,
                    "dqm_evaluation": dqm_eval,
                    "executed_qcs": dqm_eval.get("executed"),
                    "pass_qcs": dqm_eval.get("pass"),
                    "fail_qcs": dqm_eval.get("fail"),
                    "raw_message": dqm_eval.get("raw_message"),
                }
            )
        else:
            logger.info(
                "DQM validation passed for %s (%s/%s QCs passed)",
                self.job_key,
                dqm_eval.get("pass"),
                dqm_eval.get("executed"),
            )

        self.cursor_store.mark_processed(self.job_key, run_id)
        return outcome

    def _in_schedule_window(self) -> bool:
        return in_schedule_window(self._schedule)

    @staticmethod
    def _build_run_id(status_row: dict[str, Any]) -> str:
        query_id = status_row.get("QUERY_ID") or status_row.get("query_id") or ""
        completed = status_row.get("COMPLETED_TIME") or status_row.get("completed_time") or ""
        return f"{query_id}|{completed}"
