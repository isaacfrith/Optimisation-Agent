"""CP-SAT assignment / scheduling template populated by the Coder node."""

from __future__ import annotations

import json
from typing import Any


def render_cpsat_assignment(model: dict[str, Any]) -> str:
    params = model.get("parameters", {})
    num_workers = int(params.get("num_workers", params.get("num_vehicles", 3)))
    num_tasks = int(params.get("num_tasks", 5))
    max_per_worker = int(params.get("max_tasks_per_worker", params.get("max_capacity", 2)))
    costs = params.get("costs")
    if costs is None:
        costs = [[(i + j) % 5 + 1 for j in range(num_tasks)] for i in range(num_workers)]

    payload = {
        "num_workers": num_workers,
        "num_tasks": num_tasks,
        "max_per_worker": max_per_worker,
        "costs": costs,
    }

    return f'''"""Auto-generated CP-SAT assignment model."""
from ortools.sat.python import cp_model

CONFIG = {json.dumps(payload, indent=4)}

def main():
    num_workers = CONFIG["num_workers"]
    num_tasks = CONFIG["num_tasks"]
    max_per_worker = CONFIG["max_per_worker"]
    costs = CONFIG["costs"]

    model = cp_model.CpModel()
    x = {{}}
    for w in range(num_workers):
        for t in range(num_tasks):
            x[w, t] = model.NewBoolVar(f"x_{{w}}_{{t}}")

    for t in range(num_tasks):
        model.Add(sum(x[w, t] for w in range(num_workers)) == 1)

    for w in range(num_workers):
        model.Add(sum(x[w, t] for t in range(num_tasks)) <= max_per_worker)

    model.Minimize(
        sum(costs[w][t] * x[w, t] for w in range(num_workers) for t in range(num_tasks))
    )

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 30.0
    solver.parameters.num_search_workers = 1
    status = solver.Solve(model)
    status_name = solver.StatusName(status)

    print("STATUS:", status_name)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("No feasible assignment found.")
        import json
        print("RESULT_JSON:", json.dumps({{"status": "INFEASIBLE"}}))
        return

    assignments = []
    print("OBJECTIVE:", solver.ObjectiveValue())
    print("ASSIGNMENTS:")
    for w in range(num_workers):
        assigned = [t for t in range(num_tasks) if solver.Value(x[w, t])]
        assignments.append({{"worker_id": w, "tasks": assigned}})
        print(f"  worker {{w}} -> tasks {{assigned}}")

    import json
    print("RESULT_JSON:", json.dumps({{
        "status": status_name,
        "objective": solver.ObjectiveValue(),
        "assignments": assignments,
    }}))

if __name__ == "__main__":
    main()
'''
