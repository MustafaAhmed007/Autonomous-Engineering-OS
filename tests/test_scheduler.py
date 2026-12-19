from __future__ import annotations

from pathlib import Path

import pytest

from aeo.cli import main
from aeo.core import AEOError, init_workspace, load_tasks, save_tasks
from aeo.scheduler import build_schedule


def task(task_id: str, status: str = "pending", depends_on: list[str] | None = None):
    return {
        "id": task_id,
        "title": task_id,
        "status": status,
        "depends_on": depends_on or [],
    }


def test_schedule_separates_runnable_and_dependency_blocked_tasks():
    result = build_schedule(
        [
            task("design"),
            task("build", depends_on=["design"]),
            task("release", depends_on=["build"]),
        ]
    )

    assert [item["task_id"] for item in result["runnable"]] == ["design"]
    assert result["blocked"] == [
        {"task_id": "build", "title": "build", "status": "pending", "waiting_for": ["design"]},
        {"task_id": "release", "title": "release", "status": "pending", "waiting_for": ["build"]},
    ]
    assert result["execution_started"] is False


def test_schedule_unblocks_child_after_dependency_completed():
    result = build_schedule([task("design", "completed"), task("build", depends_on=["design"])])

    assert [item["task_id"] for item in result["runnable"]] == ["build"]
    assert result["blocked"] == []


def test_schedule_rejects_unknown_dependencies_and_cycles():
    with pytest.raises(AEOError, match="unknown task"):
        build_schedule([task("build", depends_on=["missing"])])
    with pytest.raises(AEOError, match="cycle"):
        build_schedule([task("a", depends_on=["b"]), task("b", depends_on=["a"])])


def test_schedule_rejects_duplicate_ids_and_invalid_states():
    with pytest.raises(AEOError, match="Duplicate task id"):
        build_schedule([task("same"), task("same")])
    with pytest.raises(AEOError, match="unsupported status"):
        build_schedule([task("bad", "unknown")])


def test_task_ready_cli_reports_without_executing(tmp_path: Path, capsys):
    init_workspace(tmp_path)
    save_tasks(
        tmp_path,
        [
            task("foundation"),
            task("feature", depends_on=["foundation"]),
        ],
    )

    result = main(["--workspace", str(tmp_path), "task", "ready"])

    assert result == 0
    output = capsys.readouterr().out
    assert '"task_id": "foundation"' in output
    assert '"waiting_for": [' in output
    assert '"execution_started": false' in output
    assert [item["status"] for item in load_tasks(tmp_path)] == ["pending", "pending"]


def test_cancelled_task_is_a_supported_terminal_state():
    result = build_schedule([task("cancelled-work", "cancelled")])

    assert result["runnable"] == []
    assert result["blocked"] == []
    assert result["active"] == []
    assert result["completed"] == 0
    assert result["total"] == 1
