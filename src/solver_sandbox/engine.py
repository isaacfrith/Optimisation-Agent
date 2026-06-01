"""Direct OR-Tools solve API for the UI and tests."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Literal

from agents.formulator import _heuristic_model
from solver_sandbox.executor import execute_solver_script
from solver_sandbox.templates.cpsat_assignment import render_cpsat_assignment
from solver_sandbox.templates.routing_vrp import render_routing_vrp

ProblemType = Literal["scheduling", "routing", "assignment"]


@dataclass
class ValidationIssue:
    level: Literal["error", "warning"]
    message: str


@dataclass
class SolverResult:
    status: Literal["success", "infeasible", "error"]
    stdout: str
    generated_code: str
    objective: float | None = None
    assignments: list[dict[str, Any]] = field(default_factory=list)
    routes: list[dict[str, Any]] = field(default_factory=list)
    total_distance: int | None = None
    error_message: str | None = None


def validate_problem(
    problem_type: str,
    baseline_parameters: dict[str, Any],
    raw_data: list[dict[str, Any]],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    params = baseline_parameters or {}

    if problem_type == "routing":
        n_stops = len(raw_data) if raw_data else 5
        if raw_data and n_stops < 2:
            issues.append(
                ValidationIssue("error", "Routing needs at least 2 locations (depot + 1 stop).")
            )
        num_vehicles = int(params.get("num_vehicles", 1))
        capacity = int(params.get("max_capacity", 15))
        total_demand = sum(int(r.get("demand", 0)) for r in raw_data) if raw_data else 9
        if total_demand > num_vehicles * capacity:
            issues.append(
                ValidationIssue(
                    "error",
                    f"Total demand ({total_demand}) exceeds fleet capacity "
                    f"({num_vehicles} vehicles × {capacity} = {num_vehicles * capacity}). "
                    "Increase capacity or add vehicles.",
                )
            )
    else:
        num_workers = int(params.get("num_workers", 3))
        num_tasks = int(params.get("num_tasks", 5))
        max_per = int(params.get("max_tasks_per_worker", 2))
        capacity = num_workers * max_per
        if num_tasks > capacity:
            issues.append(
                ValidationIssue(
                    "error",
                    f"{num_tasks} tasks cannot be assigned to {num_workers} workers "
                    f"(max {max_per} each → capacity {capacity}). "
                    "Add workers or raise max tasks per worker.",
                )
            )

    return issues


def _render_code(
    problem_type: str,
    structured_model: dict[str, Any],
    raw_data: list[dict[str, Any]],
) -> str:
    if problem_type == "routing":
        return render_routing_vrp(structured_model, raw_data)
    return render_cpsat_assignment(structured_model)


def parse_solver_output(stdout: str, problem_type: str) -> dict[str, Any]:
    for line in stdout.splitlines():
        if line.startswith("RESULT_JSON:"):
            return json.loads(line[len("RESULT_JSON:") :].strip())

    parsed: dict[str, Any] = {"assignments": [], "routes": []}
    obj_match = re.search(r"OBJECTIVE:\s*([\d.]+)", stdout)
    if obj_match:
        parsed["objective"] = float(obj_match.group(1))

    dist_match = re.search(r"TOTAL_DISTANCE:\s*(\d+)", stdout)
    if dist_match:
        parsed["total_distance"] = int(dist_match.group(1))

    if problem_type == "routing":
        for line in stdout.splitlines():
            m = re.match(r"\s*vehicle\s+(\d+):\s*(\[.*?\])", line)
            if m:
                parsed["routes"].append(
                    {
                        "vehicle_id": int(m.group(1)),
                        "stops": json.loads(m.group(2).replace("'", '"')),
                    }
                )
    else:
        for line in stdout.splitlines():
            m = re.match(r"\s*worker\s+(\d+)\s*->\s*tasks\s*(\[.*?\])", line)
            if m:
                parsed["assignments"].append(
                    {
                        "worker_id": int(m.group(1)),
                        "tasks": json.loads(m.group(2).replace("'", '"')),
                    }
                )

    return parsed


def solve(
    problem_type: str,
    baseline_parameters: dict[str, Any],
    raw_data: list[dict[str, Any]] | None = None,
    *,
    timeout_seconds: int = 60,
) -> SolverResult:
    """Run OR-Tools directly (no LangGraph) — primary path for the UI."""
    raw_data = raw_data or []
    issues = validate_problem(problem_type, baseline_parameters, raw_data)
    blocking = [i for i in issues if i.level == "error"]
    if blocking:
        return SolverResult(
            status="error",
            stdout="",
            generated_code="",
            error_message=blocking[0].message,
        )

    state = {
        "problem_type": problem_type,
        "baseline_parameters": baseline_parameters,
        "raw_data": raw_data,
        "user_prompt": "",
    }
    model = _heuristic_model(state)
    structured = model.model_dump()
    code = _render_code(problem_type, structured, raw_data)
    stdout, status = execute_solver_script(code, timeout_seconds=timeout_seconds)

    if status == "error" and "timed out" in stdout.lower():
        return SolverResult(
            status="error",
            stdout=stdout,
            generated_code=code,
            error_message="Solver timed out. Try simplifying the problem.",
        )

    parsed = parse_solver_output(stdout, problem_type)
    return SolverResult(
        status=status,
        stdout=stdout,
        generated_code=code,
        objective=parsed.get("objective"),
        assignments=parsed.get("assignments", []),
        routes=parsed.get("routes", []),
        total_distance=parsed.get("total_distance"),
        error_message=None if status != "error" else stdout[:500],
    )
