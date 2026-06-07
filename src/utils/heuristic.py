"""Formulator node: business prompt -> structured JSON model."""

from __future__ import annotations

from typing import Any

from schemas.models import (
    ConstraintSpec,
    ObjectiveSpec,
    StructuredOptimizationModel,
    VariableSpec,
)
from utils.llm import dumps_model, get_llm, llm_structured_or_fallback
from utils.observability import get_logger

logger = get_logger(__name__)


def _heuristic_model(state: dict[str, Any]) -> StructuredOptimizationModel:
    problem_type = state.get("problem_type", "scheduling")
    baseline = state.get("baseline_parameters") or {}
    raw_data = state.get("raw_data") or []
    user_prompt = state.get("user_prompt", "")

    params = dict(baseline)
    if raw_data:
        params["row_count"] = len(raw_data)

    variables: list[VariableSpec] = []
    constraints: list[ConstraintSpec] = []

    if problem_type == "routing":
        variables.append(
            VariableSpec(
                name="route_assignment",
                var_type="bool",
                description="Binary assignment of customers to vehicle routes",
            )
        )
        constraints.append(
            ConstraintSpec(
                name="capacity",
                expression="sum(demands on route) <= vehicle_capacity",
                sense="<=",
                rhs=float(params.get("max_capacity", 15)),
                description="Each vehicle respects capacity",
            )
        )
        objective = ObjectiveSpec(
            sense="minimize",
            expression="total_travel_distance",
            description="Minimize fleet travel distance",
        )
    else:
        num_workers = int(params.get("num_workers", params.get("num_vehicles", 3)))
        num_tasks = int(params.get("num_tasks", max(5, len(raw_data) or 5)))
        variables.append(
            VariableSpec(
                name="assignment",
                var_type="bool",
                description="Worker-task assignment binaries",
            )
        )
        constraints.append(
            ConstraintSpec(
                name="one_task_per_worker_limit",
                expression="sum(assignments for worker w)",
                sense="<=",
                rhs=float(params.get("max_tasks_per_worker", 2)),
                description="Limit tasks per worker",
            )
        )
        params.setdefault("num_workers", num_workers)
        params.setdefault("num_tasks", num_tasks)
        objective = ObjectiveSpec(
            sense="minimize",
            expression="sum(cost[w,t] * x[w,t])",
            description="Minimize total assignment cost",
        )

    return StructuredOptimizationModel(
        problem_type=problem_type if problem_type in ("routing", "scheduling", "assignment", "custom") else "scheduling",
        variables=variables,
        constraints=constraints,
        objective=objective,
        parameters=params,
        data_summary=f"{len(raw_data)} data rows supplied" if raw_data else "Using default synthetic data",
        notes=user_prompt or "Baseline formulation only",
    )


def formulator_node(state: dict[str, Any]) -> dict[str, Any]:
    logger.info("Formulator: building structured model")
    llm = get_llm()
    baseline = state.get("baseline_parameters") or {}
    fallback = _heuristic_model(state)

    system = (
        "You are an operations research formulator. Merge baseline parameters and the "
        "user's natural-language request into a StructuredOptimizationModel. "
        "Do not invent OR-Tools code."
    )
    user = (
        f"Problem type: {state.get('problem_type')}\n"
        f"Baseline parameters: {dumps_model(baseline)}\n"
        f"Raw data sample: {dumps_model((state.get('raw_data') or [])[:5])}\n"
        f"User prompt: {state.get('user_prompt', '')}\n"
    )

    model = llm_structured_or_fallback(llm, system, user, fallback)
    return {"structured_model": model.model_dump()}
