"""V2 Monitor screen."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from app.ui_components import render_metric_tiles
from app.v2.components.task_list import render_task_list
from src.integrations.task_dashboard_query import fetch_task_dashboard_rows
from src.ui.task_dashboard import (
    apply_task_dashboard_filters,
    build_dashboard_metrics,
    default_date_range,
    filter_options,
)


def _load_task_data() -> pd.DataFrame:
    try:
        return fetch_task_dashboard_rows()
    except Exception as exc:
        st.error(f"Failed to load task history: {exc}")
        return pd.DataFrame()


def render_monitor() -> None:
    st.markdown(
        '<div class="v2-hero-wrap">'
        '<div class="v2-hero-title">Monitor</div>'
        '<div class="v2-hero-sub">Task history · Filters · Summary metrics · Grouped results</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    if "v2_raw_df" not in st.session_state:
        st.session_state.v2_raw_df = pd.DataFrame()

    default_start, default_end = default_date_range()

    with st.container(border=True):
        st.markdown('<p class="panel-title filter-section-title">Filters</p>', unsafe_allow_html=True)
        if st.button("Load / Refresh", type="primary", key="v2_refresh"):
            with st.spinner("Querying Snowflake..."):
                st.session_state.v2_raw_df = _load_task_data()
            st.rerun()

        raw_df = st.session_state.v2_raw_df
        options = filter_options(raw_df)

        f1, f2, f3, f4 = st.columns([2.2, 2.2, 1.3, 1.3])
        with f1:
            task_filter = st.multiselect("Task Name", options["task_names"], placeholder="All tasks", key="v2_task_filter")
        with f2:
            status_filter = st.multiselect("Status", options["statuses"], placeholder="All statuses", key="v2_status_filter")
        with f3:
            date_start = st.date_input("Start Date", value=default_start, key="v2_date_start")
        with f4:
            date_end = st.date_input("End Date", value=default_end, key="v2_date_end")

        if raw_df.empty:
            st.info("Click **Load / Refresh** to fetch task history from Snowflake.")
            return

    filtered_df = apply_task_dashboard_filters(
        raw_df,
        task_names=task_filter or None,
        statuses=status_filter or None,
        date_start=date_start,
        date_end=date_end,
    )

    with st.container(border=True):
        st.markdown('<p class="panel-title">Summary Metrics</p>', unsafe_allow_html=True)
        render_metric_tiles(build_dashboard_metrics(filtered_df))

    task_count = filtered_df["TASK_NAME"].nunique() if not filtered_df.empty else 0
    with st.container(border=True):
        st.markdown(f'<p class="panel-title">Task Results ({task_count} tasks · {len(filtered_df)} records)</p>', unsafe_allow_html=True)
        render_task_list(filtered_df)
