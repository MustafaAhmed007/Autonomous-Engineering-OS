import json
import sys
from pathlib import Path

import pytest

from aeo.core import AEOError, add_task, init_workspace, load_tasks
from aeo.orchestration import execute_task
from aeo.planning import RetryPolicy


def configure_worker_and_verifier(workspace: Path, verifier: list[str]) -> str:
    task = add_task(workspace, "Orchestration target", "Implement the requested change.")
    config_path = workspace / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["test"] = {
        "command": sys.executable,
        "args": ["-c", "print('worker-ok')"],
        "enabled": True,
        "timeout_seconds": 10,
    }
    config["verification"] = {
        "commands": [{"name": "independent", "command": verifier, "timeout_seconds": 5}]
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return task["id"]


def test_execute_task_completes_only_after_independent_verification(tmp_path: Path):
    init_workspace(tmp_path)
    task_id = configure_worker_and_verifier(
        tmp_path, [sys.executable, "-c", "print('verified')"]
    )

    result = execute_task(tmp_path, task_id, "test", approved=True)

    assert result["status"] == "completed"
    assert len(result["attempts"]) == 1
    assert result["attempts"][0]["verification"]["status"] == "passed"
    assert load_tasks(tmp_path)[0]["status"] == "completed"


def test_execute_task_retries_failed_verification_within_attempt_budget(tmp_path: Path):
    init_workspace(tmp_path)
    counter = str(tmp_path / "verification-count.txt")
    script = (
        "from pathlib import Path; "
        f"p=Path({json.dumps(counter)}); "
        "n=int(p.read_text()) if p.exists() else 0; "
        "p.write_text(str(n+1)); "
        "raise SystemExit(0 if n else 9)"
    )
    task_id = configure_worker_and_verifier(tmp_path, [sys.executable, "-c", script])

    result = execute_task(
        tmp_path,
        task_id,
        "test",
        policy=RetryPolicy(max_attempts=2, max_elapsed_seconds=30),
        approved=True,
    )

    assert result["status"] == "completed"
    assert len(result["attempts"]) == 2
    assert [item["verification"]["status"] for item in result["attempts"]] == [
        "failed",
        "passed",
    ]
    assert len(load_tasks(tmp_path)[0]["runs"]) == 2
    assert load_tasks(tmp_path)[0]["status"] == "completed"


def test_execute_task_stops_at_attempt_budget(tmp_path: Path):
    init_workspace(tmp_path)
    task_id = configure_worker_and_verifier(
        tmp_path, [sys.executable, "-c", "raise SystemExit(7)"]
    )

    result = execute_task(
        tmp_path,
        task_id,
        "test",
        policy=RetryPolicy(max_attempts=2, max_elapsed_seconds=30),
        approved=True,
    )

    assert result["status"] == "failed"
    assert len(result["attempts"]) == 2
    assert load_tasks(tmp_path)[0]["status"] == "failed"


def test_execute_task_requires_explicit_approval(tmp_path: Path):
    init_workspace(tmp_path)
    task_id = configure_worker_and_verifier(
        tmp_path, [sys.executable, "-c", "print('ok')"]
    )

    with pytest.raises(AEOError, match="Explicit approval"):
        execute_task(tmp_path, task_id, "test", approved=False)

    assert load_tasks(tmp_path)[0]["status"] == "pending"
