"""Versioned persistence for validated AEO specifications."""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aeo.core import AEOError, _read_json, _state_lock, _write_json, load_config, state_path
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
