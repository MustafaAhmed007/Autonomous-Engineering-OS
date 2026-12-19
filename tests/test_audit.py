from __future__ import annotations

import json
from pathlib import Path

from aeo.audit import list_audit_events, record_audit_event, verify_audit_log
from aeo.core import add_task, init_workspace


def test_audit_log_records_task_metadata_and_verifies(tmp_path: Path):
    init_workspace(tmp_path)
    task = add_task(tmp_path, "Safe title", "This prompt must not be audited.")

    events = list_audit_events(tmp_path)

    assert len(events) == 1
    assert events[0]["event_type"] == "task.created"
    assert events[0]["details"] == {"task_id": task["id"]}
    assert "prompt" not in json.dumps(events)
    assert verify_audit_log(tmp_path)["valid"] is True


def test_audit_log_detects_tampering(tmp_path: Path):
    init_workspace(tmp_path)
    record_audit_event(tmp_path, "test.event", {"task_id": "abc"})
    path = tmp_path / ".aeo" / "audit.jsonl"
    event = json.loads(path.read_text(encoding="utf-8"))
    event["details"]["task_id"] = "changed"
    path.write_text(json.dumps(event) + "\n", encoding="utf-8")

    result = verify_audit_log(tmp_path)

    assert result["valid"] is False
    assert "Hash mismatch" in result["error"]


def test_audit_limit_is_bounded(tmp_path: Path):
    init_workspace(tmp_path)
    record_audit_event(tmp_path, "one")
    record_audit_event(tmp_path, "two")

    assert [event["event_type"] for event in list_audit_events(tmp_path, 1)] == ["two"]
