"""Execute on_success checks: DQM procedure, DQ bundles, or test bundles."""

from __future__ import annotations

from typing import Any

from src.agents.dq_agent import DQAgent
from src.agents.test_agent import TestAgent
from src.config.policy_loader import get_check_bundle
from src.integrations.snowflake_client import SnowflakeClient, SnowflakeExecutor
from src.orchestrator.decision_engine import DecisionEngine
from src.utils.dqm_result_parser import evaluate_dqm_result
from src.utils.logger import get_logger

logger = get_logger("check_executor")


class CheckExecutor:
    def __init__(
        self,
        sf_client: SnowflakeClient,
        task_policy: dict[str, Any],
    ) -> None:
        self.sf_client = sf_client
        self.task_policy = task_policy
        self.executor = SnowflakeExecutor(sf_client.conn)
        self.dq_agent = DQAgent(self.executor)
        self.test_agent = TestAgent(self.executor)

    def run_on_success(self, on_success: dict[str, Any] | list[dict[str, Any]] | None) -> dict[str, Any]:
        if not on_success:
            return {"validation_passed": True, "results": [], "reason": "no_checks_configured"}

        rules = on_success if isinstance(on_success, list) else [on_success]
        results: list[dict[str, Any]] = []
        for rule in rules:
            results.append(self._run_rule(rule))

        validation_passed = all(r.get("validation_passed") for r in results)
        return {
            "validation_passed": validation_passed,
            "results": results,
            "reason": "all_checks_passed" if validation_passed else "one_or_more_checks_failed",
        }

    def _run_rule(self, rule: dict[str, Any]) -> dict[str, Any]:
        rule_type = rule.get("type", "dqm_procedure")

        if rule_type == "dqm_procedure":
            call_sql = rule.get("call_sql", "")
            if not call_sql:
                return {
                    "type": rule_type,
                    "validation_passed": False,
                    "reason": "missing_call_sql",
                }
            dqm_result = self.sf_client.call_procedure(call_sql)
            dqm_eval = evaluate_dqm_result(dqm_result)
            passed = bool(dqm_eval.get("validation_passed"))
            logger.info(
                "DQM procedure: executed=%s pass=%s fail=%s passed=%s",
                dqm_eval.get("executed"),
                dqm_eval.get("pass"),
                dqm_eval.get("fail"),
                passed,
            )
            return {
                "type": rule_type,
                "validation_passed": passed,
                "dqm_evaluation": dqm_eval,
                "dqm_result": dqm_result,
            }

        bundle_name = rule.get("check_bundle", "")
        checks = get_check_bundle(self.task_policy, bundle_name)
        if rule_type == "test":
            check_results = self.test_agent.run_tests(checks)
        else:
            check_results = self.dq_agent.run_checks(checks)

        decision = DecisionEngine.summarize(check_results)
        passed = decision["status"] == "PASS"
        return {
            "type": rule_type,
            "validation_passed": passed,
            "check_bundle": bundle_name,
            "decision": decision,
            "check_results": check_results,
        }
