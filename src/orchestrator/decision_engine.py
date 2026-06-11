"""Decision engine for check outcomes."""

from __future__ import annotations


class DecisionEngine:
    @staticmethod
    def summarize(check_results: list[dict]) -> dict:
        if not check_results:
            return {"status": "SKIPPED", "failed": [], "passed": []}
        failed = [r for r in check_results if r.get("status") in {"FAIL", "ERROR"} and r.get("critical", True)]
        passed = [r for r in check_results if r.get("status") == "PASS"]
        status = "FAIL" if failed else "PASS"
        return {"status": status, "failed": failed, "passed": passed}
