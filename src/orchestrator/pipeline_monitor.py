"""Sequential pipeline monitor: check tasks in developer-defined order with DQ gating."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from src.agents.notification_agent import NotificationAgent
from src.config.policy_loader import (
    get_pipeline,
    get_pipeline_task,
    list_enabled_pipelines,
    load_task_policy,
)
from src.config.settings import settings
from src.integrations.snowflake_client import SnowflakeClient
from src.orchestrator.check_executor import CheckExecutor
from src.utils.schedule import in_schedule_window
from src.state.pipeline_state_store import PipelineStateStore, PipelineStatus
from src.utils.logger import get_logger

logger = get_logger("pipeline_monitor")


class PipelineMonitor:
    """Monitors an ordered list of tasks; advances only when current task DQs pass."""

    def __init__(self, pipeline_key: str | None = None) -> None:
        self.task_policy = load_task_policy()
        self.pipeline_key_filter = pipeline_key
        self.sf_client = SnowflakeClient(
            database=self.task_policy.get("database") or settings.snowflake.DATABASE,
            schema=self.task_policy.get("schema") or settings.snowflake.SCHEMA,
        )
        self.check_executor = CheckExecutor(self.sf_client, self.task_policy)
        self.state_store = PipelineStateStore()
        self.notification_agent = NotificationAgent()

    def run_forever(self) -> None:
        pipelines = self._pipelines_to_run()
        poll_sec = min(int(p.get("poll_interval_sec", settings.monitor.POLL_INTERVAL_SEC)) for p in pipelines)
        logger.info("Starting pipeline monitor for %s pipeline(s), poll=%ss", len(pipelines), poll_sec)
        try:
            while True:
                self.run_once()
                time.sleep(poll_sec)
        finally:
            self.sf_client.close()

    def run_once(self) -> list[dict[str, Any]]:
        outcomes: list[dict[str, Any]] = []
        for pipeline_key, pipeline_cfg in self._pipelines_to_run():
            outcome = self._process_pipeline(pipeline_key, pipeline_cfg)
            if outcome:
                outcomes.append(outcome)
        if not outcomes:
            logger.info("No pipeline activity in this cycle")
        return outcomes

    def _pipelines_to_run(self) -> list[tuple[str, dict[str, Any]]]:
        if self.pipeline_key_filter:
            cfg = get_pipeline(self.task_policy, self.pipeline_key_filter)
            if not cfg or not cfg.get("enabled", True):
                raise ValueError(f"Pipeline not found or disabled: {self.pipeline_key_filter}")
            return [(self.pipeline_key_filter, cfg)]
        return list_enabled_pipelines(self.task_policy)

    def _process_pipeline(self, pipeline_key: str, pipeline_cfg: dict[str, Any]) -> dict[str, Any] | None:
        if not pipeline_cfg.get("enabled", True):
            return None

        if not self._in_schedule_window(pipeline_cfg.get("schedule", {})):
            logger.info("Pipeline %s outside schedule window; skipping", pipeline_key)
            return {"pipeline": pipeline_key, "status": "SKIPPED", "reason": "outside_schedule_window"}

        execution_order: list[str] = pipeline_cfg.get("execution_order") or []
        if not execution_order:
            logger.warning("Pipeline %s has empty execution_order", pipeline_key)
            return {"pipeline": pipeline_key, "status": "ERROR", "reason": "empty_execution_order"}

        pipeline_run_id = self._pipeline_run_id()
        state = self.state_store.reset_if_new_run(pipeline_key, pipeline_run_id)

        if state.get("status") == PipelineStatus.COMPLETED.value:
            logger.info("Pipeline %s already completed for run %s", pipeline_key, pipeline_run_id)
            return {"pipeline": pipeline_key, "status": "SKIPPED", "reason": "pipeline_already_completed"}

        if state.get("status") == PipelineStatus.FAILED.value:
            logger.info("Pipeline %s failed for run %s; waiting for next run window", pipeline_key, pipeline_run_id)
            return {"pipeline": pipeline_key, "status": "SKIPPED", "reason": "pipeline_failed"}

        step_idx = int(state.get("current_step", 0))
        if step_idx >= len(execution_order):
            self.state_store.mark_completed(pipeline_key)
            return {"pipeline": pipeline_key, "status": "COMPLETED", "reason": "all_steps_done"}

        task_key = execution_order[step_idx]
        task_cfg = get_pipeline_task(self.task_policy, task_key)
        if not task_cfg:
            return {"pipeline": pipeline_key, "status": "ERROR", "reason": f"unknown_task_key:{task_key}"}

        snowflake_task_name = task_cfg.get("task_name") or task_key
        logger.info(
            "Pipeline %s step %s/%s: checking task %s (%s)",
            pipeline_key,
            step_idx + 1,
            len(execution_order),
            task_key,
            snowflake_task_name,
        )

        status_row = self.sf_client.get_task_execution_status_today(snowflake_task_name)
        if not status_row:
            return {
                "pipeline": pipeline_key,
                "status": "WAITING",
                "reason": "no_completed_run",
                "step": step_idx,
                "task_key": task_key,
            }

        execution_status = str(
            status_row.get("TASK_EXECUTION_STATUS_TODAY")
            or status_row.get("Task_Execution_Status_Today")
            or ""
        )
        if execution_status != "Successful":
            return {
                "pipeline": pipeline_key,
                "status": "WAITING",
                "reason": "task_not_successful_today",
                "step": step_idx,
                "task_key": task_key,
                "task_status": execution_status,
            }

        run_id = self._build_run_id(status_row)
        if self.state_store.is_step_already_passed(pipeline_key, task_key, run_id):
            logger.info("Step %s already passed for run_id=%s; syncing progress", task_key, run_id)
            self.state_store.sync_step_index(pipeline_key, step_idx)
            if step_idx + 1 >= len(execution_order):
                self.state_store.mark_completed(pipeline_key)
                return {"pipeline": pipeline_key, "status": "COMPLETED", "task_key": task_key}
            return {
                "pipeline": pipeline_key,
                "status": "ADVANCED",
                "task_key": task_key,
                "next_step": step_idx + 1,
            }

        check_result = self.check_executor.run_on_success(task_cfg.get("on_success"))
        if not check_result.get("validation_passed"):
            self.state_store.mark_failed(pipeline_key, task_key=task_key, run_id=run_id, check_result=check_result)
            self.notification_agent.notify_failure(
                {
                    "incident_type": "pipeline_dq_failure",
                    "pipeline": pipeline_key,
                    "task_key": task_key,
                    "step": step_idx + 1,
                    "total_steps": len(execution_order),
                    "run_id": run_id,
                    "check_result": check_result,
                }
            )
            return {
                "pipeline": pipeline_key,
                "status": "FAIL",
                "task_key": task_key,
                "step": step_idx,
                "check_result": check_result,
            }

        self.state_store.mark_step_complete(
            pipeline_key,
            task_key=task_key,
            run_id=run_id,
            check_result=check_result,
        )

        if step_idx + 1 >= len(execution_order):
            self.state_store.mark_completed(pipeline_key)
            logger.info("Pipeline %s completed all %s steps", pipeline_key, len(execution_order))
            return {
                "pipeline": pipeline_key,
                "status": "COMPLETED",
                "task_key": task_key,
                "total_steps": len(execution_order),
            }

        next_task = execution_order[step_idx + 1]
        logger.info("Pipeline %s step %s passed; advancing to %s", pipeline_key, task_key, next_task)
        return {
            "pipeline": pipeline_key,
            "status": "STEP_PASSED",
            "task_key": task_key,
            "next_task_key": next_task,
            "step": step_idx + 1,
            "total_steps": len(execution_order),
        }

    @staticmethod
    def _pipeline_run_id() -> str:
        return datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")

    @staticmethod
    def _build_run_id(status_row: dict[str, Any]) -> str:
        query_id = status_row.get("QUERY_ID") or status_row.get("query_id") or ""
        completed = status_row.get("COMPLETED_TIME") or status_row.get("completed_time") or ""
        return f"{query_id}|{completed}"

    @staticmethod
    def _in_schedule_window(schedule: dict[str, Any]) -> bool:
        return in_schedule_window(schedule)
