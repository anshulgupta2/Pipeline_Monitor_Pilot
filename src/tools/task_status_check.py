"""Step-by-step task status check for pipeline tasks."""

from __future__ import annotations

import json
from typing import Any

from src.config.policy_loader import get_pipeline_task, load_task_policy
from src.integrations.snowflake_client import SnowflakeClient


def check_pipeline_task(task_key: str = "TASK_IQVIA_LAAD_L1") -> dict[str, Any]:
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
        report = sf_client.get_task_status_report(snowflake_task_name)
        report["task_key"] = task_key
        return report
    finally:
        sf_client.close()


def print_task_status_report(report: dict[str, Any]) -> None:
    print("\n" + "=" * 60)
    print("TASK STATUS CHECK")
    print("=" * 60)
    print(f"Task key:       {report.get('task_key', '')}")
    print(f"Snowflake task: {report.get('task_name', '')}")

    if not report.get("found"):
        print(f"Result:         {report.get('message')}")
        print("=" * 60)
        return

    if report.get("executed_today"):
        print(f"Result:         {report.get('message')}")
        print(f"Status today:   {report.get('status_today')}")
        print(f"State:          {report.get('state')}")
        print(f"Completed:      {report.get('completed_time')}")
        print(f"Scheduled:      {report.get('scheduled_time')}")
        print(f"Query ID:       {report.get('query_id')}")
        if report.get("error_message"):
            print(f"Error:          {report.get('error_message')}")
    else:
        print(f"Result:         {report.get('message')}")
        print(f"Last execution: {report.get('last_execution_date')}")
        print(f"Last status:    {report.get('last_status')}")
        print(f"Last query ID:  {report.get('last_query_id')}")

    print("=" * 60)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    import sys

    key = sys.argv[1] if len(sys.argv) > 1 else "TASK_IQVIA_LAAD_L1"
    result = check_pipeline_task(key)
    print_task_status_report(result)
