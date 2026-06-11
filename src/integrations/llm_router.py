"""Route LLM calls by task type (pattern from Backend_AI_V1)."""

from enum import Enum

from langchain_core.language_models import BaseChatModel

from src.integrations.llm_provider import get_llm


class LLMTask(str, Enum):
    FAILURE_CLASSIFY = "failure_classify"
    RCA_SUMMARY = "rca_summary"
    RECOMMENDATION = "recommendation"
    SQL_HEAL = "sql_heal"


_FAST_TASKS = {LLMTask.FAILURE_CLASSIFY, LLMTask.RECOMMENDATION}


def get_llm_for_task(task: LLMTask) -> BaseChatModel:
    return get_llm(strong=task not in _FAST_TASKS)
