"""V2 Dashboard 1 — task history filters, summary tiles, and results table."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from app.ui_components import render_metric_tiles
from src.integrations.task_dashboard_query import fetch_task_dashboard_rows
from src.ui.task_dashboard import (
    apply_task_dashboard_filters,
    build_dashboard_metrics,
    filter_options,
    format_dashboard_table,
)


def _load_task_data() -> pd.DataFrame:
    try:
        return fetch_task_dashboard_rows()
    except Exception as exc:
        st.error(f"Failed to load task history from Snowflake: {exc}")
        return pd.DataFrame()


def render_dashboard1() -> None:
    st.markdown('<div class="hero-title">⬡ Dashboard 1</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-sub">Task history · Filters · Summary metrics · Results table</div>',
        unsafe_allow_html=True,
    )

    if "d1_raw_df" not in st.session_state:
        st.session_state.d1_raw_df = pd.DataFrame()

    # ── Filters ─────────────────────────────────────────────────────────────
    with st.container(border=True):
        st.markdown('<p class="panel-title">▾ Filters</p>', unsafe_allow_html=True)

        refresh_col, _ = st.columns([1, 3])
        with refresh_col:
            if st.button("↻ Load / Refresh Data", use_container_width=True, type="primary", key="d1_refresh"):
                with st.spinner("Querying Snowflake TASK_HISTORY..."):
                    st.session_state.d1_raw_df = _load_task_data()
                st.rerun()

        raw_df = st.session_state.d1_raw_df
        options = filter_options(raw_df)

        f1, f2, f3 = st.columns([2, 2, 1.2])
        with f1:
            task_filter = st.multiselect(
                "Task Name",
                options=options["task_names"],
                default=[],
                placeholder="All tasks",
                key="d1_task_filter",
            )
        with f2:
            status_filter = st.multiselect(
                "Status",
                options=options["statuses"],
                default=[],
                placeholder="All statuses",
                key="d1_status_filter",
            )
        with f3:
            scheduled_date = st.date_input(
                "Scheduled Date",
                value=date.today(),
                key="d1_scheduled_date",
            )

        if raw_df.empty:
            st.info("Click **Load / Refresh Data** to fetch task history from Snowflake.")
            return

    filtered_df = apply_task_dashboard_filters(
        raw_df,
        task_names=task_filter or None,
        statuses=status_filter or None,
        scheduled_date=scheduled_date,
    )

    # ── Summary tiles ───────────────────────────────────────────────────────
    with st.container(border=True):
        st.markdown('<p class="panel-title">◆ Summary Metrics</p>', unsafe_allow_html=True)
        render_metric_tiles(build_dashboard_metrics(filtered_df))

    # ── Results table ───────────────────────────────────────────────────────
    with st.container(border=True):
        st.markdown(
            f'<p class="panel-title">◈ Task Results ({len(filtered_df)} records)</p>',
            unsafe_allow_html=True,
        )

        if filtered_df.empty:
            st.warning("No records match the selected filters.")
            return

        display_df = format_dashboard_table(filtered_df)
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            height=min(520, 42 + len(display_df) * 36),
        )

        with st.expander("View filter summary"):
            st.write(
                {
                    "task_names": task_filter or "All",
                    "statuses": status_filter or "All",
                    "scheduled_date": str(scheduled_date),
                    "total_records": len(filtered_df),
                }
            )
