from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

import aeo.core as core\nfrom aeo.audit import list_audit_events
from aeo.core import add_task, init_workspace, load_tasks, request_task_cancel, run_task


def test_cancel_request_stops_owned_worker_and_records_audit(tmp_path: Path):
    init_workspace(tmp_path)
    task = add_task(tmp_path, "Long worker", "Wait for cancellation.")
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["test"] = {
        "command": sys.executable,
        "args": ["-c", "import time; time.sleep(30)"],
        "enabled": True,
        "timeout_seconds": 60,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    results: list[dict] = []
    errors: list[BaseException] = []

    def worker():
        try:
            results.append(run_task(tmp_path, task["id"], "test", approved=True))
        except BaseException as exc:
            errors.append(exc)

    thread = threading.Thread(target=worker)
    thread.start()
    deadline = time.monotonic() + 10
    active = None
    while time.monotonic() < deadline:
        current = load_tasks(tmp_path)[0]
        if current.get("status") == "running" and current.get("active_run_id"):
            active = current
            break
        time.sleep(0.05)

    assert active is not None, "worker did not enter running state"
    request = request_task_cancel(tmp_path, task["id"])
    thread.join(timeout=10)

    assert not thread.is_alive(), "worker owner did not process cancellation request"
    assert not errors
    assert request["requested"] is True
    assert results[0]["status"] == "cancelled"
    assert load_tasks(tmp_path)[0]["status"] == "cancelled"
    events = list_audit_events(tmp_path)
    assert any(event["event_type"] == "worker.cancel.requested" for event in events)


def test_worker_exit_does_not_wait_for_descendant_inheriting_output_handles(tmp_path: Path):
    import os
    import signal

    init_workspace(tmp_path)
    task = add_task(tmp_path, "Worker with descendant", "Return without waiting for child.")
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["test"] = {
        "command": sys.executable,
        "args": [
            "-c",
            "import subprocess,sys; p=subprocess.Popen([sys.executable,'-c',"
            "'import time; time.sleep(30)']); print(p.pid, flush=True)",
        ],
        "enabled": True,
        "timeout_seconds": 10,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    started = time.monotonic()
    result = run_task(tmp_path, task["id"], "test", approved=True)
    elapsed = time.monotonic() - started
    child_pid = int(result["stdout"].strip().splitlines()[-1])
    try:
        assert result["status"] == "awaiting_verification"
        assert elapsed < 5, "worker completion waited on a descendant's inherited output handle"
    finally:
        try:
            os.kill(child_pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            pass


def test_cancel_request_racing_with_worker_exit_is_recorded_as_too_late(
    tmp_path: Path, monkeypatch
):
    init_workspace(tmp_path)
    task = add_task(tmp_path, "Fast worker", "Finish immediately.")
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["test"] = {
        "command": sys.executable,
        "args": ["-c", "print('finished')"],
        "enabled": True,
        "timeout_seconds": 10,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    output_read_started = threading.Event()
    allow_output_read = threading.Event()
    original_read = core._read_output_tail

    def paused_read(stream, limit=core.MAX_OUTPUT_CHARS):
        output_read_started.set()
        assert allow_output_read.wait(timeout=5)
        return original_read(stream, limit)

    monkeypatch.setattr(core, "_read_output_tail", paused_read)
    results: list[dict] = []
    thread = threading.Thread(
        target=lambda: results.append(run_task(tmp_path, task["id"], "test", approved=True))
    )
    thread.start()
    assert output_read_started.wait(timeout=5)
    request = request_task_cancel(tmp_path, task["id"])
    allow_output_read.set()
    thread.join(timeout=5)

    assert not thread.is_alive()
    assert request["requested"] is True
    assert results[0]["status"] == "awaiting_verification"
    assert "arrived after the worker exited" in results[0]["stderr"]
    events = [item["event_type"] for item in list_audit_events(tmp_path)]
    assert "worker.cancel.too_late" in events
