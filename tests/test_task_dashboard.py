"""Tests for Dashboard 1 filter and metric helpers."""

from datetime import date, datetime

import pandas as pd

from src.ui.task_dashboard import (
    apply_task_dashboard_filters,
    build_dashboard_metrics,
    filter_options,
)


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "TASK_NAME": "TASK_A",
                "STATE": "SUCCEEDED",
                "SCHEDULED_TIME": datetime(2026, 6, 2, 10, 0, 0),
                "RECORD_TYPE": "HISTORICAL",
            },
            {
                "TASK_NAME": "TASK_B",
                "STATE": "FAILED",
                "SCHEDULED_TIME": datetime(2026, 6, 2, 11, 0, 0),
                "RECORD_TYPE": "HISTORICAL",
            },
            {
                "TASK_NAME": "TASK_A",
                "STATE": "SCHEDULED",
                "SCHEDULED_TIME": datetime(2026, 6, 3, 9, 0, 0),
                "RECORD_TYPE": "SCHEDULED",
            },
        ]
    )


def test_filter_by_task_name():
    df = _sample_df()
    result = apply_task_dashboard_filters(df, task_names=["TASK_A"])
    assert len(result) == 2
    assert set(result["TASK_NAME"]) == {"TASK_A"}


def test_filter_by_status():
    df = _sample_df()
    result = apply_task_dashboard_filters(df, statuses=["FAILED"])
    assert len(result) == 1
    assert result.iloc[0]["STATE"] == "FAILED"


def test_filter_by_scheduled_date():
    df = _sample_df()
    result = apply_task_dashboard_filters(df, scheduled_date=date(2026, 6, 2))
    assert len(result) == 2


def test_build_dashboard_metrics():
    df = _sample_df()
    metrics = build_dashboard_metrics(df)
    assert metrics["successful"] == 1
    assert metrics["failed"] == 1
    assert metrics["running"] == 0


def test_filter_options():
    opts = filter_options(_sample_df())
    assert "TASK_A" in opts["task_names"]
    assert "FAILED" in opts["statuses"]
