from solver_sandbox.engine import solve, validate_problem


def test_scheduling_solve_success():
    result = solve(
        "scheduling",
        {"num_workers": 3, "num_tasks": 5, "max_tasks_per_worker": 2},
        [],
    )
    assert result.status == "success"
    assert result.objective is not None
    assert len(result.assignments) == 3
    assert "RESULT_JSON" in result.stdout or result.assignments


def test_routing_solve_success():
    raw_data = [
        {"x": 0, "y": 0, "demand": 0},
        {"x": 2, "y": 3, "demand": 2},
        {"x": 5, "y": 2, "demand": 3},
    ]
    result = solve(
        "routing",
        {"num_vehicles": 2, "max_capacity": 10, "depot": 0},
        raw_data,
    )
    assert result.status == "success"
    assert result.total_distance is not None
    assert len(result.routes) >= 1


def test_validation_blocks_infeasible_scheduling():
    issues = validate_problem(
        "scheduling",
        {"num_workers": 2, "num_tasks": 10, "max_tasks_per_worker": 2},
        [],
    )
    assert any(i.level == "error" for i in issues)
    result = solve(
        "scheduling",
        {"num_workers": 2, "num_tasks": 10, "max_tasks_per_worker": 2},
        [],
    )
    assert result.status == "error"
    assert result.error_message
