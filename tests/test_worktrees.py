from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from aeo.audit import list_audit_events\nfrom aeo.core import AEOError, add_task, init_workspace
from aeo.worktrees import create_task_worktree, list_task_worktrees, remove_task_worktree


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def git_workspace(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / ".gitignore").write_text(".aeo/\n", encoding="utf-8")
    (root / "README.md").write_text("fixture\n", encoding="utf-8")
    git(root, "init")
    git(root, "config", "user.name", "AEO Tests")
    git(root, "config", "user.email", "aeo-tests@example.invalid")
    git(root, "add", ".gitignore", "README.md")
    git(root, "commit", "-m", "initial")
    init_workspace(root)
    add_task(root, "Task", "Isolated task fixture")


def test_worktree_create_list_and_remove_preserves_branch(tmp_path: Path):
    git_workspace(tmp_path)

    created = create_task_worktree(tmp_path, "task-1", approved=True)

    assert Path(created["path"]).is_dir()
    assert created["branch"] == "aeo/task/task-1"
    assert any(item["managed"] for item in list_task_worktrees(tmp_path))

    removed = remove_task_worktree(tmp_path, "task-1", approved=True)

    assert removed["removed"] is True
    assert git(tmp_path, "branch", "--list", "aeo/task/task-1") == "aeo/task/task-1"\n    events = [item["event_type"] for item in list_audit_events(tmp_path)]\n    assert "worktree.created" in events\n    assert "worktree.removed" in events


def test_worktree_refuses_dirty_root_and_dirty_worktree(tmp_path: Path):
    git_workspace(tmp_path)
    (tmp_path / "uncommitted.txt").write_text("keep me", encoding="utf-8")

    with pytest.raises(AEOError, match="uncommitted changes"):
        create_task_worktree(tmp_path, "task-2", approved=True)

    (tmp_path / "uncommitted.txt").unlink()
    created = create_task_worktree(tmp_path, "task-2", approved=True)
    dirty_file = Path(created["path"]) / "unfinished.txt"
    dirty_file.write_text("preserve", encoding="utf-8")

    with pytest.raises(AEOError, match="uncommitted changes"):
        remove_task_worktree(tmp_path, "task-2", approved=True)

    assert dirty_file.read_text(encoding="utf-8") == "preserve"


def test_worktree_mutations_require_approval_and_safe_ids(tmp_path: Path):
    git_workspace(tmp_path)

    with pytest.raises(AEOError, match="approval"):
        create_task_worktree(tmp_path, "task-3")
    with pytest.raises(AEOError, match="safe"):
        create_task_worktree(tmp_path, "../escape", approved=True)
