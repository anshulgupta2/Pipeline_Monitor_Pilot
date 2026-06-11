"""Filter and metric helpers for Dashboard 1 task history view."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pandas as pd


def _as_date(value: Any) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    try:
        return pd.to_datetime(value).date()
    except (ValueError, TypeError):
        return None


def apply_task_dashboard_filters(
    df: pd.DataFrame,
    *,
    task_names: list[str] | None = None,
    statuses: list[str] | None = None,
    scheduled_date: date | None = None,
) -> pd.DataFrame:
    if df.empty:
        return df

    filtered = df.copy()

    if task_names:
        filtered = filtered[filtered["TASK_NAME"].isin(task_names)]

    if statuses:
        filtered = filtered[filtered["STATE"].isin(statuses)]

    if scheduled_date is not None:
        filtered = filtered[filtered["SCHEDULED_TIME"].apply(lambda v: _as_date(v) == scheduled_date)]

    return filtered.reset_index(drop=True)


def filter_options(df: pd.DataFrame) -> dict[str, list[str]]:
    if df.empty:
        return {"task_names": [], "statuses": []}
    task_names = sorted(df["TASK_NAME"].dropna().unique().tolist())
    statuses = sorted(df["STATE"].dropna().unique().tolist())
    return {"task_names": task_names, "statuses": statuses}


def build_dashboard_metrics(df: pd.DataFrame) -> dict[str, int]:
    if df.empty:
        return {"running": 0, "successful": 0, "failed": 0, "dq_pass": 0, "dq_fail": 0}

    states = df["STATE"].astype(str).str.upper()
    running = int(states.isin({"RUNNING", "EXECUTING"}).sum())
    successful = int(states.eq("SUCCEEDED").sum())
    failed = int(states.str.contains("FAIL", na=False).sum())
    scheduled = int(states.eq("SCHEDULED").sum())
    skipped = int(states.isin({"SKIPPED", "CANCELLED"}).sum())

    return {
        "running": running,
        "successful": successful,
        "failed": failed,
        "dq_pass": successful,
        "dq_fail": failed if failed else skipped,
    }


def format_dashboard_table(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    display = df.copy()
    for col in ("SCHEDULED_TIME", "QUERY_START_TIME", "COMPLETED_TIME"):
        if col in display.columns:
            display[col] = display[col].apply(
                lambda v: v.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(v) and hasattr(v, "strftime") else "—"
            )
    rename = {
        "TASK_NAME": "Task Name",
        "DATABASE_NAME": "Database",
        "STATE": "Status",
        "QUERY_ID": "Query ID",
        "SCHEDULED_TIME": "Scheduled Time",
        "QUERY_START_TIME": "Start Time",
        "COMPLETED_TIME": "Completed Time",
        "ERROR_CODE": "Error Code",
        "ERROR_MESSAGE": "Error Message",
        "RECORD_TYPE": "Record Type",
    }
    return display.rename(columns=rename)
