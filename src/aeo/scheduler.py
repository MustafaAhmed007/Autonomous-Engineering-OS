"""Deterministic, read-only dependency scheduler for AEO task ledgers."""

from __future__ import annotations

from collections import deque
from typing import Any

from aeo.core import AEOError

TASK_STATES = {
    "pending",
    "running",
    "awaiting_verification",
    "completed",
    "failed",
    "interrupted",
    "cancelled",
}


def build_schedule(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """Classify runnable and blocked tasks without launching workers or mutating state."""
    if not isinstance(tasks, list):
        raise AEOError("Task ledger must be a list.")
    by_id: dict[str, dict[str, Any]] = {}
    for task in tasks:
        if not isinstance(task, dict):
            raise AEOError("Task ledger contains a non-object entry.")
        task_id = task.get("id")
        if not isinstance(task_id, str) or not task_id:
            raise AEOError("Every task must have a non-empty string id.")
        if task_id in by_id:
            raise AEOError(f"Duplicate task id: {task_id}")
        status = task.get("status")
        if status not in TASK_STATES:
            raise AEOError(f"Task {task_id} has an unsupported status: {status}")
        dependencies = task.get("depends_on", [])
        if not isinstance(dependencies, list) or not all(
            isinstance(item, str) and item for item in dependencies
        ):
            raise AEOError(f"Task {task_id} has invalid dependency metadata.")
        if len(dependencies) != len(set(dependencies)):
            raise AEOError(f"Task {task_id} contains duplicate dependencies.")
        if task_id in dependencies:
            raise AEOError(f"Task {task_id} cannot depend on itself.")
        by_id[task_id] = task

    indegree = {task_id: 0 for task_id in by_id}
    dependents = {task_id: [] for task_id in by_id}
    for task_id, task in by_id.items():
        for dependency in task.get("depends_on", []):
            if dependency not in by_id:
                raise AEOError(f"Task {task_id} depends on unknown task: {dependency}")
            indegree[task_id] += 1
            dependents[dependency].append(task_id)

    ready_queue = deque(task_id for task_id, degree in indegree.items() if degree == 0)
    visited = 0
    while ready_queue:
        current = ready_queue.popleft()
        visited += 1
        for child in dependents[current]:
            indegree[child] -= 1
            if indegree[child] == 0:
                ready_queue.append(child)
    if visited != len(by_id):
        cyclic = sorted(task_id for task_id, degree in indegree.items() if degree)
        raise AEOError(f"Task dependency cycle detected involving: {cyclic}")

    runnable: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    for task in tasks:
        if task["status"] not in {"pending", "failed"}:
            continue
        incomplete = [
            dependency
            for dependency in task.get("depends_on", [])
            if by_id[dependency].get("status") != "completed"
        ]
        item = {"task_id": task["id"], "title": task.get("title", ""), "status": task["status"]}
        if incomplete:
            blocked.append({**item, "waiting_for": incomplete})
        else:
            runnable.append(item)

    return {
        "runnable": runnable,
        "blocked": blocked,
        "active": [
            {"task_id": task["id"], "status": task["status"]}
            for task in tasks
            if task["status"] in {"running", "awaiting_verification"}
        ],
        "completed": sum(task["status"] == "completed" for task in tasks),
        "total": len(tasks),
        "execution_started": False,
    }
