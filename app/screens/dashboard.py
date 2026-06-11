"""Screen 1 — Dashboard (original layout)."""

from __future__ import annotations

import streamlit as st

from app.ui_components import render_logs, render_raw_json, render_stages, render_summary
from app.ui_executor import execute_run


def render_dashboard(cfg: dict) -> None:
    st.markdown('<div class="hero-title">⬡ Snowflake Task Monitor</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-sub">Live terminal · Stage results · Pipeline control</div>',
        unsafe_allow_html=True,
    )

    col_log, col_stages = st.columns([1.1, 1], gap="small")

    with col_log:
        with st.container(border=True):
            st.markdown('<p class="panel-title">⌘ Live Terminal</p>', unsafe_allow_html=True)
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
        with st.spinner("Executing..."):
            execute_run(
                cfg["mode"],
                e2e_tasks=cfg.get("e2e_tasks"),
                force_test=cfg.get("force_test", False),
                selected_task=cfg.get("selected_task"),
                step_action=cfg.get("step_action"),
                selected_pipeline=cfg.get("selected_pipeline"),
                log_placeholder=log_placeholder,
                stage_placeholder=stage_placeholder,
                update_metrics=True,
            )
        with stage_placeholder.container():
            render_stages(st.session_state.stages)
        with log_placeholder.container():
            render_logs()

    render_summary(st.session_state.summary)
    render_raw_json(st.session_state.summary)
