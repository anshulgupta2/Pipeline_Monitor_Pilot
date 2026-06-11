"""Main event loop orchestrating task completion -> checks -> incident workflow."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any

from src.agents.dq_agent import DQAgent
from src.agents.notification_agent import NotificationAgent
from src.agents.rca_agent import RCAAgent
from src.agents.rerun_agent import RerunAgent
from src.agents.rollback_agent import RollbackAgent
from src.agents.terminate_agent import TerminateAgent
from src.agents.test_agent import TestAgent
from src.config.policy_loader import get_check_bundle, load_rollback_policy, load_task_policy
from src.config.settings import settings
from src.integrations.approval_gateway import ApprovalGateway
from src.integrations.snowflake_client import SnowflakeClient, SnowflakeExecutor
from src.models.incident import Incident, IncidentStatus
from src.models.task_event import TaskEvent
from src.orchestrator.decision_engine import DecisionEngine
from src.orchestrator.task_history_poller import TaskHistoryPoller
from src.state.incident_store import IncidentStore
from src.state.task_cursor_store import TaskCursorStore
from src.utils.logger import get_logger

logger = get_logger("event_loop")


class MonitoringEventLoop:
    def __init__(self) -> None:
        self.task_policy = load_task_policy()
        self.rollback_policy = load_rollback_policy()
        self.sf_client = SnowflakeClient(
            database=self.task_policy.get("database") or settings.snowflake.DATABASE,
            schema=self.task_policy.get("schema") or settings.snowflake.SCHEMA,
        )
        self.executor = SnowflakeExecutor(self.sf_client.conn)
        self.cursor_store = TaskCursorStore()
        self.incident_store = IncidentStore()
        self.poller = TaskHistoryPoller(
            self.sf_client,
            self.cursor_store,
            lookback_hours=settings.monitor.LOOKBACK_HOURS,
        )

        self.dq_agent = DQAgent(self.executor)
        self.test_agent = TestAgent(self.executor)
        self.rerun_agent = RerunAgent()
        self.rollback_agent = RollbackAgent(self.sf_client, self.executor, self.rollback_policy)
        self.terminate_agent = TerminateAgent(self.sf_client)
        self.notification_agent = NotificationAgent()
        self.rca_agent = RCAAgent()
        self.approval = ApprovalGateway()

    def run_forever(self) -> None:
        logger.info("Starting monitor loop (poll=%ss)", settings.monitor.POLL_INTERVAL_SEC)
        try:
            while True:
                self.run_once()
                time.sleep(settings.monitor.POLL_INTERVAL_SEC)
        finally:
            self.sf_client.close()

    def run_once(self) -> None:
        events = self.poller.poll_new_events()
        if not events:
            logger.info("No new terminal task events")
            return
        for event in events:
            self._handle_event(event)
            self.poller.mark_processed(event)

    def _handle_event(self, event: TaskEvent) -> None:
        task_key, task_cfg = self._resolve_task(event.qualified_name)
        if not task_cfg:
            logger.info("Ignoring unmanaged task %s", event.qualified_name)
            return
        if not event.is_success:
            logger.warning("Managed task ended non-success: %s -> %s", event.qualified_name, event.state.value)
            return

        checks_to_run = task_cfg.get("on_success", [])
        if not checks_to_run:
            logger.info("No checks configured for %s", task_key)
            return

        for rule in checks_to_run:
            bundle_name = rule.get("check_bundle")
            check_bundle = get_check_bundle(self.task_policy, bundle_name)
            if rule.get("type") == "dq":
                results = self.dq_agent.run_checks(check_bundle)
            else:
                results = self.test_agent.run_tests(check_bundle)

            # Rerun failed checks as requested skill
            failed_checks = [chk for chk, r in zip(check_bundle, results, strict=False) if r.get("status") in {"FAIL", "ERROR"}]
            if failed_checks:
                rerun_results = self.rerun_agent.rerun_failed_checks(
                    (self.dq_agent.run_checks if rule.get("type") == "dq" else self.test_agent.run_tests),
                    failed_checks,
                    max_attempts=settings.monitor.HEAL_MAX_RETRIES,
                )
                # merge best effort: append rerun results for audit visibility
                results.extend(rerun_results)

            decision = DecisionEngine.summarize(results)
            if decision["status"] == "PASS":
                logger.info("Checks passed for %s bundle=%s", task_key, bundle_name)
            else:
                self._open_incident_and_act(event, task_key, task_cfg, decision, bundle_name)

    def _open_incident_and_act(
        self,
        event: TaskEvent,
        task_key: str,
        task_cfg: dict[str, Any],
        decision: dict[str, Any],
        bundle_name: str,
    ) -> None:
        incident = Incident(
            parent_task=task_key,
            failed_checks=decision["failed"],
            rollback_tables=task_cfg.get("rollback_tables", []),
        )
        incident.add_timeline("incident_opened", {"bundle": bundle_name, "failed_count": len(decision["failed"])})

        # rollback-required detection for downstream progression
        downstream_tasks = task_cfg.get("downstream_tasks", [])
        impacted = self.rollback_agent.detect_rollback_required(event, downstream_tasks)
        incident.downstream_impact = impacted

        # RCA
        rca = self.rca_agent.analyze(task_key, decision["failed"])
        incident.rca_summary = rca.get("rca_summary", "")
        incident.fix_recommendation = rca.get("fix_recommendation", "")
        incident.add_timeline("rca_generated", rca)

        # notify
        self.notification_agent.notify_failure(
            {
                "incident_id": incident.incident_id,
                "task": task_key,
                "failed_checks": decision["failed"],
                "downstream_impact": impacted,
                "requires_rollback": bool(impacted),
                "rca_summary": incident.rca_summary,
                "fix_recommendation": incident.fix_recommendation,
            }
        )
        incident.add_timeline("notification_sent", {})

        if impacted and incident.rollback_tables:
            restore_at = self.rollback_agent.compute_restore_timestamp(event)
            incident.rollback_timestamp = datetime.strptime(restore_at, "%Y-%m-%d %H:%M:%S")
            approval_result = self.approval.request_rollback_approval(incident)
            if approval_result.get("approved"):
                self.rollback_agent.execute_rollback(incident)
                actions = self.terminate_agent.terminate_or_suspend(downstream_tasks)
                incident.status = IncidentStatus.TERMINATED_DOWNSTREAM
                incident.add_timeline("downstream_terminated_or_suspended", {"actions": actions})
            else:
                incident.status = IncidentStatus.ROLLBACK_REJECTED
                incident.add_timeline("rollback_skipped_by_human", approval_result)
        else:
            incident.add_timeline(
                "rollback_not_required",
                {"reason": "No impacted downstream tasks or no rollback table mapping"},
            )
            incident.status = IncidentStatus.CLOSED

        self.incident_store.upsert(incident)

    def _resolve_task(self, qualified_task_name: str) -> tuple[str, dict[str, Any] | None]:
        tasks = self.task_policy.get("tasks", {})
        for key, cfg in tasks.items():
            if cfg.get("full_name", "").upper() == qualified_task_name.upper():
                return key, cfg
        return qualified_task_name, None
