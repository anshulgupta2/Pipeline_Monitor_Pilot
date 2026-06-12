"""Grouped task list with scrollable results window."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import streamlit as st

from src.agents.rca_agent import RCAAgent
from src.ui.task_dashboard import group_tasks_for_display, latest_failed_indices, row_to_dict

SCROLL_HEIGHT = 520


def _status_emoji(status: str) -> str:
    s = str(status).upper()
    if "FAIL" in s:
        return "[FAIL]"
    if s in {"SUCCEEDED", "SUCCESSFUL"}:
        return "[OK]"
    if s == "SCHEDULED":
        return "[SCHED]"
    if s in {"RUNNING", "EXECUTING"}:
        return "[RUN]"
    return "[--]"


def _run_rca(row: pd.Series) -> dict[str, str]:
    data = row_to_dict(row)
    return RCAAgent(use_llm=True).analyze(
        data["task_name"],
        [{
            "check_id": "TASK_EXECUTION",
            "failure_type": data["status"],
            "error_message": data["error_message"] or str(data["error_code"]),
            "root_cause": data["error_message"],
        }],
    )


def _render_run_row(idx: Any, row: pd.Series, *, show_rca: bool, compact: bool = False) -> None:
    data = row_to_dict(row)
    with st.container(border=True):
        top_l, top_m, top_r = st.columns([5, 2, 1])
        with top_l:
            label = "Upcoming" if str(data["status"]).upper() == "SCHEDULED" else "Run"
            st.markdown(f"**{_status_emoji(data['status'])} {label}** · `{data['status']}`")
        with top_m:
            st.caption("Scheduled")
            st.write(data["scheduled_time"])
        with top_r:
            if show_rca and st.button("RCA", key=f"v2_rca_{idx}", use_container_width=True):
                with st.spinner("Analyzing..."):
                    st.session_state.v2_rca_result = {"task": data["task_name"], "result": _run_rca(row)}
                st.rerun()
        if not compact:
            c1, c2, c3 = st.columns(3)
            c1.caption("Start"); c1.write(data["start_time"])
            c2.caption("Completed"); c2.write(data["completed_time"])
            c3.caption("Type"); c3.write(data["record_type"])
        err = str(data.get("error_message") or "").strip()
        if err and err not in ("—", "nan", "None"):
            st.error(err[:500])


def render_task_list(df: pd.DataFrame) -> None:
    if df.empty:
        st.warning("No records match the selected filters.")
        return

    failed_latest = latest_failed_indices(df)
    groups = group_tasks_for_display(df)

    with st.container(height=SCROLL_HEIGHT, border=False):
        for group in groups:
            st.markdown(
                f'<div class="task-group-header">{html.escape(group["task_name"])}</div>',
                unsafe_allow_html=True,
            )
            if group["scheduled_rows"]:
                st.markdown('<p class="task-group-sub">Upcoming scheduled</p>', unsafe_allow_html=True)
                for idx, row in group["scheduled_rows"]:
                    _render_run_row(idx, row, show_rca=False, compact=True)
            if group["history_rows"]:
                st.markdown('<p class="task-group-sub">Recent runs</p>', unsafe_allow_html=True)
                for idx, row in group["history_rows"]:
                    _render_run_row(idx, row, show_rca=idx in failed_latest, compact=False)
            if not group["scheduled_rows"] and not group["history_rows"]:
                st.caption("No runs in selected date range.")
            st.divider()

    rca = st.session_state.get("v2_rca_result")
    if rca:
        with st.container(border=True):
            st.markdown(f"#### RCA — {rca.get('task')}")
            st.write(rca.get("result", {}).get("rca_summary", ""))
            st.write(rca.get("result", {}).get("fix_recommendation", ""))
            if st.button("Dismiss RCA", key="v2_rca_dismiss"):
                st.session_state.v2_rca_result = None
                st.rerun()
