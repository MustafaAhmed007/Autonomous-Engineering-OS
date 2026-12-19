from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

from aeo.audit import list_audit_events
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
    assert any(
        event["event_type"] == "worker.cancel.requested"
        for event in list_audit_events(tmp_path)
    )
