"""Shared run execution logic for both screens."""

from __future__ import annotations

from typing import Any

import streamlit as st

from app.ui_components import append_log
from src.ui.metrics import merge_steps_to_task_rows
from src.ui.runner import run_check_task, run_dq_task, run_e2e_pipeline, run_production_poll


def _refresh_ui(
    *,
    log_placeholder=None,
    stage_placeholder=None,
    task_rows_placeholder=None,
    metrics_placeholder=None,
) -> None:
    from app.ui_components import render_logs, render_metric_tiles, render_stages, render_task_rows

    if log_placeholder is not None:
        with log_placeholder.container():
            render_logs()
    if stage_placeholder is not None:
        with stage_placeholder.container():
            render_stages(st.session_state.stages)
    if task_rows_placeholder is not None:
        with task_rows_placeholder.container():
            render_task_rows(st.session_state.task_rows)
    if metrics_placeholder is not None:
        with metrics_placeholder.container():
            render_metric_tiles(st.session_state.tile_metrics)


def execute_run(
    mode: str,
    *,
    e2e_tasks: list[str] | None = None,
    force_test: bool = False,
    selected_task: str | None = None,
    step_action: str | None = None,
    selected_pipeline: str | None = None,
    log_placeholder=None,
    task_rows_placeholder=None,
    metrics_placeholder=None,
    stage_placeholder=None,
    update_metrics: bool = True,
) -> None:
    st.session_state.logs = []
    st.session_state.stages = []
    st.session_state.summary = None
    st.session_state.running = True
    task_list = e2e_tasks or ([selected_task] if selected_task else [])
    st.session_state.active_task_keys = task_list
    st.session_state.current_task_key = task_list[0] if task_list else None

    if update_metrics and task_list:
        from src.ui.metrics import build_task_rows, build_tile_metrics

        st.session_state.task_rows = build_task_rows(
            task_list,
            running_task_key=st.session_state.current_task_key,
        )
        st.session_state.tile_metrics = build_tile_metrics(st.session_state.task_rows, running_count=1)
        _refresh_ui(
            log_placeholder=log_placeholder,
            stage_placeholder=stage_placeholder,
            task_rows_placeholder=task_rows_placeholder,
            metrics_placeholder=metrics_placeholder,
        )

    def _upsert_stage(stage: dict[str, Any]) -> None:
        tk = stage.get("task_key")
        action = stage.get("action")
        if not tk or not action:
            return
        for i, existing in enumerate(st.session_state.stages):
            if existing.get("task_key") == tk and existing.get("action") == action:
                st.session_state.stages[i] = stage
                return
        st.session_state.stages.append(stage)

    def _sync_metrics() -> None:
        if not update_metrics or not st.session_state.active_task_keys:
            return
        running_key = st.session_state.current_task_key if st.session_state.running else None
        running_count = 1 if st.session_state.running else 0
        rows, metrics = merge_steps_to_task_rows(
            st.session_state.active_task_keys,
            st.session_state.stages,
            running_task_key=running_key,
            running_count=running_count,
        )
        st.session_state.task_rows = rows
        st.session_state.tile_metrics = metrics

    def live_cb(entry: dict[str, Any]) -> None:
        append_log(entry)
        stage_name = entry.get("stage")
        result = entry.get("result") or {}
        task_key = entry.get("task_key")

        if task_key:
            st.session_state.current_task_key = task_key

        if stage_name == "check_task" and task_key and result:
            _upsert_stage(
                {
                    "step": f"Check {task_key}",
                    "task_key": task_key,
                    "action": "check_task",
                    "executed_today": result.get("executed_today"),
                    "message": result.get("message"),
                    "last_execution_date": result.get("last_execution_date") or result.get("completed_time"),
                    "last_status": result.get("last_status") or result.get("state") or result.get("status_today"),
                    "status": "PASS" if result.get("executed_today") else "WAITING",
                    "result": result,
                }
            )
        elif stage_name == "run_dq" and task_key:
            dq_stage: dict[str, Any] = {
                "step": f"Run DQ {task_key}",
                "task_key": task_key,
                "action": "run_dq",
                "status": result.get("status"),
                "validation_passed": result.get("validation_passed"),
                "message": result.get("message"),
                "result": result,
            }
            for item in (result.get("check_result") or {}).get("results", []):
                if item.get("type") == "dqm_procedure":
                    ev = item.get("dqm_evaluation") or {}
                    dq_stage["dqm_executed"] = ev.get("executed")
                    dq_stage["dqm_pass"] = ev.get("pass")
                    dq_stage["dqm_fail"] = ev.get("fail")
                    dq_stage["raw_message"] = ev.get("raw_message")
            if not dq_stage.get("status") and result.get("message"):
                dq_stage["status"] = (
                    "SKIPPED" if "skip" in str(result.get("message", "")).lower() else dq_stage.get("status")
                )
            _upsert_stage(dq_stage)

        _sync_metrics()
        _refresh_ui(
            log_placeholder=log_placeholder,
            stage_placeholder=stage_placeholder,
            task_rows_placeholder=task_rows_placeholder,
            metrics_placeholder=metrics_placeholder,
        )

    try:
        if mode == "End-to-End Pipeline":
            summary = run_e2e_pipeline(task_list, force_test=force_test, log_cb=live_cb)
            st.session_state.stages = summary.get("steps", [])
            st.session_state.summary = summary
            if task_list:
                rows, metrics = merge_steps_to_task_rows(task_list, st.session_state.stages)
                st.session_state.task_rows = rows
                st.session_state.tile_metrics = metrics

        elif mode == "Single Step (Test / Debug)":
            if step_action == "Check Task Status" and selected_task:
                result = run_check_task(selected_task, log_cb=live_cb)
                stage = {
                    "step": f"Check {selected_task}",
                    "task_key": selected_task,
                    "action": "check_task",
                    "executed_today": result.get("executed_today"),
                    "message": result.get("message"),
                    "last_execution_date": result.get("last_execution_date") or result.get("completed_time"),
                    "last_status": result.get("last_status") or result.get("state"),
                    "status": "PASS" if result.get("executed_today") else "WAITING",
                    "result": result,
                }
                st.session_state.stages = [stage]
                st.session_state.summary = {"overall_status": stage["status"], "steps": [stage]}
                rows, metrics = merge_steps_to_task_rows([selected_task], [stage])
                st.session_state.task_rows = rows
                st.session_state.tile_metrics = metrics
            elif selected_task:
                result = run_dq_task(selected_task, force_test=force_test, log_cb=live_cb)
                stage = {
                    "step": f"Run DQ {selected_task}",
                    "task_key": selected_task,
                    "action": "run_dq",
                    "status": result.get("status"),
                    "validation_passed": result.get("validation_passed"),
                    "message": result.get("message"),
                    "result": result,
                }
                for item in (result.get("check_result") or {}).get("results", []):
                    if item.get("type") == "dqm_procedure":
                        ev = item.get("dqm_evaluation") or {}
                        stage["dqm_executed"] = ev.get("executed")
                        stage["dqm_pass"] = ev.get("pass")
                        stage["dqm_fail"] = ev.get("fail")
                        stage["raw_message"] = ev.get("raw_message")
                st.session_state.stages = [stage]
                st.session_state.summary = {
                    "overall_status": "SUCCESS" if result.get("validation_passed") else "FAIL",
                    "steps": [stage],
                }
                rows, metrics = merge_steps_to_task_rows([selected_task], [stage])
                st.session_state.task_rows = rows
                st.session_state.tile_metrics = metrics
        else:
            outcomes = run_production_poll(selected_pipeline, log_cb=live_cb)
            st.session_state.stages = [
                {
                    "step": f"Monitor {o.get('pipeline')}",
                    "task_key": o.get("task_key", o.get("pipeline", "")),
                    "action": "production_poll",
                    "status": o.get("status"),
                    "message": o.get("reason") or o.get("message", ""),
                }
                for o in outcomes
            ]
            overall = "SUCCESS" if any(o.get("status") in {"COMPLETED", "STEP_PASSED"} for o in outcomes) else "INCOMPLETE"
            if any(o.get("status") == "FAIL" for o in outcomes):
                overall = "FAIL"
            st.session_state.summary = {"overall_status": overall, "steps": st.session_state.stages}

    except Exception as exc:
        append_log({"ts": "", "level": "ERROR", "message": str(exc)})
        st.session_state.summary = {"overall_status": "ERROR", "steps": st.session_state.stages, "error": str(exc)}
    finally:
        st.session_state.running = False
        st.session_state.current_task_key = None
        _sync_metrics()
        _refresh_ui(
            log_placeholder=log_placeholder,
            stage_placeholder=stage_placeholder,
            task_rows_placeholder=task_rows_placeholder,
            metrics_placeholder=metrics_placeholder,
        )
