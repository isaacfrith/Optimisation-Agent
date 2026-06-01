"""Reviewer node: analyze failures and prepare feedback for the Coder."""

from __future__ import annotations

from typing import Any

from utils.llm import get_llm, llm_text_or_fallback
from utils.observability import get_logger

logger = get_logger(__name__)


def reviewer_node(state: dict[str, Any]) -> dict[str, Any]:
    error_count = int(state.get("error_count", 0)) + 1
    solver_output = state.get("solver_output", "")
    structured = state.get("structured_model") or {}

    heuristic = (
        "Solver failed or returned infeasible. "
        "Relax capacity or max-per-worker limits by ~20%, "
        "or reduce task/customer count in parameters."
    )
    if "capacity" in solver_output.lower():
        heuristic = (
            "Capacity constraint likely too tight. "
            "Increase max_capacity / vehicle_capacity in parameters by 25%."
        )
    elif "SyntaxError" in solver_output or "Traceback" in solver_output:
        heuristic = "Fix syntax issues; regenerate from template without manual OR-Tools edits."

    llm = get_llm()
    system = (
        "You are an optimization reviewer. Given solver output and the structured model, "
        "write concise guidance for the Coder to adjust parameters or constraints. "
        "Do not write code."
    )
    user = (
        f"Structured model parameters: {structured.get('parameters')}\n"
        f"Solver output:\n{solver_output}"
    )
    feedback = llm_text_or_fallback(llm, system, user, heuristic)

    params = dict(structured.get("parameters") or {})
    if error_count >= 2:
        for key in ("max_capacity", "vehicle_capacity", "max_tasks_per_worker"):
            if key in params and isinstance(params[key], (int, float)):
                params[key] = int(params[key] * 1.25) + 1
        structured = {**structured, "parameters": params}

    logger.info("Reviewer: error_count=%s", error_count)
    return {
        "review_feedback": feedback,
        "error_count": error_count,
        "structured_model": structured,
    }
