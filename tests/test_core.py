import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from aeo.core import (
    AEOError,
    add_task,
    init_workspace,
    load_config,
    load_tasks,
    run_task,
    verify_task,
)


def test_init_creates_workspace_with_execution_disabled(tmp_path: Path) -> None:
    state = init_workspace(tmp_path)
    assert state.is_dir()
    assert load_config(tmp_path)["execution"]["enabled"] is False
    assert (state / "tasks.json").read_text(encoding="utf-8") == "[]\n"


def test_init_refuses_to_overwrite_existing_state(tmp_path: Path) -> None:
    init_workspace(tmp_path)
    with pytest.raises(AEOError, match="refusing to overwrite"):
        init_workspace(tmp_path)


def test_task_lifecycle_requires_verification_evidence(tmp_path: Path) -> None:
    init_workspace(tmp_path)
    task = add_task(tmp_path, "Example", "Do a harmless example task")
    assert task["status"] == "pending"
    with pytest.raises(AEOError, match="Only tasks awaiting verification"):
        verify_task(tmp_path, task["id"], "tests passed")


def test_execution_is_disabled_by_default(tmp_path: Path) -> None:
    init_workspace(tmp_path)
    task = add_task(tmp_path, "Example", "Do not execute")
    with pytest.raises(AEOError, match="Execution is disabled"):
        run_task(tmp_path, task["id"], "antigravity", approved=True)


def test_worker_execution_requires_enablement_and_approval(tmp_path: Path) -> None:
    init_workspace(tmp_path)
    task = add_task(tmp_path, "Test worker", "print hello")
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["test"] = {
        "command": sys.executable,
        "args": ["-c", "print('worker-ok')"],
        "enabled": True,
        "timeout_seconds": 10,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(AEOError, match="Interactive approval"):
        run_task(tmp_path, task["id"], "test", approved=False)

    result = run_task(tmp_path, task["id"], "test", approved=True)
    assert result["status"] == "awaiting_verification"
    assert result["return_code"] == 0
    assert "worker-ok" in result["stdout"]
    assert load_tasks(tmp_path)[0]["status"] == "awaiting_verification"

    completed = verify_task(tmp_path, task["id"], "Unit test run returned 0.")
    assert completed["status"] == "completed"


def test_task_rejects_blank_fields(tmp_path: Path) -> None:
    init_workspace(tmp_path)
    with pytest.raises(AEOError, match="must not be empty"):
        add_task(tmp_path, " ", "prompt")



def test_concurrent_task_creation_preserves_every_task(tmp_path: Path) -> None:
    init_workspace(tmp_path)
    with ThreadPoolExecutor(max_workers=8) as pool:
        created = list(
            pool.map(
                lambda index: add_task(tmp_path, f"Task {index}", f"Prompt {index}"),
                range(40),
            )
        )
    stored = load_tasks(tmp_path)
    assert len(created) == 40
    assert len(stored) == 40
    assert len({task["id"] for task in stored}) == 40


def test_worker_run_is_persisted_as_individual_evidence(tmp_path: Path) -> None:
    init_workspace(tmp_path)
    task = add_task(tmp_path, "Evidence test", "print evidence")
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["test"] = {
        "command": sys.executable,
        "args": ["-c", "print('evidence-ok')"],
        "enabled": True,
        "timeout_seconds": 10,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")
    result = run_task(tmp_path, task["id"], "test", approved=True)
    evidence_path = tmp_path / ".aeo" / "runs" / f"{result['run_id']}.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    assert evidence["status"] == "awaiting_verification"
    assert "evidence-ok" in evidence["stdout"]
