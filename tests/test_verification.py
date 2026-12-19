from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from aeo.core import AEOError, add_task, init_workspace, load_tasks, save_tasks
from aeo.verification import run_verification


def configure_check(workspace: Path, command: list[str]) -> None:
    config_path = workspace / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["verification"] = {
        "commands": [{"name": "smoke", "command": command, "timeout_seconds": 10}]
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")


def awaiting_task(workspace: Path) -> str:
    task = add_task(workspace, "Verification target", "No worker needed in this test.")
    tasks = load_tasks(workspace)
    tasks[0]["status"] = "awaiting_verification"
    save_tasks(workspace, tasks)
    return task["id"]


def test_verification_pass_records_report_and_completes_task(tmp_path: Path):
    init_workspace(tmp_path)
    task_id = awaiting_task(tmp_path)
    configure_check(tmp_path, [sys.executable, "-c", "print('independent-check-ok')"])

    report = run_verification(tmp_path, task_id, approved=True)

    assert report["status"] == "passed"
    assert report["task_completed"] is True
    assert Path(report["report_path"]).exists()
    assert load_tasks(tmp_path)[0]["status"] == "completed"


def test_verification_failure_does_not_complete_task(tmp_path: Path):
    init_workspace(tmp_path)
    task_id = awaiting_task(tmp_path)
    configure_check(tmp_path, [sys.executable, "-c", "raise SystemExit(7)"])

    report = run_verification(tmp_path, task_id, approved=True)

    assert report["status"] == "failed"
    assert report["task_completed"] is False
    assert load_tasks(tmp_path)[0]["status"] == "awaiting_verification"


def test_verification_requires_approval_and_configuration(tmp_path: Path):
    init_workspace(tmp_path)
    task_id = awaiting_task(tmp_path)

    with pytest.raises(AEOError, match="approval"):
        run_verification(tmp_path, task_id)
    with pytest.raises(AEOError, match="No verification.commands"):
        run_verification(tmp_path, task_id, approved=True)
