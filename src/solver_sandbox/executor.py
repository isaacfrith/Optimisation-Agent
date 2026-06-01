"""Safe subprocess execution of generated OR-Tools scripts."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

INFEASIBLE_MARKERS = ("INFEASIBLE", "No feasible", "No routing solution")
SUCCESS_MARKERS = ("STATUS: OPTIMAL", "STATUS: FEASIBLE", "OBJECTIVE:")


def execute_solver_script(code: str, timeout_seconds: int = 180) -> tuple[str, str]:
    """
    Execute solver code in a subprocess and return (stdout_or_traceback, status).

    status is one of: success, infeasible, error
    """
    with tempfile.TemporaryDirectory() as tmp:
        script_path = Path(tmp) / "solver_run.py"
        script_path.write_text(code, encoding="utf-8")

        env = os.environ.copy()
        env.setdefault("OMP_NUM_THREADS", "1")
        env.setdefault("OMP_THREAD_LIMIT", "1")

        try:
            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return "Execution timed out.", "error"

        output = result.stdout
        if result.stderr:
            output = f"{output}\n{result.stderr}".strip()

        if result.returncode != 0:
            combined = output or result.stderr or "Unknown execution error"
            if not combined.strip():
                combined = f"Process exited with code {result.returncode}"
            return combined, "error"

        upper = output.upper()
        if any(marker.upper() in upper for marker in INFEASIBLE_MARKERS):
            return output, "infeasible"

        if any(marker in output for marker in SUCCESS_MARKERS):
            return output, "success"

        if re.search(r"STATUS:\s*(OPTIMAL|FEASIBLE)", output, re.IGNORECASE):
            return output, "success"

        return output, "success"
