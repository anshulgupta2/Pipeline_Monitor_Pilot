"""Fetch combined historical + scheduled Snowflake task history for Dashboard 1."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.config.policy_loader import load_task_policy
from src.integrations.snowflake_client import SnowflakeClient

TASK_DASHBOARD_SQL = """
WITH HISTORICAL_TASKS AS (
    SELECT
        NAME AS TASK_NAME,
        DATABASE_NAME,
        STATE,
        QUERY_ID,
        SCHEDULED_TIME,
        QUERY_START_TIME,
        COMPLETED_TIME,
        ERROR_CODE,
        ERROR_MESSAGE,
        'HISTORICAL' AS RECORD_TYPE
    FROM SNOWFLAKE.ACCOUNT_USAGE.TASK_HISTORY
    WHERE SCHEDULED_TIME >= DATEADD(MONTH, -2, CURRENT_TIMESTAMP())
      AND DATABASE_NAME = '{database}'
      AND NAME ILIKE 'TASK%'
),
FUTURE_TASKS AS (
    SELECT
        NAME AS TASK_NAME,
        DATABASE_NAME,
        STATE,
        QUERY_ID,
        SCHEDULED_TIME,
        QUERY_START_TIME,
        COMPLETED_TIME,
        ERROR_CODE,
        ERROR_MESSAGE,
        'SCHEDULED' AS RECORD_TYPE
    FROM TABLE(
        INFORMATION_SCHEMA.TASK_HISTORY(
            SCHEDULED_TIME_RANGE_START => CURRENT_TIMESTAMP(),
            SCHEDULED_TIME_RANGE_END   => DATEADD(DAY, 7, CURRENT_TIMESTAMP()),
            RESULT_LIMIT => 10000
        )
    )
    WHERE STATE = 'SCHEDULED'
      AND DATABASE_NAME = '{database}'
      AND NAME ILIKE 'TASK%'
)
SELECT *
FROM (
    SELECT * FROM HISTORICAL_TASKS
    UNION ALL
    SELECT * FROM FUTURE_TASKS
)
ORDER BY TASK_NAME, SCHEDULED_TIME DESC
"""


def fetch_task_dashboard_rows(*, database: str | None = None) -> pd.DataFrame:
    policy = load_task_policy()
    db = database or policy.get("database") or "CPH_DB_PROD"
    sql = TASK_DASHBOARD_SQL.format(database=db)

    client = SnowflakeClient(database=db, schema=policy.get("schema"))
    try:
        df = client.fetch_dataframe(sql)
        if df.empty:
            return df
        for col in ("SCHEDULED_TIME", "QUERY_START_TIME", "COMPLETED_TIME"):
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")
        return df
    finally:
        client.close()


def fetch_task_dashboard_records(*, database: str | None = None) -> list[dict[str, Any]]:
    df = fetch_task_dashboard_rows(database=database)
    if df.empty:
        return []
    return df.to_dict(orient="records")
