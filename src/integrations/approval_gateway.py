"""Human-in-the-loop approval for rollback operations."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from src.config.settings import settings
from src.models.incident import Incident, IncidentStatus
from src.utils.logger import get_logger

logger = get_logger("approval")


class ApprovalGateway:
    def __init__(self, mode: str | None = None) -> None:
        self.mode = mode or settings.approval.MODE

    def request_rollback_approval(self, incident: Incident) -> dict[str, Any]:
        """Request human approval before Time Travel rollback."""
        incident.status = IncidentStatus.ROLLBACK_PENDING_APPROVAL
        incident.add_timeline("rollback_approval_requested", {
            "tables": incident.rollback_tables,
            "timestamp": incident.rollback_timestamp.isoformat() if incident.rollback_timestamp else None,
        })

        payload = {
            "incident_id": incident.incident_id,
            "parent_task": incident.parent_task,
            "rollback_tables": incident.rollback_tables,
            "rollback_timestamp": (
                incident.rollback_timestamp.isoformat() if incident.rollback_timestamp else None
            ),
            "downstream_impact": incident.downstream_impact,
            "failed_checks": incident.failed_checks,
            "rca_summary": incident.rca_summary,
        }

        if self.mode == "cli":
            return self._cli_approval(incident, payload)
        if self.mode == "auto_approve_simulation":
            return {"approved": True, "approved_by": "simulation", "payload": payload}
        return {"approved": False, "approved_by": None, "payload": payload, "reason": f"Unsupported mode: {self.mode}"}

    def _cli_approval(self, incident: Incident, payload: dict[str, Any]) -> dict[str, Any]:
        print("\n" + "=" * 60)
        print("ROLLBACK APPROVAL REQUIRED")
        print("=" * 60)
        print(f"Incident ID: {incident.incident_id}")
        print(f"Parent task: {incident.parent_task}")
        print(f"Tables to rollback: {', '.join(incident.rollback_tables)}")
        print(f"Restore timestamp: {payload.get('rollback_timestamp')}")
        print(f"Downstream impact: {incident.downstream_impact}")
        print("=" * 60)
        response = input("Approve Time Travel rollback? [y/N]: ").strip().lower()
        approved = response in ("y", "yes")
        approver = input("Your name/ID (if approved): ").strip() if approved else None

        if approved:
            incident.status = IncidentStatus.ROLLBACK_APPROVED
            incident.approved_by = approver or "unknown"
            incident.approved_at = datetime.now(UTC)
            incident.add_timeline("rollback_approved", {"approved_by": incident.approved_by})
            logger.info("Rollback approved by %s for incident %s", incident.approved_by, incident.incident_id)
        else:
            incident.status = IncidentStatus.ROLLBACK_REJECTED
            incident.add_timeline("rollback_rejected", {})
            logger.info("Rollback rejected for incident %s", incident.incident_id)

        return {"approved": approved, "approved_by": approver, "payload": payload}
