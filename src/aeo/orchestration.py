"""Bounded, explicitly approved worker -> verifier -> repair orchestration."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from aeo.audit import record_audit_event
from aeo.core import AEOError, get_task, reject_task_verification, run_task
from aeo.planning import RetryPolicy
from aeo.verification import run_verification


def execute_task(
    workspace: Path,
    task_id: str,
    worker_name: str,
    *,
    policy: RetryPolicy | None = None,
    approved: bool = False,
) -> dict[str, Any]:
    """Execute and independently verify a task with a bounded, pre-approved repair budget.

    One explicit approval covers the complete, disclosed bounded sequence. Each worker
    invocation still passes through run_task's execution-enabled and per-run approval gates.
    Verification commands still run with the current OS user's permissions.
    """
    if approved is not True:
        raise AEOError("Explicit approval is required for the complete bounded execution.")
    retry_policy = policy or RetryPolicy()
    root = workspace.resolve()
    task = get_task(root, task_id)
    if task.get("status") not in {"pending", "failed"}:
        raise AEOError(f"Task cannot be orchestrated from status: {task.get('status')}")

    from aeo.worktrees import ensure_task_worktree

    execution_root = ensure_task_worktree(root, task_id, worker_name, approved=True)
    started = time.monotonic()
    deadline = started + retry_policy.max_elapsed_seconds
    original_prompt = task["prompt"]
    feedback = ""
    attempts: list[dict[str, Any]] = []
    record_audit_event(
        root,
        "orchestration.started",
        {
            "task_id": task_id,
            "worker": worker_name,
            "max_attempts": retry_policy.max_attempts,
            "max_elapsed_seconds": retry_policy.max_elapsed_seconds,
        },
    )

    for attempt_number in range(1, retry_policy.max_attempts + 1):
        remaining = deadline - time.monotonic()
        if remaining < 1:
            break
        prompt = original_prompt
        if feedback:
            prompt += (
                "\n\nAEO VERIFICATION FEEDBACK — repair only these reported failures, "
                "preserve unrelated work, and do not claim success without evidence:\n" + feedback
            )
        worker_result = run_task(
            root,
            task_id,
            worker_name,
            approved=True,
            prompt_override=prompt,
            timeout_override=max(1, int(remaining)),
            execution_root=execution_root,
        )
        attempt: dict[str, Any] = {
            "attempt": attempt_number,
            "worker_status": worker_result["status"],
            "worker_return_code": worker_result.get("return_code"),
            "verification": None,
        }
        attempts.append(attempt)

        if worker_result["status"] == "cancelled":
            outcome = {
                "status": "cancelled",
                "task_id": task_id,
                "attempts": attempts,
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "worktree_path": str(execution_root),
            }
            record_audit_event(
                root,
                "orchestration.cancelled",
                {"task_id": task_id, "attempt_count": len(attempts)},
            )
            return outcome

        if worker_result["status"] != "awaiting_verification":
            feedback = (
                "The previous worker process did not complete successfully "
                f"(return code: {worker_result.get('return_code')}). Inspect the workspace "
                "state and correct the cause before returning."
            )
            continue

        remaining = deadline - time.monotonic()
        if remaining < 1:
            attempt["verification"] = {"status": "not_started", "reason": "time budget exhausted"}
            break
        report = run_verification(
            root,
            task_id,
            approved=True,
            timeout_budget_seconds=max(1, int(remaining)),
            execution_root=execution_root,
        )
        attempt["verification"] = {
            "report_id": report["report_id"],
            "status": report["status"],
            "check_count": len(report["checks"]),
        }
        if report["status"] == "passed":
            result = {
                "status": "completed",
                "task_id": task_id,
                "attempts": attempts,
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "worktree_path": str(execution_root),
            }
            record_audit_event(
                root,
                "orchestration.completed",
                {"task_id": task_id, "attempt_count": len(attempts)},
            )
            return result

        failed_checks = [
            f"{check['name']}: {check['status']} (return code: {check.get('return_code')})"
            for check in report["checks"]
            if check["status"] != "passed"
        ]
        feedback = "Independent verification failed:\n- " + "\n- ".join(failed_checks)
        reject_task_verification(
            root,
            task_id,
            report["report_id"],
            "; ".join(failed_checks) or "Independent verification failed.",
        )

    final_status = get_task(root, task_id)["status"]
    outcome = {
        "status": "budget_exhausted" if time.monotonic() >= deadline else final_status,
        "task_id": task_id,
        "attempts": attempts,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "max_attempts": retry_policy.max_attempts,
        "max_elapsed_seconds": retry_policy.max_elapsed_seconds,
        "worktree_path": str(execution_root),
    }
    record_audit_event(
        root,
        "orchestration.stopped",
        {
            "task_id": task_id,
            "status": outcome["status"],
            "attempt_count": len(attempts),
        },
    )
    return outcome
