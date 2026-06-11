"""Parse run_dqm_validation procedure output and determine pass/fail."""

from __future__ import annotations

import re
from typing import Any


# Example:
# SUCCESS: Executed 2 QCs | Pass: 0 | Fail: 2 | Internal: @... | S3: s3://...
_DQM_PATTERN = re.compile(
    r"(?P<prefix>\w+):\s*Executed\s+(?P<executed>\d+)\s+QCs\s*\|\s*"
    r"Pass:\s*(?P<pass>\d+)\s*\|\s*Fail:\s*(?P<fail>\d+)",
    re.IGNORECASE,
)


def extract_dqm_message(dqm_result: dict[str, Any]) -> str:
    """Extract the procedure return message from call_procedure output."""
    if dqm_result.get("status") == "ERROR":
        return str(dqm_result.get("error_message", ""))

    message = dqm_result.get("message")
    if message:
        return str(message)

    rows = dqm_result.get("rows") or []
    if rows:
        first = rows[0]
        if isinstance(first, (list, tuple)) and first:
            return str(first[0])
        return str(first)

    return ""


def parse_dqm_validation_result(message: str) -> dict[str, Any]:
    """Parse run_dqm_validation return string into structured counts."""
    match = _DQM_PATTERN.search(message)
    if not match:
        return {
            "parsed": False,
            "raw_message": message,
            "executed": None,
            "pass": None,
            "fail": None,
            "validation_passed": False,
            "reason": "unparseable_result",
        }

    executed = int(match.group("executed"))
    passed = int(match.group("pass"))
    failed = int(match.group("fail"))
    prefix = match.group("prefix").upper()

    # Pass only when every executed QC passed (Pass == Executed, Fail == 0)
    validation_passed = (
        executed > 0
        and passed == executed
        and failed == 0
        and prefix in {"SUCCESS", "OK"}
    )

    reason = "all_checks_passed" if validation_passed else "qc_failures_detected"
    if executed == 0:
        reason = "no_checks_executed"
    elif passed != executed:
        reason = f"pass_count_mismatch: {passed}/{executed}"

    return {
        "parsed": True,
        "raw_message": message,
        "prefix": prefix,
        "executed": executed,
        "pass": passed,
        "fail": failed,
        "validation_passed": validation_passed,
        "reason": reason,
    }


def evaluate_dqm_result(dqm_result: dict[str, Any]) -> dict[str, Any]:
    """Evaluate full call_procedure response for DQM pass/fail."""
    if dqm_result.get("status") == "ERROR":
        return {
            "validation_passed": False,
            "parsed": False,
            "reason": "procedure_error",
            "error_message": dqm_result.get("error_message"),
            "raw_message": "",
        }

    message = extract_dqm_message(dqm_result)
    parsed = parse_dqm_validation_result(message)
    parsed["procedure_status"] = dqm_result.get("status")
    return parsed
