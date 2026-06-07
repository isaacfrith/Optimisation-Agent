import json
from typing import Any, Dict, Literal, Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState

from solver_sandbox.engine import solve, SolverResult

@tool
def analyze_data(
    state: Annotated[dict, InjectedState]
) -> str:
    """
    Analyze the raw data uploaded by the user. 
    Use this to understand the schema and summary of the data so you can formulate constraints.
    """
    raw_data = state.get("raw_data", [])
    if not raw_data:
        return "No data has been provided by the user."
    
    num_rows = len(raw_data)
    keys = list(raw_data[0].keys())
    sample = raw_data[:3]
    return f"Data contains {num_rows} rows.\nColumns: {keys}\nSample rows: {sample}"

@tool
def run_optimization(
    problem_type: Literal["scheduling", "routing", "assignment"],
    parameters: Dict[str, Any],
    state: Annotated[dict, InjectedState]
) -> str:
    """
    Run the OR-Tools optimization sandbox.
    
    Args:
        problem_type: The type of problem to solve (scheduling, routing, assignment).
        parameters: A dictionary of all variables and constraints for the problem.
            For scheduling/assignment: 
                - num_workers (int)
                - num_tasks (int)
                - max_tasks_per_worker (int)
            For routing:
                - num_vehicles (int)
                - max_capacity (int)
                - depot (int)
            
    Returns:
        A JSON string containing the solver output, status, generated python code, and assignments/routes.
    """
    raw_data = state.get("raw_data", [])
    
    result: SolverResult = solve(problem_type=problem_type, baseline_parameters=parameters, raw_data=raw_data)
    
    return json.dumps({
        "status": result.status,
        "objective": result.objective,
        "total_distance": result.total_distance,
        "assignments": result.assignments,
        "routes": result.routes,
        "error_message": result.error_message,
        "generated_code": result.generated_code,
        "stdout": result.stdout
    }, indent=2)
