"""Snowflake client and executor (adapted from Backend_AI_V1)."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd
import snowflake.connector

from src.config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("snowflake")

FORBIDDEN_DML = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "MERGE", "CREATE"]
DEFAULT_STATEMENT_TIMEOUT_SECONDS = 300


def validate_select_only(query: str) -> str:
    stripped = query.strip().rstrip(";")
    upper = stripped.upper()
    if not upper.startswith("SELECT"):
        raise ValueError("Only SELECT queries are allowed for DQ checks")
    for keyword in FORBIDDEN_DML:
        if re.search(rf"\b{keyword}\b", upper):
            raise ValueError(f"Forbidden SQL keyword in check query: {keyword}")
    return stripped


class SnowflakeClient:
    def __init__(
        self,
        database: str | None = None,
        schema: str | None = None,
        warehouse: str | None = None,
    ) -> None:
        sf = settings.snowflake
        self.database = database or sf.DATABASE
        self.schema = schema or sf.SCHEMA
        self.warehouse = warehouse or sf.WAREHOUSE
        self._conn = None

    def connect(self):
        sf = settings.snowflake
        if not sf.USER or not sf.PASSWORD:
            raise ValueError("SNOWFLAKE_USER and SNOWFLAKE_PASSWORD must be set in .env")
        self._conn = snowflake.connector.connect(
            user=sf.USER,
            password=sf.PASSWORD,
            account=sf.ACCOUNT,
            warehouse=self.warehouse,
            database=self.database,
            schema=self.schema,
        )
        logger.info("Connected to Snowflake account=%s db=%s", sf.ACCOUNT, self.database)
        return self._conn

    def close(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    @property
    def conn(self):
        if self._conn is None:
            self.connect()
        return self._conn

    def execute(self, sql: str, params: tuple | None = None) -> None:
        cursor = self.conn.cursor()
        try:
            cursor.execute(sql, params)
        finally:
            cursor.close()

    def fetch_dataframe(self, query: str) -> pd.DataFrame:
        cursor = self.conn.cursor()
        try:
            cursor.execute(query)
            if not cursor.description:
                return pd.DataFrame()
            columns = [col[0] for col in cursor.description]
            rows = cursor.fetchall()
            return pd.DataFrame(rows, columns=columns)
        finally:
            cursor.close()

    def fetch_task_history(
        self,
        *,
        database: str | None = None,
        schema: str | None = None,
        lookback_hours: int = 24,
    ) -> list[dict[str, Any]]:
        db = database or self.database
        sch = schema or self.schema
        sql = f"""
        SELECT
            NAME,
            DATABASE_NAME,
            SCHEMA_NAME,
            STATE,
            SCHEDULED_TIME,
            QUERY_START_TIME,
            COMPLETED_TIME,
            QUERY_ID,
            ERROR_CODE,
            ERROR_MESSAGE
        FROM TABLE(
            INFORMATION_SCHEMA.TASK_HISTORY(
                SCHEDULED_TIME_RANGE_START => DATEADD('hour', -{int(lookback_hours)}, CURRENT_TIMESTAMP())
            )
        )
        WHERE DATABASE_NAME = '{db}'
          AND SCHEMA_NAME = '{sch}'
        ORDER BY SCHEDULED_TIME DESC
        """
        df = self.fetch_dataframe(sql)
        return df.to_dict(orient="records")

    def get_latest_task_state(self, task_full_name: str) -> dict[str, Any] | None:
        parts = task_full_name.split(".")
        if len(parts) != 3:
            task_filter = f"NAME = '{task_full_name}'"
        else:
            task_filter = f"NAME = '{parts[2]}' AND DATABASE_NAME = '{parts[0]}' AND SCHEMA_NAME = '{parts[1]}'"

        sql = f"""
        SELECT NAME, DATABASE_NAME, SCHEMA_NAME, STATE, SCHEDULED_TIME,
               QUERY_START_TIME, COMPLETED_TIME, QUERY_ID, ERROR_CODE, ERROR_MESSAGE
        FROM TABLE(
            INFORMATION_SCHEMA.TASK_HISTORY(
                SCHEDULED_TIME_RANGE_START => DATEADD('hour', -24, CURRENT_TIMESTAMP())
            )
        )
        WHERE {task_filter}
        ORDER BY SCHEDULED_TIME DESC
        LIMIT 1
        """
        df = self.fetch_dataframe(sql)
        if df.empty:
            return None
        return df.iloc[0].to_dict()

    def suspend_task(self, task_full_name: str) -> None:
        self.execute(f"ALTER TASK {task_full_name} SUSPEND")
        logger.info("Suspended task %s", task_full_name)

    def resume_task(self, task_full_name: str) -> None:
        self.execute(f"ALTER TASK {task_full_name} RESUME")
        logger.info("Resumed task %s", task_full_name)

    def cancel_query(self, query_id: str) -> None:
        if query_id:
            self.execute(f"SELECT SYSTEM$CANCEL_QUERY('{query_id}')")
            logger.info("Cancelled query %s", query_id)

    def get_task_execution_status_today(self, task_name: str) -> dict[str, Any] | None:
        """Check if the latest task run succeeded today (ACCOUNT_USAGE.TASK_HISTORY)."""
        sql = f"""
        WITH LATEST_RUN AS (
            SELECT
                NAME,
                STATE,
                QUERY_ID,
                SCHEDULED_TIME,
                QUERY_START_TIME,
                COMPLETED_TIME,
                ROW_NUMBER() OVER (
                    ORDER BY COMPLETED_TIME DESC
                ) AS RN
            FROM SNOWFLAKE.ACCOUNT_USAGE.TASK_HISTORY
            WHERE NAME = '{task_name}'
              AND COMPLETED_TIME IS NOT NULL
        )
        SELECT
            NAME,
            STATE,
            QUERY_ID,
            COMPLETED_TIME,
            CASE
                WHEN CAST(COMPLETED_TIME AS DATE) = CURRENT_DATE()
                     AND STATE = 'SUCCEEDED'
                THEN 'Successful'
                ELSE 'Fail'
            END AS TASK_EXECUTION_STATUS_TODAY
        FROM LATEST_RUN
        WHERE RN = 1
        """
        df = self.fetch_dataframe(sql)
        if df.empty:
            return None
        return df.iloc[0].to_dict()

    def get_task_status_report(self, task_name: str) -> dict[str, Any]:
        """Return whether task ran today, or last execution date + status if not."""
        sql = f"""
        WITH LATEST_RUN AS (
            SELECT
                NAME,
                STATE,
                QUERY_ID,
                SCHEDULED_TIME,
                QUERY_START_TIME,
                COMPLETED_TIME,
                ERROR_CODE,
                ERROR_MESSAGE,
                ROW_NUMBER() OVER (ORDER BY COMPLETED_TIME DESC) AS RN
            FROM SNOWFLAKE.ACCOUNT_USAGE.TASK_HISTORY
            WHERE NAME = '{task_name}'
              AND COMPLETED_TIME IS NOT NULL
        )
        SELECT
            NAME,
            STATE,
            QUERY_ID,
            SCHEDULED_TIME,
            QUERY_START_TIME,
            COMPLETED_TIME,
            ERROR_CODE,
            ERROR_MESSAGE,
            CAST(COMPLETED_TIME AS DATE) = CURRENT_DATE() AS EXECUTED_TODAY,
            CASE
                WHEN CAST(COMPLETED_TIME AS DATE) = CURRENT_DATE()
                     AND STATE = 'SUCCEEDED'
                THEN 'Successful'
                WHEN CAST(COMPLETED_TIME AS DATE) = CURRENT_DATE()
                THEN STATE
                ELSE 'Not executed today'
            END AS TASK_EXECUTION_STATUS_TODAY
        FROM LATEST_RUN
        WHERE RN = 1
        """
        df = self.fetch_dataframe(sql)
        if df.empty:
            return {
                "task_name": task_name,
                "found": False,
                "executed_today": False,
                "message": "No completed run found in TASK_HISTORY for this task",
                "last_execution_date": None,
                "last_status": None,
            }

        row = df.iloc[0].to_dict()
        executed_today = bool(row.get("EXECUTED_TODAY") or row.get("executed_today"))
        completed = row.get("COMPLETED_TIME") or row.get("completed_time")
        state = str(row.get("STATE") or row.get("state") or "")

        if executed_today:
            return {
                "task_name": task_name,
                "found": True,
                "executed_today": True,
                "message": "Task executed today",
                "status_today": row.get("TASK_EXECUTION_STATUS_TODAY") or row.get("task_execution_status_today"),
                "state": state,
                "completed_time": str(completed),
                "scheduled_time": str(row.get("SCHEDULED_TIME") or row.get("scheduled_time") or ""),
                "query_start_time": str(row.get("QUERY_START_TIME") or row.get("query_start_time") or ""),
                "query_id": row.get("QUERY_ID") or row.get("query_id"),
                "error_code": row.get("ERROR_CODE") or row.get("error_code"),
                "error_message": row.get("ERROR_MESSAGE") or row.get("error_message"),
            }

        return {
            "task_name": task_name,
            "found": True,
            "executed_today": False,
            "message": "Task not executed today",
            "last_execution_date": str(completed),
            "last_status": state,
            "last_scheduled_time": str(row.get("SCHEDULED_TIME") or row.get("scheduled_time") or ""),
            "last_query_id": row.get("QUERY_ID") or row.get("query_id"),
            "error_code": row.get("ERROR_CODE") or row.get("error_code"),
            "error_message": row.get("ERROR_MESSAGE") or row.get("error_message"),
        }

    def call_procedure(self, call_sql: str) -> dict[str, Any]:
        """Execute a Snowflake CALL statement (e.g. run_dqm_validation)."""
        cursor = self.conn.cursor()
        try:
            cursor.execute(call_sql.strip().rstrip(";"))
            if cursor.description:
                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()
                return {"status": "SUCCESS", "columns": columns, "rows": rows}
            return {"status": "SUCCESS", "message": "Procedure executed"}
        except Exception as e:
            logger.exception("Procedure call failed")
            return {"status": "ERROR", "error_message": str(e)}
        finally:
            cursor.close()

    def fetch_dqm_failures(
        self,
        result_table: str,
        *,
        check_ids: str = "1,2",
    ) -> list[dict[str, Any]]:
        """Fetch failed DQM checks from the result table (best-effort)."""
        sql = f"SELECT * FROM {result_table} ORDER BY 1 DESC LIMIT 100"
        try:
            df = self.fetch_dataframe(sql)
            if df.empty:
                return []
            allowed = {c.strip() for c in check_ids.split(",")}
            failures: list[dict[str, Any]] = []
            for row in df.to_dict(orient="records"):
                check_id = str(row.get("CHECK_ID") or row.get("check_id") or "")
                if check_id and check_id not in allowed:
                    continue
                status = str(
                    row.get("STATUS") or row.get("RESULT") or row.get("PASS_FAIL") or row.get("status") or ""
                ).upper()
                if status and status not in {"PASS", "PASSED", "SUCCESS", "OK"}:
                    failures.append(row)
            return failures
        except Exception:
            logger.warning("Could not query DQM result table %s; skipping failure scan", result_table)
            return []


class SnowflakeExecutor:
    """Safe SELECT-only executor for DQ checks."""

    def __init__(self, connection, statement_timeout_seconds: int = DEFAULT_STATEMENT_TIMEOUT_SECONDS):
        self._conn = connection
        self._statement_timeout = statement_timeout_seconds
        cursor = self._conn.cursor()
        try:
            cursor.execute(
                f"ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = {int(self._statement_timeout)}"
            )
        finally:
            cursor.close()

    def _run_scalar(self, sql: str) -> int | None:
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql)
            row = cursor.fetchone()
            return int(row[0]) if row and row[0] is not None else None
        finally:
            cursor.close()

    def validate_compiles(self, query: str) -> None:
        sql = validate_select_only(query)
        cursor = self._conn.cursor()
        try:
            cursor.execute(f"SELECT * FROM ({sql}) dq_compile LIMIT 0")
        finally:
            cursor.close()

    def execute_count(self, query: str, max_count: int = 100_000) -> int:
        sql = validate_select_only(query)
        count_sql = f"""
            SELECT COUNT(*) AS cnt FROM (
                SELECT 1 FROM ({sql}) dq_sub LIMIT {int(max_count) + 1}
            ) capped
        """
        count = self._run_scalar(count_sql)
        return min(count or 0, max_count)

    def execute_check(self, query: str) -> dict[str, Any]:
        self.validate_compiles(query)
        failed_count = self.execute_count(query)
        if failed_count == 0:
            return {"failed_record_count": 0, "status": "PASS", "failed_row_count": 0}
        return {
            "failed_record_count": failed_count,
            "failed_row_count": failed_count,
            "status": "FAIL",
        }

    def time_travel_restore_table(
        self,
        table_fqn: str,
        restore_timestamp: str,
        *,
        method: str = "CLONE_REPLACE",
    ) -> str:
        """Execute Time Travel based rollback (requires appropriate privileges)."""
        parts = table_fqn.split(".")
        if len(parts) != 3:
            raise ValueError(f"Table FQN must be db.schema.table, got: {table_fqn}")
        db, schema, table = parts
        staging = f"{db}.{schema}.{table}_ROLLBACK_STG_{restore_timestamp.replace(':', '').replace('-', '').replace(' ', '_')[:20]}"

        if method == "CLONE_REPLACE":
            sql_steps = [
                f"CREATE OR REPLACE TRANSIENT TABLE {staging} CLONE {table_fqn} AT(TIMESTAMP => '{restore_timestamp}'::TIMESTAMP_LTZ)",
                f"TRUNCATE TABLE {table_fqn}",
                f"INSERT INTO {table_fqn} SELECT * FROM {staging}",
                f"DROP TABLE IF EXISTS {staging}",
            ]
        else:
            raise ValueError(f"Unsupported restore method: {method}")

        for sql in sql_steps:
            cursor = self._conn.cursor()
            try:
                cursor.execute(sql)
            finally:
                cursor.close()
        return f"Restored {table_fqn} to timestamp {restore_timestamp}"

    def verify_time_travel_available(self, table_fqn: str, restore_timestamp: str) -> bool:
        sql = f"SELECT COUNT(*) FROM {table_fqn} AT(TIMESTAMP => '{restore_timestamp}'::TIMESTAMP_LTZ) LIMIT 1"
        try:
            self._run_scalar(sql)
            return True
        except Exception:
            return False
