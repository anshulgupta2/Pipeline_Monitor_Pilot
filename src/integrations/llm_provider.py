"""LLM provider (pattern from Backend_AI_V1)."""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from src.config.settings import settings


class LLMProvider:
    _strong: ChatOpenAI | None = None
    _fast: ChatOpenAI | None = None

    @classmethod
    def get_strong(cls) -> ChatOpenAI:
        if cls._strong is None:
            llm = settings.llm
            if not llm.API_KEY:
                raise ValueError("LLM_API_KEY must be set for RCA agent")
            cls._strong = ChatOpenAI(
                api_key=llm.API_KEY,
                base_url=llm.BASE_URL,
                model=llm.MODEL,
                temperature=llm.TEMPERATURE,
                timeout=llm.TIMEOUT,
                max_retries=llm.MAX_RETRIES,
            )
        return cls._strong

    @classmethod
    def get_fast(cls) -> ChatOpenAI:
        if cls._fast is None:
            llm = settings.llm
            if not llm.API_KEY:
                raise ValueError("LLM_API_KEY must be set for RCA agent")
            cls._fast = ChatOpenAI(
                api_key=llm.API_KEY,
                base_url=llm.BASE_URL,
                model=llm.MODEL_FAST,
                temperature=llm.TEMPERATURE,
                timeout=llm.TIMEOUT,
                max_retries=llm.MAX_RETRIES,
            )
        return cls._fast


def get_llm(strong: bool = True) -> ChatOpenAI:
    return LLMProvider.get_strong() if strong else LLMProvider.get_fast()
