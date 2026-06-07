"""LangGraph state definition."""

from typing import Any
from langgraph.prebuilt.chat_agent_executor import AgentState

class OptimizationState(AgentState):
    # UI: left panel (structured input)
    raw_data: list[dict[str, Any]]
