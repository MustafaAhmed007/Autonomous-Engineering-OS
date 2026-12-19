"""Versioned persistence for validated AEO specifications."""

from __future__ import annotations

import re
import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aeo.core import (
    AEOError,
    _read_json,
    _state_lock,
    _write_json,
    load_config,
    load_tasks,
    save_tasks,
    state_path,
    utc_now,
)
from aeo.planning import PlanningError, Specification, ingest_specification, topological_order

SPEC_SCHEMA_VERSION = 1
_SPEC_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _spec_path(workspace: Path, spec_id: str) -> Path:
    if not isinstance(spec_id, str) or not _SPEC_ID.fullmatch(spec_id):
        raise AEOError(
            "Specification id must be 1-64 characters: letters, numbers, dot, "
            "underscore or hyphen; it must start with a letter or number."
        )
    if spec_id in {".", ".."}:
        raise AEOError("Invalid specification id.")
    return state_path(workspace) / "specifications" / f"{spec_id}.json"


def _to_payload(spec: Specification) -> dict[str, Any]:
    return {
        "id": spec.id,
        "title": spec.title,
        "objective": spec.objective,
        "constraints": list(spec.constraints),
        "acceptance_criteria": [asdict(item) for item in spec.acceptance_criteria],
        "tasks": [
            {
                **asdict(item),
                "depends_on": list(item.depends_on),
                "acceptance_criteria": list(item.acceptance_criteria),
            }
            for item in spec.tasks
        ],
        "metadata": spec.metadata,
    }


def save_specification(workspace: Path, payload: dict[str, Any]) -> Specification:
    """Validate and persist a specification without modifying the task ledger."""
    try:
        load_config(workspace)
    except AEOError:
        raise
    if isinstance(payload, dict) and isinstance(payload.get("id"), str):
        _spec_path(workspace, payload["id"])
    try:
        spec = ingest_specification(payload)
    except PlanningError as exc:
        raise AEOError(f"Invalid specification: {exc}") from exc
    path = _spec_path(workspace, spec.id)
    with _state_lock(workspace.resolve()):
        if path.exists():
            raise AEOError(f"Specification already exists: {spec.id}")
        record = {
            "schema_version": SPEC_SCHEMA_VERSION,
            "created_at": datetime.now(UTC).isoformat(),
            "specification": _to_payload(spec),
        }
        _write_json(path, record)
    from aeo.audit import record_audit_event

    record_audit_event(
        workspace,
        "specification.saved",
        {"specification_id": spec.id, "task_count": len(spec.tasks)},
    )
    return spec


def load_specification(workspace: Path, spec_id: str) -> Specification:
    """Load and revalidate a persisted specification."""
    load_config(workspace)
    path = _spec_path(workspace, spec_id)
    record = _read_json(path, None)
    if not isinstance(record, dict):
        raise AEOError(f"Specification not found: {spec_id}")
    if record.get("schema_version") != SPEC_SCHEMA_VERSION:
        raise AEOError(f"Unsupported specification schema version: {record.get('schema_version')}")
    payload = record.get("specification")
    if not isinstance(payload, dict) or payload.get("id") != spec_id:
        raise AEOError(f"Specification record is invalid or mismatched: {spec_id}")
    try:
        return ingest_specification(payload)
    except ValueError as exc:
        raise AEOError(f"Stored specification failed validation: {exc}") from exc


def list_specifications(workspace: Path) -> list[dict[str, str]]:
    """Return stable metadata for stored specifications."""
    directory = state_path(workspace) / "specifications"
    load_config(workspace)
    if not directory.exists():
        return []
    results: list[dict[str, str]] = []
    for path in sorted(directory.glob("*.json")):
        record = _read_json(path, None)
        if not isinstance(record, dict) or record.get("schema_version") != SPEC_SCHEMA_VERSION:
            raise AEOError(f"Invalid specification record: {path.name}")
        payload = record.get("specification")
        if not isinstance(payload, dict):
            raise AEOError(f"Invalid specification payload: {path.name}")
        try:
            spec = ingest_specification(payload)
        except PlanningError as exc:
            raise AEOError(f"Stored specification failed validation: {exc}") from exc
        results.append(
            {
                "id": spec.id,
                "title": spec.title,
                "created_at": str(record.get("created_at", "")),
            }
        )
    return results


def build_plan(workspace: Path, spec_id: str) -> dict[str, Any]:
    """Return a deterministic, read-only execution plan for a stored specification."""
    spec = load_specification(workspace, spec_id)
    task_by_id = {task.id: task for task in spec.tasks}
    order = topological_order(spec)
    return {
        "specification_id": spec.id,
        "title": spec.title,
        "objective": spec.objective,
        "task_order": [
            {
                "position": index,
                "task_id": task_id,
                "title": task_by_id[task_id].title,
                "depends_on": list(task_by_id[task_id].depends_on),
                "acceptance_criteria": list(task_by_id[task_id].acceptance_criteria),
            }
            for index, task_id in enumerate(order, start=1)
        ],
        "execution_started": False,
        "note": "Planning only. No worker was launched and no project files were changed.",
    }


def materialize_specification_tasks(workspace: Path, spec_id: str) -> dict[str, Any]:
    """Create traceable pending ledger tasks for a specification; never execute them."""
    spec = load_specification(workspace, spec_id)
    task_by_id = {task.id: task for task in spec.tasks}
    criteria_by_id = {item.id: item for item in spec.acceptance_criteria}
    order = topological_order(spec)

    with _state_lock(workspace.resolve()):
        tasks = load_tasks(workspace)
        existing = [task for task in tasks if task.get("specification_id") == spec.id]
        expected_ids = set(task_by_id)
        if existing:
            existing_by_spec_id = {task.get("specification_task_id"): task for task in existing}
            if (
                len(existing_by_spec_id) != len(existing)
                or set(existing_by_spec_id) != expected_ids
            ):
                raise AEOError(
                    f"Specification task materialization is incomplete or inconsistent: {spec.id}"
                )
            existing_task_ids = {task.get("id") for task in tasks}
            for specification_task_id in order:
                item = task_by_id[specification_task_id]
                stored = existing_by_spec_id[specification_task_id]
                if (
                    not isinstance(stored.get("id"), str)
                    or stored["id"] not in existing_task_ids
                    or stored.get("title") != item.title
                    or stored.get("depends_on")
                    != [existing_by_spec_id[dependency]["id"] for dependency in item.depends_on]
                    or stored.get("acceptance_criteria") != list(item.acceptance_criteria)
                ):
                    raise AEOError(
                        "Specification task materialization is incomplete or inconsistent: "
                        f"{spec.id}/{specification_task_id}"
                    )
            return {
                "specification_id": spec.id,
                "created": False,
                "tasks": [
                    {
                        "specification_task_id": key,
                        "task_id": existing_by_spec_id[key]["id"],
                        "status": existing_by_spec_id[key].get("status", "unknown"),
                    }
                    for key in order
                ],
                "execution_started": False,
            }

        occupied_ids = {task.get("id") for task in tasks}
        task_ids: dict[str, str] = {}
        for task_id in order:
            generated_id = uuid.uuid4().hex[:10]
            while generated_id in occupied_ids:
                generated_id = uuid.uuid4().hex[:10]
            task_ids[task_id] = generated_id
            occupied_ids.add(generated_id)
        now = utc_now()
        created: list[dict[str, Any]] = []
        for specification_task_id in order:
            item = task_by_id[specification_task_id]
            linked_criteria = [
                criteria_by_id[criterion_id] for criterion_id in item.acceptance_criteria
            ]
            prompt_lines = [
                f"Specification: {spec.title} ({spec.id})",
                f"Objective: {spec.objective}",
                f"Task: {item.title}",
                f"Description: {item.description}",
                "",
                "Constraints:",
                *(f"- {constraint}" for constraint in spec.constraints),
                "",
                "Acceptance criteria:",
                *(
                    f"- [{criterion.id}] {criterion.description} "
                    f"(verification: {criterion.verification})"
                    for criterion in linked_criteria
                ),
                "",
                "Do not claim completion without independently reviewable evidence.",
            ]
            created.append(
                {
                    "id": task_ids[specification_task_id],
                    "title": item.title,
                    "prompt": "\n".join(prompt_lines),
                    "status": "pending",
                    "created_at": now,
                    "updated_at": now,
                    "runs": [],
                    "verification_evidence": None,
                    "specification_id": spec.id,
                    "specification_task_id": specification_task_id,
                    "depends_on": [task_ids[dependency] for dependency in item.depends_on],
                    "acceptance_criteria": list(item.acceptance_criteria),
                }
            )
        tasks.extend(created)
        save_tasks(workspace, tasks)

    from aeo.audit import record_audit_event

    record_audit_event(
        workspace,
        "specification.tasks.enqueued",
        {"specification_id": spec.id, "task_count": len(created)},
    )
    return {
        "specification_id": spec.id,
        "created": True,
        "tasks": [
            {
                "specification_task_id": item["specification_task_id"],
                "task_id": item["id"],
                "status": item["status"],
            }
            for item in created
        ],
        "execution_started": False,
        "note": "Tasks added to the ledger. No worker launched; no project files changed.",
    }
