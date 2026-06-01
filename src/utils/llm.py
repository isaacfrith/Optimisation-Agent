"""Shared LLM factory with deterministic fallback when no API key is set."""

import json
import os

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from schemas.models import StructuredOptimizationModel


def get_llm() -> BaseChatModel | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key.startswith("sk-your"):
        return None
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0,
    )


def llm_structured_or_fallback(
    llm: BaseChatModel | None,
    system: str,
    user: str,
    fallback: StructuredOptimizationModel,
) -> StructuredOptimizationModel:
    if llm is None:
        return fallback
    structured = llm.with_structured_output(StructuredOptimizationModel)
    return structured.invoke(
        [SystemMessage(content=system), HumanMessage(content=user)]
    )


def llm_text_or_fallback(
    llm: BaseChatModel | None,
    system: str,
    user: str,
    fallback: str,
) -> str:
    if llm is None:
        return fallback
    response = llm.invoke(
        [SystemMessage(content=system), HumanMessage(content=user)]
    )
    return str(response.content)


def dumps_model(data: dict) -> str:
    return json.dumps(data, indent=2, default=str)
