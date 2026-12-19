"""Independent, configured command verification with bounded execution."""

from __future__ import annotations

import json
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

from aeo.core import AEOError, load_config, state_path, utc_now, verify_task

MAX_OUTPUT_CHARS = 8_000


def run_verification(
    workspace: Path,
    task_id: str,
    *,
    approved: bool = False,
    timeout_budget_seconds: int | None = None,
    execution_root: Path | None = None,
) -> dict[str, Any]:
    """Run configured argv-only checks in the task worktree when one is supplied."""
    if approved is not True:
        raise AEOError("Explicit interactive approval is required before verification.")
    root = workspace.resolve()
    execution_dir = root
    if execution_root is not None:
        from aeo.worktrees import get_task_worktree

        execution_dir = Path(execution_root).resolve()
        if execution_dir != get_task_worktree(root, task_id):
            raise AEOError("Verification directory must be the registered task worktree.")
    config = load_config(root)
    from aeo.core import get_task

    task = get_task(root, task_id)
    if task.get("status") != "awaiting_verification":
        raise AEOError("Only tasks awaiting verification can be independently checked.")
    checks = config.get("verification", {}).get("commands", [])
    if not isinstance(checks, list) or not checks:
        raise AEOError("No verification.commands are configured in .aeo/config.json.")

    if timeout_budget_seconds is not None and (
        isinstance(timeout_budget_seconds, bool)
        or not isinstance(timeout_budget_seconds, int)
        or timeout_budget_seconds < 1
    ):
        raise AEOError("Verification timeout budget must be a positive integer.")
    verification_deadline = (
        time.monotonic() + timeout_budget_seconds if timeout_budget_seconds is not None else None
    )
    results: list[dict[str, Any]] = []
    for index, check in enumerate(checks):
        if not isinstance(check, dict):
            raise AEOError(f"Verification command {index} must be an object.")
        name = check.get("name")
        command = check.get("command")
        timeout = check.get("timeout_seconds", 300)
        if not isinstance(name, str) or not name.strip():
            raise AEOError(f"Verification command {index} needs a name.")
        if (
            not isinstance(command, list)
            or not command
            or not all(isinstance(part, str) and part for part in command)
        ):
            raise AEOError(f"Verification command {name} must be a non-empty argv string list.")
        if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 3600:
            raise AEOError(f"Verification command {name} timeout must be 1-3600 seconds.")
        if verification_deadline is not None:
            remaining = verification_deadline - __import__("time").monotonic()
            if remaining < 1:
                results.append(
                    {
                        "name": name,
                        "command": command,
                        "return_code": None,
                        "status": "timeout",
                        "stdout": "",
                        "stderr": "Overall verification time budget exhausted.",
                    }
                )
                continue
            timeout = min(timeout, max(1, int(remaining)))
        try:
            completed = subprocess.run(
                command,
                cwd=execution_dir,
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
            results.append(
                {
                    "name": name,
                    "command": command,
                    "return_code": completed.returncode,
                    "status": "passed" if completed.returncode == 0 else "failed",
                    "stdout": (completed.stdout or "")[-MAX_OUTPUT_CHARS:],
                    "stderr": (completed.stderr or "")[-MAX_OUTPUT_CHARS:],
                }
            )
        except subprocess.TimeoutExpired as exc:
            results.append(
                {
                    "name": name,
                    "command": command,
                    "return_code": None,
                    "status": "timeout",
                    "stdout": str(exc.stdout or "")[-MAX_OUTPUT_CHARS:],
                    "stderr": str(exc.stderr or "")[-MAX_OUTPUT_CHARS:],
                }
            )
        except OSError as exc:
            results.append(
                {
                    "name": name,
                    "command": command,
                    "return_code": None,
                    "status": "error",
                    "stdout": "",
                    "stderr": str(exc)[-MAX_OUTPUT_CHARS:],
                }
            )

    passed = all(item["status"] == "passed" for item in results)
    report = {
        "report_id": uuid.uuid4().hex[:12],
        "task_id": task_id,
        "created_at": utc_now(),
        "status": "passed" if passed else "failed",
        "checks": results,
        "task_completed": False,
    }
    report_dir = state_path(root) / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / f"verification-{report['report_id']}.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    report["report_path"] = str(report_path)
    from aeo.audit import record_audit_event

    record_audit_event(
        root,
        "verification.completed",
        {
            "task_id": task_id,
            "report_id": report["report_id"],
            "status": report["status"],
            "check_count": len(results),
        },
    )
    if passed:
        evidence = (
            f"Independent command verification passed. Report: {report_path.relative_to(root)}"
        )
        verify_task(root, task_id, evidence)
        report["task_completed"] = True
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
