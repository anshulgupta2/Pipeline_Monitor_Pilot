"""UI-friendly orchestration with live log callbacks."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

from src.config.policy_loader import get_pipeline, load_task_policy, list_enabled_pipelines
from src.orchestrator.pipeline_monitor import PipelineMonitor
from src.tools.run_task_dq import run_task_dq
from src.tools.task_status_check import check_pipeline_task

LogCallback = Callable[[dict[str, Any]], None]


def _emit(cb: LogCallback | None, level: str, message: str, **data: Any) -> None:
    if cb:
        cb(
            {
                "ts": datetime.now().strftime("%H:%M:%S"),
                "level": level,
                "message": message,
                **data,
            }
        )


def get_task_keys() -> list[str]:
    policy = load_task_policy()
    return list((policy.get("pipeline_tasks") or {}).keys())


def get_pipeline_keys() -> list[str]:
    policy = load_task_policy()
    return [k for k, _ in list_enabled_pipelines(policy)]


def run_check_task(task_key: str, log_cb: LogCallback | None = None) -> dict[str, Any]:
    _emit(log_cb, "INFO", f"Connecting to Snowflake — checking task `{task_key}`...", task_key=task_key)
    report = check_pipeline_task(task_key)
    _emit(
        log_cb,
        "SUCCESS" if report.get("executed_today") else "WARN",
        report.get("message", "Check complete"),
        stage="check_task",
        task_key=task_key,
        result=report,
    )
    return report


def run_dq_task(task_key: str, *, force_test: bool, log_cb: LogCallback | None = None) -> dict[str, Any]:
    mode = "FORCE TEST" if force_test else "PRODUCTION"
    _emit(log_cb, "INFO", f"Running DQM/DQ for `{task_key}` [{mode}]...", task_key=task_key)
    _emit(log_cb, "INFO", f"DQM procedure in progress for `{task_key}` — may take a few minutes...", task_key=task_key)
    result = run_task_dq(task_key, force_test=force_test)
    level = "SUCCESS" if result.get("validation_passed") else "ERROR"
    _emit(
        log_cb,
        level,
        result.get("message", "DQ complete"),
        stage="run_dq",
        task_key=task_key,
        result=result,
    )
    return result


def run_e2e_pipeline(
    task_keys: list[str],
    *,
    force_test: bool = False,
    log_cb: LogCallback | None = None,
) -> dict[str, Any]:
    _emit(log_cb, "INFO", f"Starting end-to-end pipeline ({len(task_keys)} tasks)", mode="E2E", force_test=force_test)
    summary: dict[str, Any] = {
        "force_test": force_test,
        "steps": [],
        "overall_status": "PENDING",
    }
    previous_dq_passed = force_test

    for idx, task_key in enumerate(task_keys, start=1):
        _emit(log_cb, "INFO", f"── Stage {idx}/{len(task_keys)}: {task_key} ──", task_key=task_key)

        check_entry = {
            "step": f"Check {task_key}",
            "task_key": task_key,
            "action": "check_task",
        }
        status_report = run_check_task(task_key, log_cb)
        check_entry.update(
            {
                "executed_today": status_report.get("executed_today"),
                "message": status_report.get("message"),
                "last_execution_date": status_report.get("last_execution_date") or status_report.get("completed_time"),
                "last_status": status_report.get("last_status") or status_report.get("state") or status_report.get("status_today"),
                "status": "PASS" if status_report.get("executed_today") else "WAITING",
                "result": status_report,
            }
        )
        summary["steps"].append(check_entry)

        can_run_dq = force_test
        if status_report.get("executed_today"):
            status_today = str(status_report.get("status_today") or status_report.get("state") or "").upper()
            can_run_dq = status_today in {"SUCCESSFUL", "SUCCEEDED"}
            check_entry["status_today"] = status_report.get("status_today") or status_report.get("state")

        if idx > 1 and not previous_dq_passed and not force_test:
            skip = {
                "step": f"Run DQ {task_key}",
                "task_key": task_key,
                "action": "run_dq",
                "status": "SKIPPED",
                "message": "Previous task DQ did not pass",
            }
            summary["steps"].append(skip)
            _emit(log_cb, "WARN", skip["message"], stage="run_dq", task_key=task_key, result=skip)
            summary["overall_status"] = "FAIL"
            break

        if not can_run_dq and not force_test:
            skip = {
                "step": f"Run DQ {task_key}",
                "task_key": task_key,
                "action": "run_dq",
                "status": "SKIPPED",
                "message": "Task not executed successfully today",
            }
            summary["steps"].append(skip)
            _emit(log_cb, "WARN", skip["message"], stage="run_dq", task_key=task_key, result=skip)
            summary["overall_status"] = "INCOMPLETE"
            break

        use_force = force_test or (not status_report.get("executed_today"))
        dq_result = run_dq_task(task_key, force_test=use_force, log_cb=log_cb)
        dq_entry = {
            "step": f"Run DQ {task_key}",
            "task_key": task_key,
            "action": "run_dq",
            "status": dq_result.get("status"),
            "validation_passed": dq_result.get("validation_passed"),
            "message": dq_result.get("message"),
            "result": dq_result,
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

    level = "SUCCESS" if summary["overall_status"] == "SUCCESS" else "ERROR" if summary["overall_status"] == "FAIL" else "WARN"
    _emit(log_cb, level, f"Pipeline finished — overall: {summary['overall_status']}", stage="summary", result=summary)
    return summary


def run_production_poll(pipeline_key: str | None, log_cb: LogCallback | None = None) -> list[dict[str, Any]]:
    _emit(log_cb, "INFO", "Starting production monitor poll cycle...", mode="PRODUCTION")
    monitor = PipelineMonitor(pipeline_key=pipeline_key)
    try:
        outcomes = monitor.run_once()
        if not outcomes:
            _emit(log_cb, "WARN", "No pipeline activity this cycle (outside window or no new events)")
            return []
        for outcome in outcomes:
            level = "SUCCESS" if outcome.get("status") in {"COMPLETED", "STEP_PASSED", "SUCCESS"} else "WARN"
            if outcome.get("status") == "FAIL":
                level = "ERROR"
            _emit(log_cb, level, f"Pipeline {outcome.get('pipeline')}: {outcome.get('status')}", stage="production", result=outcome)
        return outcomes
    finally:
        monitor.sf_client.close()
