from graph.builder import run_optimization


def test_routing_problem_with_sample_data():
    result = run_optimization(
        {
            "problem_type": "routing",
            "baseline_parameters": {"num_vehicles": 2, "max_capacity": 15},
            "raw_data": [
                {"x": 0, "y": 0, "demand": 0},
                {"x": 2, "y": 3, "demand": 2},
                {"x": 5, "y": 2, "demand": 3},
                {"x": 7, "y": 8, "demand": 4},
            ],
            "user_prompt": "Minimize total distance",
            "chat_history": [],
        }
    )
    assert result.get("solver_status") in ("success", "infeasible", "error")
    assert "ROUTES" in result.get("solver_output", "") or "INFEASIBLE" in result.get(
        "solver_output", ""
    )
