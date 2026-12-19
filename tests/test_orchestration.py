import json
import subprocess
import sys
from pathlib import Path

import pytest

from aeo.core import AEOError, add_task, init_workspace, load_tasks, save_tasks
from aeo.orchestration import execute_task
from aeo.planning import RetryPolicy


def init_git_workspace(workspace: Path) -> None:
    (workspace / ".gitignore").write_text(".aeo/\n", encoding="utf-8")
    (workspace / "README.md").write_text("fixture\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=workspace, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "AEO Tests"], cwd=workspace, check=True)
    subprocess.run(
        ["git", "config", "user.email", "aeo-tests@example.invalid"], cwd=workspace, check=True
    )
    subprocess.run(["git", "add", ".gitignore", "README.md"], cwd=workspace, check=True)
    subprocess.run(
        ["git", "commit", "-m", "fixture"],
        cwd=workspace,
        check=True,
        capture_output=True,
    )
    init_workspace(workspace)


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
    init_git_workspace(tmp_path)
    task_id = configure_worker_and_verifier(tmp_path, [sys.executable, "-c", "print('verified')"])

    result = execute_task(tmp_path, task_id, "test", approved=True)

    assert result["status"] == "completed"
    assert len(result["attempts"]) == 1
    assert result["attempts"][0]["verification"]["status"] == "passed"
    assert load_tasks(tmp_path)[0]["status"] == "completed"


def test_execute_task_retries_failed_verification_within_attempt_budget(tmp_path: Path):
    init_git_workspace(tmp_path)
    script = (
        "from pathlib import Path; "
        "p=Path('verification-count.txt'); "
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
    init_git_workspace(tmp_path)
    task_id = configure_worker_and_verifier(tmp_path, [sys.executable, "-c", "raise SystemExit(7)"])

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


def test_execute_task_does_not_create_worktree_when_execution_is_disabled(tmp_path: Path):
    init_git_workspace(tmp_path)
    task = add_task(tmp_path, "Disabled execution", "must not start")

    with pytest.raises(AEOError, match="Execution is disabled"):
        execute_task(tmp_path, task["id"], "test", approved=True)

    assert not (tmp_path / ".aeo" / "worktrees" / task["id"]).exists()


def test_execute_task_does_not_create_worktree_for_blocked_dependency(tmp_path: Path):
    init_git_workspace(tmp_path)
    task_id = configure_worker_and_verifier(tmp_path, [sys.executable, "-c", "print('ok')"])
    dependency = add_task(tmp_path, "Prerequisite", "not completed")
    tasks = load_tasks(tmp_path)
    next(item for item in tasks if item["id"] == task_id)["depends_on"] = [dependency["id"]]
    save_tasks(tmp_path, tasks)

    with pytest.raises(AEOError, match="dependencies must be completed"):
        execute_task(tmp_path, task_id, "test", approved=True)

    assert not (tmp_path / ".aeo" / "worktrees" / task_id).exists()


def test_execute_task_requires_explicit_approval(tmp_path: Path):
    init_git_workspace(tmp_path)
    task_id = configure_worker_and_verifier(tmp_path, [sys.executable, "-c", "print('ok')"])

    with pytest.raises(AEOError, match="Explicit approval"):
        execute_task(tmp_path, task_id, "test", approved=False)

    assert load_tasks(tmp_path)[0]["status"] == "pending"
