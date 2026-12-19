from __future__ import annotations

import json
import sys
from pathlib import Path

from aeo.audit import list_audit_events, verify_audit_log
from aeo.core import init_workspace, load_tasks, run_task
from aeo.specifications import materialize_specification_tasks, save_specification
from aeo.verification import run_verification


def test_specification_to_worker_to_independent_verification(tmp_path: Path):
    init_workspace(tmp_path)
    config_path = tmp_path / ".aeo" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["execution"]["enabled"] = True
    config["workers"]["test"] = {
        "command": sys.executable,
        "args": [
            "-c",
            "from pathlib import Path; Path('result.txt').write_text('verified artifact')",
        ],
        "enabled": True,
        "timeout_seconds": 10,
    }
    config["verification"] = {
        "commands": [
            {
                "name": "artifact-check",
                "command": [
                    sys.executable,
                    "-c",
                    (
                        "from pathlib import Path; "
                        "assert Path('result.txt').read_text() == 'verified artifact'"
                    ),
                ],
                "timeout_seconds": 10,
            }
        ]
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")

    spec = save_specification(
        tmp_path,
        {
            "id": "e2e-artifact",
            "title": "Create verified artifact",
            "objective": "Create and verify one local artifact.",
            "constraints": ["Do not access external systems."],
            "acceptance_criteria": [
                {
                    "id": "AC-1",
                    "description": "The artifact contains the expected text.",
                    "verification": "artifact-check exits zero",
                }
            ],
            "tasks": [
                {
                    "id": "T-1",
                    "title": "Create artifact",
                    "description": "Create result.txt.",
                    "acceptance_criteria": ["AC-1"],
                }
            ],
        },
    )
    assert spec.id == "e2e-artifact"
    enqueued = materialize_specification_tasks(tmp_path, spec.id)
    task_id = enqueued["tasks"][0]["task_id"]

    worker_result = run_task(tmp_path, task_id, "test", approved=True)
    assert worker_result["status"] == "awaiting_verification"
    assert (tmp_path / "result.txt").read_text(encoding="utf-8") == "verified artifact"

    report = run_verification(tmp_path, task_id, approved=True)
    assert report["status"] == "passed"
    assert report["task_completed"] is True
    assert load_tasks(tmp_path)[0]["status"] == "completed"

    event_types = [event["event_type"] for event in list_audit_events(tmp_path, 100)]
    assert "specification.saved" in event_types
    assert "specification.tasks.enqueued" in event_types
    assert "worker.run.approved" in event_types
    assert "worker.run.finished" in event_types
    assert "verification.completed" in event_types
    assert "task.completed.manual" in event_types
    assert verify_audit_log(tmp_path)["valid"] is True
