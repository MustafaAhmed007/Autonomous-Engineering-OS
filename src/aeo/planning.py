"""Specification intake and deterministic task-graph primitives for AEO."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any


class PlanningError(ValueError):
    """Raised when a specification or task graph is invalid."""


@dataclass(frozen=True)
class AcceptanceCriterion:
    id: str
    description: str
    verification: str


@dataclass(frozen=True)
class TaskSpec:
    id: str
    title: str
    description: str
    depends_on: tuple[str, ...] = ()
    acceptance_criteria: tuple[str, ...] = ()


@dataclass(frozen=True)
class Specification:
    id: str
    title: str
    objective: str
    constraints: tuple[str, ...]
    acceptance_criteria: tuple[AcceptanceCriterion, ...]
    tasks: tuple[TaskSpec, ...]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 1
    max_elapsed_seconds: int = 1800

    def __post_init__(self) -> None:
        if self.max_attempts < 1 or self.max_attempts > 5:
            raise PlanningError("max_attempts must be between 1 and 5.")
        if self.max_elapsed_seconds < 1 or self.max_elapsed_seconds > 86400:
            raise PlanningError("max_elapsed_seconds must be between 1 and 86400.")


def _required_text(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PlanningError(f"{field_name} must be a non-empty string.")
    return value.strip()


def ingest_specification(payload: dict[str, Any]) -> Specification:
    """Validate a plain mapping into a traceable, immutable specification."""
    if not isinstance(payload, dict):
        raise PlanningError("Specification payload must be an object.")

    spec_id = _required_text(payload.get("id"), "id")
    title = _required_text(payload.get("title"), "title")
    objective = _required_text(payload.get("objective"), "objective")

    constraints_raw = payload.get("constraints", [])
    criteria_raw = payload.get("acceptance_criteria", [])
    tasks_raw = payload.get("tasks", [])
    if not isinstance(constraints_raw, list) or not all(
        isinstance(item, str) and item.strip() for item in constraints_raw
    ):
        raise PlanningError("constraints must be a list of non-empty strings.")
    if not isinstance(criteria_raw, list) or not criteria_raw:
        raise PlanningError("At least one acceptance criterion is required.")
    if not isinstance(tasks_raw, list) or not tasks_raw:
        raise PlanningError("At least one task is required.")

    criteria: list[AcceptanceCriterion] = []
    criterion_ids: set[str] = set()
    for item in criteria_raw:
        if not isinstance(item, dict):
            raise PlanningError("Each acceptance criterion must be an object.")
        criterion = AcceptanceCriterion(
            id=_required_text(item.get("id"), "acceptance_criteria.id"),
            description=_required_text(
                item.get("description"), "acceptance_criteria.description"
            ),
            verification=_required_text(
                item.get("verification"), "acceptance_criteria.verification"
            ),
        )
        if criterion.id in criterion_ids:
            raise PlanningError(f"Duplicate acceptance criterion id: {criterion.id}")
        criterion_ids.add(criterion.id)
        criteria.append(criterion)

    tasks: list[TaskSpec] = []
    task_ids: set[str] = set()
    for item in tasks_raw:
        if not isinstance(item, dict):
            raise PlanningError("Each task must be an object.")
        dependencies = item.get("depends_on", [])
        task_criteria = item.get("acceptance_criteria", [])
        if not isinstance(dependencies, list) or not isinstance(task_criteria, list):
            task_id = item.get("id", "(unknown)")
            raise PlanningError(
                f"Task {task_id} has invalid dependency or criteria lists."
            )
        task = TaskSpec(
            id=_required_text(item.get("id"), "tasks.id"),
            title=_required_text(item.get("title"), "tasks.title"),
            description=_required_text(item.get("description"), "tasks.description"),
            depends_on=tuple(dependencies),
            acceptance_criteria=tuple(task_criteria),
        )
        if task.id in task_ids:
            raise PlanningError(f"Duplicate task id: {task.id}")
        if not all(isinstance(dep, str) and dep for dep in task.depends_on):
            raise PlanningError(f"Task {task.id} has invalid dependencies.")
        if not all(isinstance(cid, str) for cid in task.acceptance_criteria):
            raise PlanningError(f"Task {task.id} has invalid acceptance criterion references.")
        task_ids.add(task.id)
        tasks.append(task)

    for task in tasks:
        unknown = set(task.depends_on) - task_ids
        if unknown:
            raise PlanningError(f"Task {task.id} depends on unknown task(s): {sorted(unknown)}")
        unknown_criteria = set(task.acceptance_criteria) - criterion_ids
        if unknown_criteria:
            raise PlanningError(
                f"Task {task.id} references unknown acceptance criterion(s): "
                f"{sorted(unknown_criteria)}"
            )
        if task.id in task.depends_on:
            raise PlanningError(f"Task {task.id} cannot depend on itself.")

    metadata = payload.get("metadata", {})
    if not isinstance(metadata, dict):
        raise PlanningError("metadata must be an object.")
    spec = Specification(
        id=spec_id,
        title=title,
        objective=objective,
        constraints=tuple(item.strip() for item in constraints_raw),
        acceptance_criteria=tuple(criteria),
        tasks=tuple(tasks),
        metadata=metadata,
    )
    topological_order(spec)
    return spec


def topological_order(spec: Specification) -> tuple[str, ...]:
    """Return a deterministic dependency-first order or reject cycles."""
    task_by_id = {task.id: task for task in spec.tasks}
    indegree = {task_id: 0 for task_id in task_by_id}
    dependents: dict[str, list[str]] = {task_id: [] for task_id in task_by_id}

    for task in spec.tasks:
        for dependency in task.depends_on:
            if dependency not in task_by_id:
                raise PlanningError(f"Task {task.id} depends on unknown task: {dependency}")
            indegree[task.id] += 1
            dependents[dependency].append(task.id)

    ready = deque(sorted(task_id for task_id, degree in indegree.items() if degree == 0))
    ordered: list[str] = []
    while ready:
        current = ready.popleft()
        ordered.append(current)
        for child in sorted(dependents[current]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)

    if len(ordered) != len(task_by_id):
        cyclic = sorted(task_id for task_id, degree in indegree.items() if degree > 0)
        raise PlanningError(f"Task dependency cycle detected involving: {cyclic}")
    return tuple(ordered)
