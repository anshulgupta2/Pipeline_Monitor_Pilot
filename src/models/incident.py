"""Incident model for failure handling workflow."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4


class IncidentStatus(str, Enum):
    OPEN = "OPEN"
    ROLLBACK_PENDING_APPROVAL = "ROLLBACK_PENDING_APPROVAL"
    ROLLBACK_APPROVED = "ROLLBACK_APPROVED"
    ROLLBACK_REJECTED = "ROLLBACK_REJECTED"
    ROLLBACK_COMPLETED = "ROLLBACK_COMPLETED"
    TERMINATED_DOWNSTREAM = "TERMINATED_DOWNSTREAM"
    CLOSED = "CLOSED"


@dataclass
class Incident:
    incident_id: str = field(default_factory=lambda: str(uuid4()))
    parent_task: str = ""
    failed_checks: list[dict[str, Any]] = field(default_factory=list)
    downstream_impact: list[dict[str, Any]] = field(default_factory=list)
    rollback_tables: list[str] = field(default_factory=list)
    rollback_timestamp: datetime | None = None
    status: IncidentStatus = IncidentStatus.OPEN
    rca_summary: str = ""
    fix_recommendation: str = ""
    approved_by: str | None = None
    approved_at: datetime | None = None
    timeline: list[dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def add_timeline(self, event: str, details: dict[str, Any] | None = None) -> None:
        self.timeline.append(
            {
                "ts": datetime.now(UTC).isoformat(),
                "event": event,
                "details": details or {},
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "parent_task": self.parent_task,
            "failed_checks": self.failed_checks,
            "downstream_impact": self.downstream_impact,
            "rollback_tables": self.rollback_tables,
            "rollback_timestamp": self.rollback_timestamp.isoformat() if self.rollback_timestamp else None,
            "status": self.status.value,
            "rca_summary": self.rca_summary,
            "fix_recommendation": self.fix_recommendation,
            "approved_by": self.approved_by,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "timeline": self.timeline,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Incident:
        inc = cls(
            incident_id=data.get("incident_id", str(uuid4())),
            parent_task=data.get("parent_task", ""),
            failed_checks=data.get("failed_checks", []),
            downstream_impact=data.get("downstream_impact", []),
            rollback_tables=data.get("rollback_tables", []),
            status=IncidentStatus(data.get("status", "OPEN")),
            rca_summary=data.get("rca_summary", ""),
            fix_recommendation=data.get("fix_recommendation", ""),
            approved_by=data.get("approved_by"),
            timeline=data.get("timeline", []),
        )
        if data.get("rollback_timestamp"):
            inc.rollback_timestamp = datetime.fromisoformat(data["rollback_timestamp"])
        if data.get("approved_at"):
            inc.approved_at = datetime.fromisoformat(data["approved_at"])
        if data.get("created_at"):
            inc.created_at = datetime.fromisoformat(data["created_at"])
        return inc
