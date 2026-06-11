"""Run DQ/DQM checks for a pipeline task (with optional test override)."""

from __future__ import annotations

import json
from typing import Any

from src.config.policy_loader import get_pipeline_task, load_task_policy
from src.integrations.snowflake_client import SnowflakeClient
from src.orchestrator.check_executor import CheckExecutor


def run_task_dq(task_key: str, *, force_test: bool = False) -> dict[str, Any]:
    """
    Run on_success checks for a pipeline task.

    force_test=True skips pipeline order and 'executed today' requirements.
    """
    policy = load_task_policy()
    task_cfg = get_pipeline_task(policy, task_key)
    if not task_cfg:
        raise ValueError(f"Task key not found in pipeline_tasks: {task_key}")

    snowflake_task_name = task_cfg.get("task_name") or task_key
    sf_client = SnowflakeClient(
        database=policy.get("database"),
        schema=policy.get("schema"),
    )
    try:
        task_report: dict[str, Any] = {
            "task_key": task_key,
            "snowflake_task_name": snowflake_task_name,
            "force_test": force_test,
        }

        if not force_test:
            status = sf_client.get_task_status_report(snowflake_task_name)
            task_report["task_status"] = status
            if not status.get("executed_today"):
                return {
                    **task_report,
                    "status": "SKIPPED",
                    "message": "Task not executed today. Use --force-test to run DQs anyway.",
                    "last_execution_date": status.get("last_execution_date"),
                    "last_status": status.get("last_status"),
                }
            if status.get("last_status") != "SUCCEEDED" and status.get("state") != "SUCCEEDED":
                if str(status.get("status_today", "")).upper() not in {"SUCCESSFUL", "SUCCEEDED"}:
                    return {
                        **task_report,
                        "status": "SKIPPED",
                        "message": "Task did not succeed today.",
                        "task_status": status,
                    }

        executor = CheckExecutor(sf_client, policy)
        check_result = executor.run_on_success(task_cfg.get("on_success"))
        passed = bool(check_result.get("validation_passed"))

        return {
            **task_report,
            "status": "SUCCESS" if passed else "FAIL",
            "validation_passed": passed,
            "check_result": check_result,
            "message": "DQ validation passed" if passed else "DQ validation failed",
        }
    finally:
        sf_client.close()


def print_dq_result(result: dict[str, Any]) -> None:
    print("\n" + "=" * 60)
    print("DQ / DQM CHECK RESULT")
    print("=" * 60)
    print(f"Task key:        {result.get('task_key')}")
    print(f"Snowflake task:  {result.get('snowflake_task_name')}")
    if result.get("force_test"):
        print("Mode:            FORCE TEST (pipeline gates bypassed)")
    print(f"Result:          {result.get('message')}")
    print(f"Status:          {result.get('status')}")

    check_result = result.get("check_result") or {}
    for item in check_result.get("results", []):
        if item.get("type") == "dqm_procedure":
            ev = item.get("dqm_evaluation") or {}
            print(f"  DQM executed:  {ev.get('executed')}")
            print(f"  DQM pass:      {ev.get('pass')}")
            print(f"  DQM fail:      {ev.get('fail')}")
            print(f"  Raw message:   {ev.get('raw_message', '')[:120]}...")

    print("=" * 60)
    print(json.dumps(result, indent=2, default=str))
