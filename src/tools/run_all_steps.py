"""Run all monitoring steps in order and print a summary."""

from __future__ import annotations

import argparse
import json
from typing import Any

from src.tools.run_task_dq import run_task_dq
from src.tools.task_status_check import check_pipeline_task


DEFAULT_TASKS = [
    "TASK_IQVIA_LAAD_L1",
    "TASK_DIM_SRC_LAAD_LYN",
    "TASK_L2_FACT_LOAD_LYN",
]


def run_all_steps(
    task_keys: list[str] | None = None,
    *,
    force_test: bool = False,
) -> dict[str, Any]:
    tasks = task_keys or DEFAULT_TASKS
    summary: dict[str, Any] = {
        "force_test": force_test,
        "steps": [],
        "overall_status": "PENDING",
    }

    previous_dq_passed = force_test

    for idx, task_key in enumerate(tasks, start=1):
        step_label = f"Step {idx * 2 - 1}: Check {task_key}"
        status_report = check_pipeline_task(task_key)
        check_entry = {
            "step": step_label,
            "task_key": task_key,
            "action": "check_task",
            "executed_today": status_report.get("executed_today"),
            "message": status_report.get("message"),
            "last_execution_date": status_report.get("last_execution_date") or status_report.get("completed_time"),
            "last_status": status_report.get("last_status") or status_report.get("state") or status_report.get("status_today"),
        }
        summary["steps"].append(check_entry)

        can_run_dq = force_test
        if status_report.get("executed_today"):
            status_today = str(status_report.get("status_today") or status_report.get("state") or "").upper()
            can_run_dq = status_today in {"SUCCESSFUL", "SUCCEEDED"}
            check_entry["status_today"] = status_report.get("status_today") or status_report.get("state")

        dq_step_label = f"Step {idx * 2}: Run DQ for {task_key}"
        if idx > 1 and not previous_dq_passed and not force_test:
            summary["steps"].append(
                {
                    "step": dq_step_label,
                    "task_key": task_key,
                    "action": "run_dq",
                    "status": "SKIPPED",
                    "message": f"Skipped: previous task DQ did not pass (pipeline order)",
                }
            )
            summary["overall_status"] = "FAIL"
            break

        if not can_run_dq and not force_test:
            summary["steps"].append(
                {
                    "step": dq_step_label,
                    "task_key": task_key,
                    "action": "run_dq",
                    "status": "SKIPPED",
                    "message": "Skipped: task not executed successfully today (use --force-test to override)",
                }
            )
            if idx == 1:
                summary["overall_status"] = "INCOMPLETE"
            break

        use_force = force_test or (not status_report.get("executed_today"))
        dq_result = run_task_dq(task_key, force_test=use_force)
        dq_entry = {
            "step": dq_step_label,
            "task_key": task_key,
            "action": "run_dq",
            "status": dq_result.get("status"),
            "validation_passed": dq_result.get("validation_passed"),
            "message": dq_result.get("message"),
            "force_test": dq_result.get("force_test"),
        }
        eval_results = dq_result.get("check_result", {}).get("results", [])
        for item in eval_results:
            if item.get("type") == "dqm_procedure":
                ev = item.get("dqm_evaluation") or {}
                dq_entry["dqm_executed"] = ev.get("executed")
                dq_entry["dqm_pass"] = ev.get("pass")
                dq_entry["dqm_fail"] = ev.get("fail")
                dq_entry["raw_message"] = ev.get("raw_message")
        summary["steps"].append(dq_entry)

        previous_dq_passed = bool(dq_result.get("validation_passed"))
        if not previous_dq_passed:
            summary["overall_status"] = "FAIL"
            break

    if summary["overall_status"] == "PENDING":
        summary["overall_status"] = "SUCCESS" if previous_dq_passed else "INCOMPLETE"

    return summary


def print_summary(summary: dict[str, Any]) -> None:
    print("\n" + "=" * 70)
    print("RUN ALL STEPS - SUMMARY")
    print("=" * 70)
    if summary.get("force_test"):
        print("Mode: FORCE TEST (pipeline gates bypassed where needed)")
    print(f"Overall status: {summary.get('overall_status')}")
    print("-" * 70)

    for step in summary.get("steps", []):
        print(f"\n{step.get('step')}")
        print(f"  Task:     {step.get('task_key')}")
        print(f"  Action:   {step.get('action')}")
        if step.get("action") == "check_task":
            print(f"  Result:   {step.get('message')}")
            if step.get("executed_today"):
                print(f"  Status:   {step.get('status_today') or step.get('last_status')}")
            else:
                print(f"  Last run: {step.get('last_execution_date')}")
                print(f"  Last st:  {step.get('last_status')}")
        else:
            print(f"  Status:   {step.get('status')}")
            print(f"  Message:  {step.get('message')}")
            if step.get("dqm_executed") is not None:
                print(f"  DQM:      {step.get('dqm_pass')}/{step.get('dqm_executed')} passed (fail={step.get('dqm_fail')})")

    print("\n" + "=" * 70)
    print(json.dumps(summary, indent=2, default=str))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run all task check + DQ steps in order")
    parser.add_argument(
        "--force-test",
        action="store_true",
        help="Bypass 'executed today' and pipeline order gates",
    )
    parser.add_argument(
        "--tasks",
        nargs="+",
        default=DEFAULT_TASKS,
        help="Pipeline task keys in order (default: L1 -> DIM_SRC -> L2_FACT)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    summary = run_all_steps(args.tasks, force_test=args.force_test)
    print_summary(summary)


if __name__ == "__main__":
    main()
