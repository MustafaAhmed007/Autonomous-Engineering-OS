"""Tests for versioned specification persistence and CLI planning."""

import json
from pathlib import Path

import pytest

from aeo.cli import main
from aeo.core import AEOError, init_workspace, load_tasks
from aeo.specifications import (
    build_plan,
    list_specifications,
    load_specification,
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


def test_cli_rejects_invalid_json_file(tmp_path: Path, capsys):
    init_workspace(tmp_path)
    source = tmp_path / "broken.json"
    source.write_text("{not json", encoding="utf-8")

    assert main(["--workspace", str(tmp_path), "spec", "add", str(source)]) == 2
    assert "not valid JSON" in capsys.readouterr().err
