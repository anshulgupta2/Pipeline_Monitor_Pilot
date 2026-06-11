"""Screen 2 — Execution Monitor with tiles, task rows, logs & stages."""

from __future__ import annotations

import streamlit as st

from app.ui_components import (
    render_logs,
    render_metric_tiles,
    render_raw_json,
    render_stages,
    render_summary,
    render_task_rows,
)
from app.ui_executor import execute_run
from src.config.policy_loader import get_pipeline, load_task_policy
from src.ui.metrics import build_task_rows, build_tile_metrics


def _ensure_task_rows(cfg: dict) -> None:
    if st.session_state.task_rows:
        return
    tasks = cfg.get("e2e_tasks") or []
    if not tasks and cfg.get("mode") == "End-to-End Pipeline":
        policy = load_task_policy()
        pcfg = get_pipeline(policy, cfg.get("selected_pipeline", "")) or {}
        tasks = pcfg.get("execution_order") or []
    elif not tasks and cfg.get("selected_task"):
        tasks = [cfg["selected_task"]]
    if tasks:
        st.session_state.task_rows = build_task_rows(tasks)
        st.session_state.tile_metrics = build_tile_metrics(st.session_state.task_rows)


def render_execution_monitor(cfg: dict) -> None:
    st.markdown('<div class="hero-title">⬡ Execution Monitor</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-sub">Task metrics · Execution & DQ status · Live activity</div>',
        unsafe_allow_html=True,
    )

    _ensure_task_rows(cfg)

    # ── TOP: metric tiles ───────────────────────────────────────────────────
    with st.container(border=True):
        st.markdown('<p class="panel-title">◆ Overview Metrics</p>', unsafe_allow_html=True)
        metrics_placeholder = st.empty()
        with metrics_placeholder.container():
            render_metric_tiles(st.session_state.tile_metrics)

    # ── MID: per-task rows ──────────────────────────────────────────────────
    with st.container(border=True):
        st.markdown('<p class="panel-title">◇ Task Execution Rows</p>', unsafe_allow_html=True)
        task_rows_placeholder = st.empty()
        with task_rows_placeholder.container():
            render_task_rows(st.session_state.task_rows)

    # ── BOTTOM: live feed + stage results ───────────────────────────────────
    col_log, col_stages = st.columns([1.1, 1], gap="small")

    with col_log:
        with st.container(border=True):
            st.markdown('<p class="panel-title">⌘ Live Activity Feed</p>', unsafe_allow_html=True)
            log_placeholder = st.empty()
            with log_placeholder.container():
                render_logs()

    with col_stages:
        with st.container(border=True):
            st.markdown('<p class="panel-title">◈ Stage Results</p>', unsafe_allow_html=True)
            stage_placeholder = st.empty()
            with stage_placeholder.container():
                render_stages(st.session_state.stages)

    if cfg.get("run_btn"):
        with st.spinner("Executing pipeline..."):
            execute_run(
                cfg["mode"],
                e2e_tasks=cfg.get("e2e_tasks"),
                force_test=cfg.get("force_test", False),
                selected_task=cfg.get("selected_task"),
                step_action=cfg.get("step_action"),
                selected_pipeline=cfg.get("selected_pipeline"),
                log_placeholder=log_placeholder,
                stage_placeholder=stage_placeholder,
                task_rows_placeholder=task_rows_placeholder,
                metrics_placeholder=metrics_placeholder,
                update_metrics=True,
            )

    render_summary(st.session_state.summary)
    render_raw_json(st.session_state.summary)
