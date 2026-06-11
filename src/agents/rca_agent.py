"""RCA agent using check outcomes and optional LLM summarization."""

from __future__ import annotations

from typing import Any

from src.integrations.llm_provider import get_llm
from src.utils.logger import get_logger

logger = get_logger("rca_agent")


class RCAAgent:
    def __init__(self, use_llm: bool = True) -> None:
        self.use_llm = use_llm

    def analyze(self, parent_task: str, failed_checks: list[dict[str, Any]]) -> dict[str, str]:
        if not failed_checks:
            return {"rca_summary": "No failures detected.", "fix_recommendation": "No action required."}

        summary_lines = []
        for item in failed_checks:
            summary_lines.append(
                f"- {item.get('check_id') or item.get('check_name')}: "
                f"{item.get('failure_type') or item.get('status')} | {item.get('root_cause') or item.get('error_message', '')}"
            )
        base_summary = "\n".join(summary_lines)

        if not self.use_llm:
            return {
                "rca_summary": f"Parent task {parent_task} failed critical quality checks:\n{base_summary}",
                "fix_recommendation": "Investigate failed checks, fix source logic/data, rerun checks, then resume downstream tasks.",
            }
        try:
            llm = get_llm(strong=False)
            prompt = (
                "You are an RCA assistant for Snowflake task pipelines.\n"
                f"Task: {parent_task}\n"
                "Failed checks:\n"
                f"{base_summary}\n\n"
                "Return concise RCA summary and fix recommendation in two bullets."
            )
            msg = llm.invoke(prompt)
            text = getattr(msg, "content", str(msg))
            return {
                "rca_summary": str(text),
                "fix_recommendation": "Apply the recommendation, rerun failed checks, and validate before resuming downstream tasks.",
            }
        except Exception as e:
            logger.warning("RCA LLM unavailable, using deterministic summary: %s", e)
            return {
                "rca_summary": f"Parent task {parent_task} failed critical quality checks:\n{base_summary}",
                "fix_recommendation": "Investigate failed checks, fix source logic/data, rerun checks, then resume downstream tasks.",
            }
