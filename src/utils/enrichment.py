"""Execution result enrichment for RCA (adapted from Backend_AI_V1)."""

from __future__ import annotations

from typing import Any


def _next_action(status: str, failure_type: str | None) -> str:
    if status == "PASS":
        return "No action"
    if status == "ERROR":
        mapping = {
            "SYNTAX_ERROR": "Fix SQL syntax or re-generate",
            "INVALID_COLUMN": "Validate column name against schema",
            "PERMISSION_ERROR": "Grant Snowflake access or escalate",
        }
        return mapping.get(failure_type or "", "Review error and re-run")
    if failure_type == "DATA_VIOLATION":
        return "Fix source data or apply remediation rule"
    return "Investigate and remediate"


def enrich_check_result(result: dict[str, Any], check_def: dict[str, Any] | None = None) -> dict[str, Any]:
    out = dict(result)
    check = check_def or {}
    status = out.get("status", "SKIPPED")
    failed = int(out.get("failed_row_count") or 0)

    out.setdefault("check_id", check.get("id", ""))
    out.setdefault("check_name", check.get("name", ""))
    out.setdefault("critical", check.get("critical", True))

    if status == "PASS":
        out["failure_type"] = None
        out["root_cause"] = ""
        out["recommendation"] = "No action required"
        out["next_action"] = "No action"
    elif status == "FAIL":
        out["failure_type"] = "DATA_VIOLATION"
        out["root_cause"] = (
            f"Check '{check.get('name', out.get('check_id'))}' failed with "
            f"{failed:,} violating rows."
        )
        out["recommendation"] = "Review source data and rollback downstream if needed."
        out["next_action"] = _next_action(status, out["failure_type"])
    elif status == "ERROR":
        out["failure_type"] = out.get("error_type", "EXECUTION_ERROR")
        out["root_cause"] = out.get("error_message", "Unknown execution error")
        out["recommendation"] = _next_action(status, out["failure_type"])
        out["next_action"] = out["recommendation"]
    else:
        out.setdefault("failure_type", None)
        out.setdefault("root_cause", "")
        out.setdefault("recommendation", "")
        out.setdefault("next_action", "")

    return out
