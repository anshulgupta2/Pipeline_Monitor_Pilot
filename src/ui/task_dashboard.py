"""Filter and metric helpers for V2 Monitor task history view."""

from __future__ import annotations

from datetime import date, datetime, timedelta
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


def default_date_range() -> tuple[date, date]:
    today = date.today()
    return today, today + timedelta(days=7)


def apply_task_dashboard_filters(
    df: pd.DataFrame,
    *,
    task_names: list[str] | None = None,
    statuses: list[str] | None = None,
    scheduled_date: date | None = None,
    date_start: date | None = None,
    date_end: date | None = None,
) -> pd.DataFrame:
    if df.empty:
        return df

    filtered = df.copy()

    if task_names:
        filtered = filtered[filtered["TASK_NAME"].isin(task_names)]

    if statuses:
        filtered = filtered[filtered["STATE"].isin(statuses)]

    if date_start is not None and date_end is not None:
        filtered = filtered[
            filtered["SCHEDULED_TIME"].apply(
                lambda v: _as_date(v) is not None and date_start <= _as_date(v) <= date_end
            )
        ]
    elif scheduled_date is not None:
        filtered = filtered[filtered["SCHEDULED_TIME"].apply(lambda v: _as_date(v) == scheduled_date)]

    return filtered.reset_index(drop=True)


def filter_options(df: pd.DataFrame) -> dict[str, list[str]]:
    if df.empty:
        return {"task_names": [], "statuses": []}
    return {
        "task_names": sorted(df["TASK_NAME"].dropna().unique().tolist()),
        "statuses": sorted(df["STATE"].dropna().unique().tolist()),
    }


def build_dashboard_metrics(df: pd.DataFrame) -> dict[str, int]:
    if df.empty:
        return {"running": 0, "successful": 0, "failed": 0, "dq_pass": 0, "dq_fail": 0}

    states = df["STATE"].astype(str).str.upper()
    running = int(states.isin({"RUNNING", "EXECUTING"}).sum())
    successful = int(states.eq("SUCCEEDED").sum())
    failed = int(states.str.contains("FAIL", na=False).sum())
    skipped = int(states.isin({"SKIPPED", "CANCELLED"}).sum())

    return {
        "running": running,
        "successful": successful,
        "failed": failed,
        "dq_pass": successful,
        "dq_fail": failed if failed else skipped,
    }


def latest_failed_indices(df: pd.DataFrame) -> set[Any]:
    if df.empty:
        return set()

    indices: set[Any] = set()
    for _, group in df.groupby("TASK_NAME"):
        hist = group[group["STATE"].astype(str).str.upper() != "SCHEDULED"]
        if hist.empty:
            continue
        latest = hist.sort_values("SCHEDULED_TIME", ascending=False).iloc[0]
        if "FAIL" in str(latest["STATE"]).upper():
            indices.add(latest.name)
    return indices


def group_tasks_for_display(
    df: pd.DataFrame,
    *,
    max_upcoming: int = 4,
    max_history: int = 5,
) -> list[dict[str, Any]]:
    if df.empty:
        return []

    groups: list[dict[str, Any]] = []
    for task_name in sorted(df["TASK_NAME"].dropna().unique()):
        task_df = df[df["TASK_NAME"] == task_name]
        is_scheduled = task_df["STATE"].astype(str).str.upper() == "SCHEDULED"
        scheduled_df = (
            task_df[is_scheduled]
            .sort_values("SCHEDULED_TIME", ascending=True, na_position="last")
            .head(max_upcoming)
        )
        history_df = (
            task_df[~is_scheduled]
            .sort_values("SCHEDULED_TIME", ascending=False, na_position="last")
            .head(max_history)
        )
        groups.append(
            {
                "task_name": str(task_name),
                "scheduled_rows": list(scheduled_df.iterrows()),
                "history_rows": list(history_df.iterrows()),
            }
        )
    return groups


def _safe_str(value: Any, default: str = "—") -> str:
    if value is None:
        return default
    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    return default if text in ("nan", "None", "NaT", "") else text


def _fmt_ts(value: Any) -> str:
    if value is None:
        return "—"
    try:
        if pd.isna(value):
            return "—"
    except (TypeError, ValueError):
        pass
    if hasattr(value, "strftime"):
        try:
            return value.strftime("%Y-%m-%d %H:%M:%S")
        except (ValueError, OSError, AttributeError):
            return "—"
    text = str(value)
    return "—" if text in ("NaT", "nan", "None", "") else text


def row_to_dict(row: pd.Series) -> dict[str, Any]:
    return {
        "task_name": _safe_str(row.get("TASK_NAME")),
        "database": _safe_str(row.get("DATABASE_NAME")),
        "status": _safe_str(row.get("STATE")),
        "query_id": _safe_str(row.get("QUERY_ID")),
        "scheduled_time": _fmt_ts(row.get("SCHEDULED_TIME")),
        "start_time": _fmt_ts(row.get("QUERY_START_TIME")),
        "completed_time": _fmt_ts(row.get("COMPLETED_TIME")),
        "error_code": _safe_str(row.get("ERROR_CODE")),
        "error_message": _safe_str(row.get("ERROR_MESSAGE"), default=""),
        "record_type": _safe_str(row.get("RECORD_TYPE")),
    }
