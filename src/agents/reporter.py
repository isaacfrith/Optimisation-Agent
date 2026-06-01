"""Reporter node: numerical output -> human-readable summary."""

from __future__ import annotations

from typing import Any

import pandas as pd

from utils.llm import get_llm, llm_text_or_fallback
from utils.observability import get_logger

logger = get_logger(__name__)


def _parse_solver_tables(solver_output: str) -> pd.DataFrame | None:
    rows: list[dict[str, str]] = []
    for line in solver_output.splitlines():
        line = line.strip()
        if line.startswith("worker") or "vehicle" in line and "->" in line:
            parts = line.replace("->", ":").split(":")
            if len(parts) >= 2:
                rows.append({"entity": parts[0].strip(), "assignment": parts[-1].strip()})
        elif line.startswith("vehicle") and "route" in line.lower():
            rows.append({"route": line})
    if not rows:
        return None
    return pd.DataFrame(rows)


def _heuristic_report(state: dict[str, Any]) -> str:
    output = state.get("solver_output", "")
    status = state.get("solver_status", "unknown")
    problem = state.get("problem_type", "optimization")
    table = _parse_solver_tables(output)

    lines = [
        f"## Optimization Report ({problem})",
        f"**Solver status:** {status}",
        "",
        "### Summary",
    ]
    if status == "success":
        lines.append("The solver found a feasible solution. Details below.")
    elif status == "infeasible":
        lines.append(
            "The model is infeasible with current constraints. "
            "Try relaxing capacity or assignment limits."
        )
    else:
        lines.append("The solver did not complete successfully. See execution log.")

    lines.extend(["", "### Raw solver output", "```", output.strip(), "```"])

    if table is not None and not table.empty:
        lines.extend(["", "### Parsed assignments", f"```\n{table.to_string(index=False)}\n```"])

    return "\n".join(lines)


def reporter_node(state: dict[str, Any]) -> dict[str, Any]:
    logger.info("Reporter: generating final summary")
    fallback = _heuristic_report(state)
    llm = get_llm()
    system = (
        "You are an operations research analyst. Summarize solver output for a business user. "
        "Include status, objective value if present, and key assignments. Use markdown."
    )
    user = (
        f"Problem: {state.get('problem_type')}\n"
        f"User request: {state.get('user_prompt', '')}\n"
        f"Solver status: {state.get('solver_status')}\n"
        f"Output:\n{state.get('solver_output', '')}"
    )
    report = llm_text_or_fallback(llm, system, user, fallback)
    return {"final_report": report}
