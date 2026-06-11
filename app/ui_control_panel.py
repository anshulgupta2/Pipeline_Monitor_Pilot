"""Shared sidebar control panel."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.config.policy_loader import get_pipeline, load_task_policy
from src.ui.runner import get_pipeline_keys, get_task_keys


def render_control_panel() -> dict[str, Any]:
    policy = load_task_policy()
    task_keys = get_task_keys()
    pipeline_keys = get_pipeline_keys()

    st.markdown("### ⚙ Control Panel")

    mode = st.radio(
        "Execution Mode",
        ["End-to-End Pipeline", "Single Step (Test / Debug)", "Production Monitor"],
        label_visibility="collapsed",
    )
    st.divider()

    cfg: dict[str, Any] = {"mode": mode}

    if mode == "End-to-End Pipeline":
        cfg["selected_pipeline"] = st.selectbox("Pipeline", pipeline_keys or ["LYNKUET_LAAD_PREPROD_PIPELINE"])
        pipeline_cfg = get_pipeline(policy, cfg["selected_pipeline"]) or {}
        cfg["e2e_tasks"] = pipeline_cfg.get("execution_order") or task_keys
        cfg["force_test"] = st.checkbox("Force test mode (bypass gates)", value=False)
        st.caption(f"Tasks: {' → '.join(cfg['e2e_tasks'])}")

    elif mode == "Single Step (Test / Debug)":
        cfg["step_action"] = st.selectbox("Step", ["Check Task Status", "Run DQ / DQM"])
        cfg["selected_task"] = st.selectbox("Task", task_keys)
        cfg["force_test"] = st.checkbox("Force test (skip executed-today check)", value=False)

    else:
        cfg["selected_pipeline"] = st.selectbox("Pipeline", pipeline_keys or ["LYNKUET_LAAD_PREPROD_PIPELINE"])
        st.caption("Runs one production poll cycle.")

    st.divider()

    is_running = st.session_state.get("running", False)
    can_execute = not is_running

    if can_execute:
        st.markdown('<p class="run-ready-hint">Ready to execute</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p class="run-busy-hint">Pipeline running…</p>', unsafe_allow_html=True)

    cfg["run_btn"] = st.button(
        "▶  RUN",
        use_container_width=True,
        type="primary" if can_execute else "secondary",
        disabled=not can_execute,
        key="run_pipeline_btn",
    )
    cfg["clear_btn"] = st.button("Clear logs", use_container_width=True, disabled=is_running)

    if cfg["clear_btn"]:
        st.session_state.logs = []
        st.session_state.stages = []
        st.session_state.summary = None
        st.session_state.task_rows = []
        st.session_state.tile_metrics = {"running": 0, "successful": 0, "failed": 0, "dq_pass": 0, "dq_fail": 0}
        st.session_state.current_task_key = None
        st.rerun()

    return cfg
