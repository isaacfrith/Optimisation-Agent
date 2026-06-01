"""Coder node: structured model -> templated OR-Tools script."""

from __future__ import annotations

from typing import Any

from solver_sandbox.templates.cpsat_assignment import render_cpsat_assignment
from solver_sandbox.templates.routing_vrp import render_routing_vrp
from utils.llm import dumps_model, get_llm, llm_text_or_fallback
from utils.observability import get_logger

logger = get_logger(__name__)


def _render_from_template(state: dict[str, Any]) -> str:
    model = state.get("structured_model") or {}
    problem_type = model.get("problem_type") or state.get("problem_type", "scheduling")
    raw_data = state.get("raw_data") or []

    if problem_type == "routing":
        return render_routing_vrp(model, raw_data)
    return render_cpsat_assignment(model)


def coder_node(state: dict[str, Any]) -> dict[str, Any]:
    logger.info("Coder: selecting OR-Tools template")
    code = _render_from_template(state)

    feedback = state.get("review_feedback")
    if feedback:
        llm = get_llm()
        system = (
            "You adjust constraint parameters in an existing OR-Tools script. "
            "Return the full updated Python script only. Keep ortools APIs unchanged."
        )
        user = (
            f"Review feedback:\n{feedback}\n\n"
            f"Structured model:\n{dumps_model(state.get('structured_model') or {})}\n\n"
            f"Current script:\n{code}"
        )
        code = llm_text_or_fallback(llm, system, user, code)
        if "from ortools" not in code:
            logger.warning("LLM edit missing ortools imports; reverting to template")
            code = _render_from_template(state)

    return {"generated_code": code, "review_feedback": ""}
