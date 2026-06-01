from graph.builder import run_optimization


def test_end_to_end_scheduling_without_llm():
    result = run_optimization(
        {
            "problem_type": "scheduling",
            "baseline_parameters": {
                "num_workers": 2,
                "num_tasks": 4,
                "max_tasks_per_worker": 2,
            },
            "raw_data": [],
            "user_prompt": "Minimize assignment cost",
            "chat_history": [],
        }
    )
    assert result.get("final_report")
    assert result.get("solver_output")
    assert result.get("generated_code")
    assert "ortools" in result["generated_code"]
