"""Test case execution agent (same engine as DQ, different bundle semantics)."""

from __future__ import annotations

from typing import Any

from src.agents.dq_agent import DQAgent
from src.integrations.snowflake_client import SnowflakeExecutor


class TestAgent:
    __test__ = False

    def __init__(self, executor: SnowflakeExecutor) -> None:
        self._dq_agent = DQAgent(executor)

    def run_tests(self, test_cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return self._dq_agent.run_checks(test_cases)
