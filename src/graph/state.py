"""LangGraph state definition."""

from typing import Any, TypedDict


class OptimizationState(TypedDict, total=False):
    # UI: left panel (structured input)
    problem_type: str
    baseline_parameters: dict[str, Any]
    raw_data: list[dict[str, Any]]

    # UI: main panel (conversation)
    chat_history: list[dict[str, str]]
    user_prompt: str

    # Internal graph working memory
    structured_model: dict[str, Any]
    generated_code: str
    solver_output: str
    solver_status: str
    error_count: int
    review_feedback: str
    final_report: str
