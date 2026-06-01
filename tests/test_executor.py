from solver_sandbox.executor import execute_solver_script
from solver_sandbox.templates.routing_vrp import render_routing_vrp


def test_routing_template_executes_successfully():
    model = {"parameters": {"num_vehicles": 2, "max_capacity": 15, "depot": 0}}
    raw_data = [
        {"x": 0, "y": 0, "demand": 0},
        {"x": 2, "y": 3, "demand": 2},
        {"x": 5, "y": 2, "demand": 3},
    ]
    code = render_routing_vrp(model, raw_data)
    output, status = execute_solver_script(code, timeout_seconds=60)
    assert status == "success"
    assert "ROUTES" in output or "TOTAL_DISTANCE" in output


def test_syntax_error_returns_error_status():
    code = "def main():\n    print(undefined_var)\n\nmain()\n"
    output, status = execute_solver_script(code, timeout_seconds=10)
    assert status == "error"
    assert output
