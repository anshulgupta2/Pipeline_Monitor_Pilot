"""DQ checks execution agent."""

from __future__ import annotations

from typing import Any

from src.integrations.snowflake_client import SnowflakeExecutor
from src.utils.enrichment import enrich_check_result
from src.utils.logger import get_logger
from src.utils.retry import retry_with_backoff

logger = get_logger("dq_agent")


class DQAgent:
    def __init__(self, executor: SnowflakeExecutor) -> None:
        self.executor = executor

    def run_checks(self, checks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for check in checks:
            result = self._run_single(check)
            results.append(result)
        return results

    def _run_single(self, check: dict[str, Any]) -> dict[str, Any]:
        check_id = check.get("id", "")
        sql = check.get("sql", "")
        if not sql:
            return enrich_check_result(
                {
                    "status": "ERROR",
                    "error_message": f"Missing SQL for check {check_id}",
                    "check_id": check_id,
                },
                check,
            )
        try:
            raw = retry_with_backoff(
                lambda: self.executor.execute_check(sql),
                max_attempts=3,
                label=f"dq_check:{check_id}",
            )
            raw["check_id"] = check_id
            return enrich_check_result(raw, check)
        except Exception as e:
            logger.exception("DQ check failed with execution error: %s", check_id)
            return enrich_check_result(
                {
                    "status": "ERROR",
                    "error_message": str(e),
                    "check_id": check_id,
                },
                check,
            )
