"""Tests for versioned specification persistence and CLI planning."""

import json
from pathlib import Path

import pytest

from aeo.cli import main
from aeo.audit import list_audit_events\nfrom aeo.core import AEOError, init_workspace, load_tasks
from aeo.specifications import (
    build_plan,
    list_specifications,
    load_specification,
    materialize_specification_tasks,
    save_specification,
)


def sample_payload():
    return {
        "id": "spec-demo",
        "title": "Demo delivery",
        "objective": "Deliver a tested feature",
        "constraints": ["No production changes"],
        "acceptance_criteria": [
            {"id": "AC-1", "description": "Tests pass", "verification": "pytest exits zero"}
        ],
        "tasks": [
            {
                "id": "T-2",
                "title": "Implement",
                "description": "Implement the feature",
                "depends_on": ["T-1"],
                "acceptance_criteria": ["AC-1"],
            },
            {"id": "T-1", "title": "Design", "description": "Write the design"},
        ],
    }


def test_specification_round_trip_and_deterministic_plan(tmp_path: Path):
    init_workspace(tmp_path)
    original_tasks = load_tasks(tmp_path)
    saved = save_specification(tmp_path, sample_payload())

    loaded = load_specification(tmp_path, saved.id)
    plan = build_plan(tmp_path, saved.id)

    assert loaded == saved
    assert [item["task_id"] for item in plan["task_order"]] == ["T-1", "T-2"]
    assert plan["execution_started"] is False
    assert load_tasks(tmp_path) == original_tasks
    assert list_specifications(tmp_path)[0]["id"] == "spec-demo"
    assert list_audit_events(tmp_path)[-1]["event_type"] == "specification.saved"


def test_duplicate_specification_is_rejected_without_overwrite(tmp_path: Path):
    init_workspace(tmp_path)
    save_specification(tmp_path, sample_payload())
    changed = sample_payload()
    changed["title"] = "Changed title"

    with pytest.raises(AEOError, match="already exists"):
        save_specification(tmp_path, changed)
    assert load_specification(tmp_path, "spec-demo").title == "Demo delivery"


@pytest.mark.parametrize("spec_id", ["../escape", "..", ".hidden", "bad/id", ""])
def test_unsafe_specification_ids_are_rejected(tmp_path: Path, spec_id: str):
    init_workspace(tmp_path)
    payload = sample_payload()
    payload["id"] = spec_id

    with pytest.raises(AEOError, match="Specification id"):
        save_specification(tmp_path, payload)


def test_unknown_specification_and_schema_version_are_rejected(tmp_path: Path):
    init_workspace(tmp_path)
    with pytest.raises(AEOError, match="not found"):
        load_specification(tmp_path, "missing")

    save_specification(tmp_path, sample_payload())
    record_path = tmp_path / ".aeo" / "specifications" / "spec-demo.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["schema_version"] = 99
    record_path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(AEOError, match="Unsupported specification schema"):
        load_specification(tmp_path, "spec-demo")


def test_cli_spec_add_list_show_and_plan(tmp_path: Path, capsys):
    init_workspace(tmp_path)
    source = tmp_path / "input-spec.json"
    source.write_text(json.dumps(sample_payload()), encoding="utf-8")

    assert main(["--workspace", str(tmp_path), "spec", "add", str(source)]) == 0
    added = json.loads(capsys.readouterr().out)
    assert added["id"] == "spec-demo"

    assert main(["--workspace", str(tmp_path), "spec", "list"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert [item["id"] for item in listed] == ["spec-demo"]

    assert main(["--workspace", str(tmp_path), "spec", "show", "spec-demo"]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["objective"] == "Deliver a tested feature"

    assert main(["--workspace", str(tmp_path), "spec", "plan", "spec-demo"]) == 0
    planned = json.loads(capsys.readouterr().out)
    assert [item["task_id"] for item in planned["task_order"]] == ["T-1", "T-2"]
    assert planned["execution_started"] is False


def test_cli_accepts_utf8_bom_specification_file(tmp_path: Path, capsys):
    init_workspace(tmp_path)
    source = tmp_path / "input-spec-bom.json"
    source.write_text("\ufeff" + json.dumps(sample_payload()), encoding="utf-8")

    assert main(["--workspace", str(tmp_path), "spec", "add", str(source)]) == 0
    added = json.loads(capsys.readouterr().out)
    assert added["id"] == "spec-demo"


def test_cli_rejects_invalid_json_file(tmp_path: Path, capsys):
    init_workspace(tmp_path)
    source = tmp_path / "broken.json"
    source.write_text("{not json", encoding="utf-8")

    assert main(["--workspace", str(tmp_path), "spec", "add", str(source)]) == 2
    assert "not valid JSON" in capsys.readouterr().err


def test_materialize_specification_tasks_preserves_traceability_and_dependencies(
    tmp_path: Path,
):
    init_workspace(tmp_path)
    save_specification(tmp_path, sample_payload())

    result = materialize_specification_tasks(tmp_path, "spec-demo")
    tasks = load_tasks(tmp_path)
    by_spec_task = {task["specification_task_id"]: task for task in tasks}

    assert result["created"] is True
    assert result["execution_started"] is False
    assert [item["specification_task_id"] for item in result["tasks"]] == ["T-1", "T-2"]
    assert len(tasks) == 2
    assert by_spec_task["T-1"]["specification_id"] == "spec-demo"
    assert by_spec_task["T-2"]["depends_on"] == [by_spec_task["T-1"]["id"]]
    assert by_spec_task["T-2"]["acceptance_criteria"] == ["AC-1"]
    assert "pytest exits zero" in by_spec_task["T-2"]["prompt"]


def test_materialize_specification_tasks_is_idempotent(tmp_path: Path):
    init_workspace(tmp_path)
    save_specification(tmp_path, sample_payload())

    first = materialize_specification_tasks(tmp_path, "spec-demo")
    second = materialize_specification_tasks(tmp_path, "spec-demo")

    assert first["created"] is True
    assert second["created"] is False
    assert [item["task_id"] for item in first["tasks"]] == [
        item["task_id"] for item in second["tasks"]
    ]
    assert len(load_tasks(tmp_path)) == 2


def test_materialize_rejects_partial_existing_graph_without_mutation(tmp_path: Path):
    init_workspace(tmp_path)
    save_specification(tmp_path, sample_payload())
    materialize_specification_tasks(tmp_path, "spec-demo")
    tasks = load_tasks(tmp_path)
    save_tasks_path = tmp_path / ".aeo" / "tasks.json"
    tasks.pop()
    save_tasks_path.write_text(json.dumps(tasks), encoding="utf-8")

    with pytest.raises(AEOError, match="incomplete or inconsistent"):
        materialize_specification_tasks(tmp_path, "spec-demo")
    assert len(load_tasks(tmp_path)) == 1


def test_cli_spec_enqueue_adds_pending_tasks_without_execution(tmp_path: Path, capsys):
    init_workspace(tmp_path)
    save_specification(tmp_path, sample_payload())

    assert main(["--workspace", str(tmp_path), "spec", "enqueue", "spec-demo"]) == 0
    result = json.loads(capsys.readouterr().out)

    assert result["created"] is True
    assert result["execution_started"] is False
    assert len(load_tasks(tmp_path)) == 2
    assert all(task["status"] == "pending" for task in load_tasks(tmp_path))


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("depends_on", ["tampered-dependency"]),
        ("acceptance_criteria", ["tampered-criterion"]),
    ],
)
def test_materialize_rejects_existing_graph_with_tampered_links(
    tmp_path: Path, field: str, replacement: list[str]
):
    init_workspace(tmp_path)
    save_specification(tmp_path, sample_payload())
    materialize_specification_tasks(tmp_path, "spec-demo")

    ledger_path = tmp_path / ".aeo" / "tasks.json"
    tasks = json.loads(ledger_path.read_text(encoding="utf-8"))
    target = next(item for item in tasks if item["specification_task_id"] == "T-2")
    target[field] = replacement
    ledger_path.write_text(json.dumps(tasks), encoding="utf-8")

    with pytest.raises(AEOError, match="incomplete or inconsistent"):
        materialize_specification_tasks(tmp_path, "spec-demo")
