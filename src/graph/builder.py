"""LangGraph StateGraph wiring."""

from __future__ import annotations

import os
from typing import Any, Literal

from langgraph.graph import END, StateGraph

from agents.coder import coder_node
from agents.formulator import formulator_node
from agents.reporter import reporter_node
from agents.reviewer import reviewer_node
from graph.state import OptimizationState
from solver_sandbox.executor import execute_solver_script
from utils.observability import get_logger

logger = get_logger(__name__)

MAX_RETRIES = int(os.getenv("MAX_SOLVER_RETRIES", "3"))


def executor_node(state: OptimizationState) -> dict[str, Any]:
    code = state.get("generated_code", "")
    if not code:
        return {
            "solver_output": "No generated code to execute.",
            "solver_status": "error",
        }

    logger.info("Executor: running OR-Tools script")
    output, status = execute_solver_script(code)
    return {"solver_output": output, "solver_status": status}


def _route_after_executor(
    state: OptimizationState,
) -> Literal["reviewer", "reporter"]:
    status = state.get("solver_status", "error")
    error_count = int(state.get("error_count", 0))

    if status in ("error", "infeasible") and error_count < MAX_RETRIES:
        return "reviewer"
    return "reporter"


def build_optimization_graph():
    graph = StateGraph(OptimizationState)

    graph.add_node("formulator", formulator_node)
    graph.add_node("coder", coder_node)
    graph.add_node("executor", executor_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("reporter", reporter_node)

    graph.set_entry_point("formulator")
    graph.add_edge("formulator", "coder")
    graph.add_edge("coder", "executor")
    graph.add_conditional_edges(
        "executor",
        _route_after_executor,
        {"reviewer": "reviewer", "reporter": "reporter"},
    )
    graph.add_edge("reviewer", "coder")
    graph.add_edge("reporter", END)

    return graph.compile()


def run_optimization(initial_state: OptimizationState) -> OptimizationState:
    app = build_optimization_graph()
    result = app.invoke(
        {
            "error_count": 0,
            "chat_history": initial_state.get("chat_history", []),
            **initial_state,
        }
    )
    return result
