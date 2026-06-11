"""Rerun skill for failed checks with bounded retries."""

from __future__ import annotations

from typing import Any

from src.utils.logger import get_logger

logger = get_logger("rerun_agent")


class RerunAgent:
    def rerun_failed_checks(
        self,
        run_fn,
        checks: list[dict[str, Any]],
        *,
        max_attempts: int = 2,
    ) -> list[dict[str, Any]]:
        attempt = 0
        latest_results: list[dict[str, Any]] = []
        failed_checks = checks
        while attempt < max_attempts and failed_checks:
            attempt += 1
            logger.info("Rerun attempt %s for %s checks", attempt, len(failed_checks))
            latest_results = run_fn(failed_checks)
            failed_checks = [
                chk
                for chk, result in zip(failed_checks, latest_results, strict=False)
                if result.get("status") in {"FAIL", "ERROR"}
            ]
        return latest_results
