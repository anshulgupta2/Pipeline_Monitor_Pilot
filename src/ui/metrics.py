"""Build execution monitor metrics and per-task rows for the UI."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from src.config.policy_loader import get_pipeline_task, load_task_policy


def _parse_dt(value: Any) -> datetime | None:
    if not value:
        return None
    raw = str(value).replace("Z", "+00:00")
    for fmt in ("%Y-%m-%d %H:%M:%S.%f%z", "%Y-%m-%d %H:%M:%S%z", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw[:26], fmt.replace("%z", "") if "%z" not in raw else fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def _duration_str(start: Any, end: Any) -> str:
    s, e = _parse_dt(start), _parse_dt(end)
    if not s or not e:
        return "—"
    secs = int((e - s).total_seconds())
    if secs < 0:
        return "—"
    m, sec = divmod(secs, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}h {m}m {sec}s"
    if m:
        return f"{m}m {sec}s"
    return f"{sec}s"


def build_task_rows(
    task_keys: list[str],
    steps: list[dict[str, Any]] | None = None,
    *,
    running_task_key: str | None = None,
) -> list[dict[str, Any]]:
    policy = load_task_policy()
    rows: dict[str, dict[str, Any]] = {}

    for tk in task_keys:
        cfg = get_pipeline_task(policy, tk) or {}
        rows[tk] = {
            "task_key": tk,
            "task_name": cfg.get("task_name", tk),
            "description": cfg.get("description", ""),
            "execution_status": "PENDING",
            "dq_status": "PENDING",
            "dq_executed": None,
            "dq_pass": None,
            "dq_fail": None,
            "start_time": "—",
            "end_time": "—",
            "duration": "—",
            "failure_reason": "",
        }

    for step in steps or []:
        tk = step.get("task_key")
        if not tk or tk not in rows:
            continue

        row = rows[tk]
        if step.get("action") == "check_task":
            result = step.get("result") or step
            if step.get("executed_today") or result.get("executed_today"):
                st = str(result.get("status_today") or result.get("state") or step.get("last_status") or "UNKNOWN").upper()
                row["execution_status"] = "SUCCEEDED" if st in {"SUCCESSFUL", "SUCCEEDED"} else st
            else:
                row["execution_status"] = "NOT_RUN_TODAY"
            row["start_time"] = str(
                result.get("query_start_time") or result.get("scheduled_time") or step.get("last_execution_date") or "—"
            )
            row["end_time"] = str(result.get("completed_time") or step.get("last_execution_date") or "—")
            row["duration"] = _duration_str(row["start_time"], row["end_time"])
            if row["execution_status"] not in {"SUCCEEDED", "SUCCESSFUL"} and step.get("message"):
                row["failure_reason"] = str(step.get("message"))

        elif step.get("action") == "run_dq":
            status = str(step.get("status", "")).upper()
            if status == "SKIPPED":
                row["dq_status"] = "SKIPPED"
                row["failure_reason"] = step.get("message", row["failure_reason"])
            elif step.get("validation_passed"):
                row["dq_status"] = "PASS"
            else:
                row["dq_status"] = "FAIL"
                row["failure_reason"] = (
                    step.get("raw_message") or step.get("message") or row["failure_reason"] or "DQ validation failed"
                )
            row["dq_executed"] = step.get("dqm_executed")
            row["dq_pass"] = step.get("dqm_pass")
            row["dq_fail"] = step.get("dqm_fail")

    if running_task_key and running_task_key in rows:
        row = rows[running_task_key]
        has_check = any(
            s.get("task_key") == running_task_key and s.get("action") == "check_task" for s in (steps or [])
        )
        has_dq = any(
            s.get("task_key") == running_task_key and s.get("action") == "run_dq" for s in (steps or [])
        )
        if not has_check:
            row["execution_status"] = "RUNNING"
        elif has_check and not has_dq:
            row["dq_status"] = "RUNNING"
        elif has_dq:
            dq_step = next(
                (s for s in (steps or []) if s.get("task_key") == running_task_key and s.get("action") == "run_dq"),
                None,
            )
            if dq_step and not dq_step.get("validation_passed") and str(dq_step.get("status", "")).upper() not in {
                "FAIL",
                "SKIPPED",
                "SUCCESS",
            }:
                row["dq_status"] = "RUNNING"

    return [rows[tk] for tk in task_keys if tk in rows]


def build_tile_metrics(task_rows: list[dict[str, Any]], *, running_count: int = 0) -> dict[str, int]:
    successful = 0
    failed = 0
    dq_pass = 0
    dq_fail = 0

    for row in task_rows:
        es = str(row.get("execution_status", "")).upper()
        if es in {"SUCCEEDED", "SUCCESSFUL"}:
            successful += 1
        elif es in {"FAILED", "FAIL", "CANCELLED", "NOT_RUN_TODAY"}:
            failed += 1

        ds = str(row.get("dq_status", "")).upper()
        if ds == "PASS":
            dq_pass += 1
        elif ds == "FAIL":
            dq_fail += 1

    return {
        "running": running_count,
        "successful": successful,
        "failed": failed,
        "dq_pass": dq_pass,
        "dq_fail": dq_fail,
    }


def merge_steps_to_task_rows(
    task_keys: list[str],
    steps: list[dict[str, Any]],
    *,
    running_task_key: str | None = None,
    running_count: int = 0,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows = build_task_rows(task_keys, steps, running_task_key=running_task_key)
    metrics = build_tile_metrics(rows, running_count=running_count or (1 if running_task_key else 0))
    return rows, metrics
