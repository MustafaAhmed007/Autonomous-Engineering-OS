from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from aeo.audit import list_audit_events, verify_audit_log
from aeo.core import init_workspace, load_tasks
from aeo.orchestration import execute_task
from aeo.specifications import materialize_specification_tasks, save_specification


def test_specification_to_isolated_worker_to_independent_verification(tmp_path: Path):
    (tmp_path / ".gitignore").write_text(".aeo/\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("fixture\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "AEO Tests"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "config", "user.email", "aeo-tests@example.invalid"], cwd=tmp_path, check=True
    )
    subprocess.run(["git", "add", ".gitignore", "README.md"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "commit", "-m", "fixture"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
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

    result = execute_task(tmp_path, task_id, "test", approved=True)
    worktree = tmp_path / ".aeo" / "worktrees" / task_id
    assert result["status"] == "completed"
    assert Path(result["worktree_path"]) == worktree.resolve()
    assert (worktree / "result.txt").read_text(encoding="utf-8") == "verified artifact"
    assert not (tmp_path / "result.txt").exists()
    assert load_tasks(tmp_path)[0]["status"] == "completed"

    event_types = [event["event_type"] for event in list_audit_events(tmp_path, 100)]
    assert "specification.saved" in event_types
    assert "specification.tasks.enqueued" in event_types
    assert "worktree.created" in event_types
    assert "worker.run.approved" in event_types
    assert "worker.run.finished" in event_types
    assert "verification.completed" in event_types
    assert "task.completed.manual" in event_types
    assert verify_audit_log(tmp_path)["valid"] is True
