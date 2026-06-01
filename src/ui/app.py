"""Streamlit UI — guided workflow with a direct OR-Tools solve path."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from graph.builder import run_optimization
from solver_sandbox.engine import (
    SolverResult,
    ValidationIssue,
    parse_solver_output,
    solve,
    validate_problem,
)
from ui.sample_data import EXAMPLES, example_to_dataframe

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

PROBLEM_HELP = {
    "scheduling": "Assign tasks to workers. Each task goes to exactly one worker.",
    "routing": "Plan vehicle routes from a depot. Minimize travel distance.",
    "assignment": "Same as scheduling — assign jobs to people or machines.",
}


def _init_session() -> None:
    defaults = {
        "problem_type": "scheduling",
        "baseline_parameters": dict(EXAMPLES["scheduling"]["baseline_parameters"]),
        "raw_data": [],
        "last_result": None,
        "use_ai_pipeline": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _load_example(problem_type: str) -> None:
    ex = EXAMPLES[problem_type]
    st.session_state.problem_type = problem_type
    st.session_state.baseline_parameters = dict(ex["baseline_parameters"])
    st.session_state.raw_data = [dict(r) for r in ex.get("raw_data", [])]


def _render_validation(issues: list[ValidationIssue]) -> bool:
    if not issues:
        st.success("Problem looks feasible — ready to solve.")
        return True
    ok = True
    for issue in issues:
        if issue.level == "error":
            st.error(issue.message)
            ok = False
        else:
            st.warning(issue.message)
    return ok


def _render_results(result) -> None:
    if result is None:
        return

    if result.status == "success":
        st.success("Solution found")
    elif result.status == "infeasible":
        st.warning("No feasible solution — try relaxing capacity or adding resources.")
    else:
        st.error(result.error_message or "Solver failed")

    m1, m2, m3 = st.columns(3)
    if result.objective is not None:
        m1.metric("Objective (cost)", f"{result.objective:.0f}")
    if result.total_distance is not None:
        m2.metric("Total distance", result.total_distance)
    m3.metric("Status", result.status.upper())

    tab_summary, tab_table, tab_map, tab_log = st.tabs(
        ["Summary", "Assignments / Routes", "Map", "Solver log"]
    )

    with tab_summary:
        if result.assignments:
            rows = []
            for a in result.assignments:
                wid = a.get("worker_id", "?")
                tasks = a.get("tasks", [])
                rows.append(
                    {
                        "Worker": f"Worker {wid}",
                        "Assigned tasks": ", ".join(str(t) for t in tasks) or "—",
                        "Load": len(tasks),
                    }
                )
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        elif result.routes:
            rows = []
            for r in result.routes:
                stops = r.get("stops", [])
                rows.append(
                    {
                        "Vehicle": f"Vehicle {r.get('vehicle_id', '?')}",
                        "Route (stop indices)": " → ".join(str(s) for s in stops),
                        "Distance": r.get("distance", "—"),
                    }
                )
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No structured assignments in output. Check the solver log tab.")

    with tab_table:
        if st.session_state.raw_data and st.session_state.problem_type == "routing":
            st.dataframe(pd.DataFrame(st.session_state.raw_data), use_container_width=True)
        elif result.assignments:
            st.json(result.assignments)
        elif result.routes:
            st.json(result.routes)

    with tab_map:
        raw = st.session_state.raw_data
        if (
            st.session_state.problem_type == "routing"
            and raw
            and all("x" in r and "y" in r for r in raw)
        ):
            map_df = pd.DataFrame(
                {
                    "lat": [float(r["y"]) for r in raw],
                    "lon": [float(r["x"]) for r in raw],
                    "name": [r.get("name", f"Stop {i}") for i, r in enumerate(raw)],
                }
            )
            st.map(map_df, latitude="lat", longitude="lon")
            if result.routes:
                st.caption("Stop indices in routes refer to row order in your data table.")
        else:
            st.caption("Map is available for routing problems with x/y coordinates.")

    with tab_log:
        st.code(result.stdout or "(empty)", language="text")
        with st.expander("Generated OR-Tools script"):
            st.code(result.generated_code or "", language="python")


def main() -> None:
    st.set_page_config(
        page_title="Optimization Studio",
        page_icon="🎯",
        layout="wide",
    )
    _init_session()

    st.title("Optimization Studio")
    st.markdown(
        "Configure your problem, then click **Run optimizer**. "
        "OR-Tools solves it deterministically; enable the AI pipeline only for natural-language refinements."
    )

    # --- Step 1: Problem type ---
    st.subheader("1. What are you optimizing?")
    problem_type = st.radio(
        "Problem type",
        options=["scheduling", "routing", "assignment"],
        index=["scheduling", "routing", "assignment"].index(st.session_state.problem_type),
        format_func=lambda x: x.replace("_", " ").title(),
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state.problem_type = problem_type
    st.caption(PROBLEM_HELP[problem_type])

    col_ex, _ = st.columns([1, 3])
    with col_ex:
        if st.button("Load example problem", type="secondary"):
            _load_example(problem_type)
            st.rerun()

    st.divider()

    # --- Step 2: Parameters ---
    st.subheader("2. Constraints & capacity")
    params = st.session_state.baseline_parameters

    if problem_type == "routing":
        c1, c2, c3 = st.columns(3)
        params["num_vehicles"] = c1.number_input(
            "Vehicles",
            min_value=1,
            value=int(params.get("num_vehicles", 2)),
        )
        params["max_capacity"] = c2.number_input(
            "Capacity per vehicle",
            min_value=1,
            value=int(params.get("max_capacity", 10)),
        )
        params["depot"] = c3.number_input(
            "Depot index (first row = 0)",
            min_value=0,
            value=int(params.get("depot", 0)),
        )
    else:
        c1, c2, c3 = st.columns(3)
        params["num_workers"] = c1.number_input(
            "Workers",
            min_value=1,
            value=int(params.get("num_workers", 3)),
        )
        params["num_tasks"] = c2.number_input(
            "Tasks",
            min_value=1,
            value=int(params.get("num_tasks", 5)),
        )
        params["max_tasks_per_worker"] = c3.number_input(
            "Max tasks per worker",
            min_value=1,
            value=int(params.get("max_tasks_per_worker", 2)),
        )

    st.session_state.baseline_parameters = params

    st.divider()

    # --- Step 3: Data ---
    st.subheader("3. Data")
    if problem_type == "routing":
        st.caption("Each row is a stop. Include `x`, `y`, and `demand` (0 for depot).")
        default_df = (
            pd.DataFrame(st.session_state.raw_data)
            if st.session_state.raw_data
            else example_to_dataframe("routing")
        )
        edited = st.data_editor(
            default_df,
            num_rows="dynamic",
            use_container_width=True,
            key="routing_data_editor",
        )
        st.session_state.raw_data = edited.to_dict(orient="records")
    else:
        st.caption("Scheduling uses the worker/task counts above — no CSV required.")
        st.session_state.raw_data = []

    st.divider()

    # --- Feasibility ---
    st.subheader("4. Check & solve")
    issues = validate_problem(
        problem_type,
        st.session_state.baseline_parameters,
        st.session_state.raw_data,
    )
    can_solve = _render_validation(issues)

    use_ai = st.checkbox(
        "Use AI pipeline (LangGraph + optional OpenAI)",
        value=st.session_state.use_ai_pipeline,
        help="Slower. Use when you need natural-language constraint tweaks.",
    )
    st.session_state.use_ai_pipeline = use_ai

    run_clicked = st.button(
        "Run optimizer",
        type="primary",
        disabled=not can_solve,
        use_container_width=True,
    )

    if run_clicked and can_solve:
        with st.status("Solving…", expanded=True) as status:
            if use_ai:
                status.write("Running LangGraph pipeline…")
                graph_result = run_optimization(
                    {
                        "problem_type": problem_type,
                        "baseline_parameters": st.session_state.baseline_parameters,
                        "raw_data": st.session_state.raw_data,
                        "user_prompt": "Solve with current settings.",
                        "chat_history": [],
                    }
                )
                parsed = parse_solver_output(
                    graph_result.get("solver_output", ""), problem_type
                )
                st.session_state.last_result = SolverResult(
                    status=graph_result.get("solver_status", "error"),
                    stdout=graph_result.get("solver_output", ""),
                    generated_code=graph_result.get("generated_code", ""),
                    objective=parsed.get("objective"),
                    assignments=parsed.get("assignments", []),
                    routes=parsed.get("routes", []),
                    total_distance=parsed.get("total_distance"),
                )
            else:
                status.write("Running OR-Tools…")
                st.session_state.last_result = solve(
                    problem_type,
                    st.session_state.baseline_parameters,
                    st.session_state.raw_data,
                )
            status.update(label="Done", state="complete")

    st.divider()

    # --- Results ---
    st.subheader("Results")
    _render_results(st.session_state.last_result)

    # --- Optional refinement ---
    with st.expander("Refine with natural language (optional)"):
        refinement = st.text_area(
            "Describe a change",
            placeholder="e.g. Prefer worker 0 for task 3, or reduce vehicle 1 capacity",
        )
        if st.button("Re-run with refinement", disabled=not refinement):
            with st.spinner("Re-running AI pipeline…"):
                graph_result = run_optimization(
                    {
                        "problem_type": problem_type,
                        "baseline_parameters": st.session_state.baseline_parameters,
                        "raw_data": st.session_state.raw_data,
                        "user_prompt": refinement,
                        "chat_history": [],
                    }
                )
                parsed = parse_solver_output(
                    graph_result.get("solver_output", ""), problem_type
                )
                st.session_state.last_result = SolverResult(
                    status=graph_result.get("solver_status", "error"),
                    stdout=graph_result.get("solver_output", ""),
                    generated_code=graph_result.get("generated_code", ""),
                    objective=parsed.get("objective"),
                    assignments=parsed.get("assignments", []),
                    routes=parsed.get("routes", []),
                    total_distance=parsed.get("total_distance"),
                )
            st.rerun()

    has_api_key = bool(
        os.getenv("OPENAI_API_KEY")
        and not os.getenv("OPENAI_API_KEY", "").startswith("sk-your")
    )
    st.sidebar.header("About")
    st.sidebar.markdown(
        "**Default:** direct OR-Tools (fast, no API key).\n\n"
        "**AI pipeline:** formulator → coder → executor → reporter."
    )
    st.sidebar.info(
        "OpenAI connected." if has_api_key else "No OpenAI key — AI steps use heuristics."
    )


if __name__ == "__main__":
    main()
