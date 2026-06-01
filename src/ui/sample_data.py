"""Built-in example datasets for the UI."""

from __future__ import annotations

import pandas as pd

SCHEDULING_EXAMPLE = {
    "label": "Office shift assignment",
    "problem_type": "scheduling",
    "baseline_parameters": {
        "num_workers": 3,
        "num_tasks": 6,
        "max_tasks_per_worker": 2,
    },
    "raw_data": [],
}

ROUTING_EXAMPLE = {
    "label": "City delivery routes",
    "problem_type": "routing",
    "baseline_parameters": {
        "num_vehicles": 2,
        "max_capacity": 10,
        "depot": 0,
    },
    "raw_data": [
        {"name": "Depot", "x": 0, "y": 0, "demand": 0},
        {"name": "Shop A", "x": 2, "y": 3, "demand": 2},
        {"name": "Shop B", "x": 5, "y": 2, "demand": 3},
        {"name": "Shop C", "x": 7, "y": 8, "demand": 2},
        {"name": "Shop D", "x": 1, "y": 9, "demand": 2},
    ],
}

EXAMPLES = {
    "scheduling": SCHEDULING_EXAMPLE,
    "routing": ROUTING_EXAMPLE,
    "assignment": {
        **SCHEDULING_EXAMPLE,
        "label": "Project task assignment",
        "problem_type": "assignment",
    },
}


def example_to_dataframe(problem_type: str) -> pd.DataFrame:
    raw = EXAMPLES[problem_type].get("raw_data", [])
    if not raw:
        return pd.DataFrame()
    return pd.DataFrame(raw)
