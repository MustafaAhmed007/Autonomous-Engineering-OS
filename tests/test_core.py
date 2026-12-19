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
    save_tasks,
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


def test_task_execution_is_blocked_until_dependencies_are_completed(tmp_path: Path) -> None:
    init_workspace(tmp_path)
    dependency = add_task(tmp_path, "Dependency", "complete this first")
    task = add_task(tmp_path, "Dependent", "must wait")
    tasks = load_tasks(tmp_path)
    next(item for item in tasks if item["id"] == task["id"])["depends_on"] = [dependency["id"]]
    save_tasks(tmp_path, tasks)
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["test"] = {
        "command": sys.executable,
        "args": ["-c", "print('must-not-run')"],
        "enabled": True,
        "timeout_seconds": 10,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(AEOError, match="dependencies must be completed"):
        run_task(tmp_path, task["id"], "test", approved=True)

    assert load_tasks(tmp_path)[1]["status"] == "pending"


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


def _mark_task_as_running(
    tmp_path: Path, task_id: str, *, owner_pid: int, worker_pid: int | None
) -> str:
    from aeo.core import _write_json, state_path

    tasks = load_tasks(tmp_path)
    task = next(item for item in tasks if item["id"] == task_id)
    run_id = "deadbeef1234"
    record = {
        "run_id": run_id,
        "worker": "test",
        "started_at": "2026-12-19T00:00:00+00:00",
        "finished_at": None,
        "status": "running",
        "return_code": None,
        "stdout": "",
        "stderr": "",
        "orchestrator_pid": owner_pid,
        "worker_pid": worker_pid,
        "retry_requires_review": False,
    }
    task.update({"status": "running", "active_run_id": run_id})
    task.setdefault("runs", []).append(record)
    from aeo.core import save_tasks

    save_tasks(tmp_path, tasks)
    _write_json(state_path(tmp_path) / "runs" / f"{run_id}.json", record)
    return run_id


def test_recovery_marks_dead_run_interrupted_and_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aeo import core

    init_workspace(tmp_path)
    task = add_task(tmp_path, "Interrupted", "must not be retried automatically")
    run_id = _mark_task_as_running(tmp_path, task["id"], owner_pid=900001, worker_pid=900002)
    monkeypatch.setattr(core, "_pid_is_running", lambda pid: False)

    recovered = core.recover_interrupted_runs(tmp_path)
    assert recovered == [{"task_id": task["id"], "run_id": run_id, "status": "interrupted"}]
    stored = load_tasks(tmp_path)[0]
    assert stored["status"] == "interrupted"
    assert stored["active_run_id"] is None
    assert stored["runs"][-1]["retry_requires_review"] is True
    run_file = json.loads(
        (tmp_path / ".aeo" / "runs" / f"{run_id}.json").read_text(encoding="utf-8")
    )
    assert run_file["status"] == "interrupted"
    assert core.recover_interrupted_runs(tmp_path) == []


def test_recovery_does_not_touch_live_owner_or_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aeo import core

    init_workspace(tmp_path)
    task = add_task(tmp_path, "Still active", "do not interrupt")
    _mark_task_as_running(tmp_path, task["id"], owner_pid=900001, worker_pid=900002)
    monkeypatch.setattr(core, "_pid_is_running", lambda pid: pid in {900001, 900002})

    assert core.recover_interrupted_runs(tmp_path) == []
    assert load_tasks(tmp_path)[0]["status"] == "running"


def test_recovery_with_unknown_worker_pid_requires_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aeo import core

    init_workspace(tmp_path)
    task = add_task(tmp_path, "Unknown child", "worker launch boundary")
    _mark_task_as_running(tmp_path, task["id"], owner_pid=900001, worker_pid=None)
    monkeypatch.setattr(core, "_pid_is_running", lambda pid: False)

    recovered = core.recover_interrupted_runs(tmp_path)
    assert len(recovered) == 1
    stored = load_tasks(tmp_path)[0]
    assert stored["status"] == "interrupted"
    assert "completion is unknown" in stored["recovery_note"]
    assert stored["runs"][-1]["retry_requires_review"] is True


def test_interrupted_task_retry_requires_human_rationale_and_records_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aeo import core

    init_workspace(tmp_path)
    task = add_task(tmp_path, "Reviewed retry", "retry only after review")
    run_id = _mark_task_as_running(tmp_path, task["id"], owner_pid=900001, worker_pid=900002)
    monkeypatch.setattr(core, "_pid_is_running", lambda pid: False)
    core.recover_interrupted_runs(tmp_path)

    with pytest.raises(AEOError, match="rationale is required"):
        core.resolve_interrupted_task(tmp_path, task["id"], " ")

    resolved = core.resolve_interrupted_task(
        tmp_path, task["id"], "Reviewed workspace diff; safe to retry manually."
    )
    assert resolved["status"] == "pending"
    assert resolved["human_resolution"]["decision"] == "retry"
    run_file = json.loads(
        (tmp_path / ".aeo" / "runs" / f"{run_id}.json").read_text(encoding="utf-8")
    )
    assert run_file["retry_requires_review"] is False
    assert run_file["human_resolution"]["rationale"].startswith("Reviewed workspace")


def test_antigravity_adapter_is_used_by_run_task(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aeo import core
    from aeo.workers import antigravity

    init_workspace(tmp_path)
    task = add_task(tmp_path, "Adapter integration", "inspect safely")
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["antigravity"]["enabled"] = True
    config_path.write_text(json.dumps(config), encoding="utf-8")

    invocation = antigravity.AntigravityInvocation(
        executable="agy-test",
        args=("--print", "inspect safely", "--output-format", "json", "--mode", "plan"),
        cwd=tmp_path.resolve(),
        mode="plan",
        output_format="json",
    )
    monkeypatch.setattr(antigravity, "build_invocation", lambda *args, **kwargs: invocation)
    monkeypatch.setattr(antigravity, "get_version", lambda command: "1.5.9")
    captured = {}

    class FakeProcess:
        pid = 424242
        returncode = 0

        def poll(self) -> int:
            return self.returncode

        def wait(self, timeout: float | None = None) -> int:
            return self.returncode

    def fake_popen(command: list[str], **kwargs: object) -> FakeProcess:
        captured["command"] = command
        captured.update(kwargs)
        kwargs["stdout"].write(
            b'{"status":"SUCCESS","response":"planned","conversation_id":"test-conv",'
            b'"duration_seconds":1.2,"num_turns":1}'
        )
        return FakeProcess()

    monkeypatch.setattr(core.subprocess, "Popen", fake_popen)
    result = run_task(tmp_path, task["id"], "antigravity", approved=True)

    assert result["status"] == "awaiting_verification"
    assert result["normalized_result"]["response"] == "planned"
    assert result["normalized_result"]["conversation_id"] == "test-conv"
    assert result["worker_version"] == "1.5.9"
    assert result["worker_capabilities"]["provider"] == "antigravity"
    assert captured["command"] == ["agy-test", *invocation.args]
    assert captured["cwd"] == str(tmp_path.resolve())
    assert captured["shell"] is False


@pytest.mark.parametrize(
    ("worker_name", "module_name", "stdout"),
    [
        (
            "claude_code",
            "claude_code",
            '{"subtype":"success","result":"claude plan","session_id":"claude-1"}',
        ),
        (
            "codex",
            "codex",
            '{"type":"thread.started","thread_id":"codex-1"}\n'
            '{"type":"item.completed","item":{"type":"agent_message","text":"codex plan"}}\n'
            '{"type":"turn.completed","usage":{"input_tokens":2,"output_tokens":1}}',
        ),
    ],
)
def test_provider_adapters_integrate_with_orchestrator(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    worker_name: str,
    module_name: str,
    stdout: str,
) -> None:
    from aeo import core
    from aeo.workers import claude_code, codex

    modules = {"claude_code": claude_code, "codex": codex}
    adapter = modules[module_name]
    init_workspace(tmp_path)
    task = add_task(tmp_path, f"{worker_name} integration", "inspect safely")
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"][worker_name]["enabled"] = True
    config_path.write_text(json.dumps(config), encoding="utf-8")
    invocation = type(
        "Invocation",
        (),
        {
            "executable": f"{worker_name}-test",
            "args": ("--print", "inspect safely"),
            "cwd": tmp_path.resolve(),
        },
    )()
    monkeypatch.setattr(adapter, "build_invocation", lambda *args, **kwargs: invocation)
    monkeypatch.setattr(adapter, "get_version", lambda command: "9.9.9")

    class FakeProcess:
        pid = 424243
        returncode = 0

        def poll(self) -> int:
            return self.returncode

        def wait(self, timeout: float | None = None) -> int:
            return self.returncode

    def fake_popen(command: list[str], **kwargs: object) -> FakeProcess:
        kwargs["stdout"].write(stdout.encode("utf-8"))
        return FakeProcess()

    monkeypatch.setattr(core.subprocess, "Popen", fake_popen)
    result = run_task(tmp_path, task["id"], worker_name, approved=True)

    assert result["status"] == "awaiting_verification"
    assert result["worker_version"] == "9.9.9"
    assert result["worker_capabilities"]["provider"] == worker_name
    assert result["normalized_result"]["status"] == "success"
