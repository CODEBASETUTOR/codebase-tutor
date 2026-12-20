"""
Safe sandboxed Python code execution engine for CodeBase Tutor's Interactive Playground.
Validates syntax and blocks dangerous imports/builtins via AST inspection before running
inside an isolated Python subprocess (`python -I`) with a strict timeout.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import tempfile
import time
from typing import Any

MAX_CODE_LENGTH = 8000
EXECUTION_TIMEOUT_SECONDS = 3.0
MAX_OUTPUT_CHARS = 12000

BLOCKED_MODULES = {
    "os",
    "sys",
    "subprocess",
    "shutil",
    "pathlib",
    "socket",
    "http",
    "urllib",
    "requests",
    "ctypes",
    "importlib",
    "pickle",
    "marshal",
    "multiprocessing",
    "threading",
    "signal",
    "pty",
    "fcntl",
    "winreg",
    "webbrowser",
    "sqlite3",
    "tempfile",
    "glob",
}

BLOCKED_CALLS = {
    "open",
    "eval",
    "exec",
    "compile",
    "__import__",
    "breakpoint",
    "exit",
    "quit",
    "globals",
    "locals",
    "vars",
    "dir",
    "getattr",
    "setattr",
    "delattr",
}


def _validate_python_ast(source_code: str) -> str | None:
    """Return an error string if the Python AST uses restricted constructs, else None."""
    if not source_code.strip():
        return "Please enter some Python code before running."
    if len(source_code) > MAX_CODE_LENGTH:
        return f"Code exceeds the {MAX_CODE_LENGTH}-character playground limit."

    try:
        tree = ast.parse(source_code, mode="exec")
    except SyntaxError as exc:
        line_info = f" (line {exc.lineno})" if exc.lineno else ""
        return f"SyntaxError{line_info}: {exc.msg}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in BLOCKED_MODULES:
                    return (
                        f"Restricted module '{root_mod}' is disabled in the "
                        "learning sandbox for security."
                    )
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root_mod = node.module.split(".")[0]
                if root_mod in BLOCKED_MODULES:
                    return (
                        f"Restricted module '{root_mod}' is disabled in the "
                        "learning sandbox for security."
                    )
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in BLOCKED_CALLS:
                return (
                    f"Built-in '{node.func.id}()' is disabled in the "
                    "learning sandbox for safety."
                )
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") and node.attr.endswith("__"):
                return (
                    f"Dunder attribute access ('{node.attr}') is disabled in the "
                    "learning sandbox."
                )
    return None


def execute_python_code(source_code: str) -> dict[str, Any]:
    """
    Execute safe student Python code in an isolated subprocess and return output metadata.
    Never claims execution succeeded unless the subprocess actually ran.
    """
    validation_error = _validate_python_ast(source_code)
    if validation_error:
        return {
            "ok": False,
            "mode": "live",
            "stdout": "",
            "stderr": validation_error,
            "elapsed_ms": 0,
        }

    start_time = time.perf_counter()
    with tempfile.TemporaryDirectory() as sandbox_dir:
        script_path = os.path.join(sandbox_dir, "student_code.py")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(source_code)

        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-S", script_path],
                cwd=sandbox_dir,
                capture_output=True,
                text=True,
                timeout=EXECUTION_TIMEOUT_SECONDS,
                stdin=subprocess.DEVNULL,
            )
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            stdout = (proc.stdout or "")[:MAX_OUTPUT_CHARS]
            stderr = (proc.stderr or "")[:MAX_OUTPUT_CHARS]
            return {
                "ok": proc.returncode == 0,
                "mode": "live",
                "stdout": stdout,
                "stderr": stderr,
                "elapsed_ms": elapsed_ms,
            }
        except subprocess.TimeoutExpired:
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return {
                "ok": False,
                "mode": "live",
                "stdout": "",
                "stderr": (
                    f"Execution timed out after {EXECUTION_TIMEOUT_SECONDS:.0f} seconds. "
                    "Check for infinite loops."
                ),
                "elapsed_ms": elapsed_ms,
            }
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return {
                "ok": False,
                "mode": "live",
                "stdout": "",
                "stderr": f"Sandbox execution error: {exc}",
                "elapsed_ms": elapsed_ms,
            }
