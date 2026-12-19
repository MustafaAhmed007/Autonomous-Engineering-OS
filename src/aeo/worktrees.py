"""Conservative Git worktree lifecycle for isolated task workspaces."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from aeo.core import AEOError, state_path

_TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _git(root: Path, *args: str, timeout: int = 30) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=root,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AEOError(f"Git operation failed: {exc}") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "unknown Git error").strip()
        raise AEOError(f"Git {' '.join(args[:2])} failed: {detail[-2000:]}")
    return result.stdout.strip()


def _repository_root(workspace: Path) -> Path:
    root = workspace.resolve()
    reported = Path(_git(root, "rev-parse", "--show-toplevel")).resolve()
    if reported != root:
        raise AEOError(
            "AEO workspace must be the Git repository root before creating task worktrees."
        )
    return root


def list_task_worktrees(workspace: Path) -> list[dict[str, str]]:
    """List registered worktrees; never modifies Git state."""
    root = _repository_root(workspace)
    output = _git(root, "worktree", "list", "--porcelain")
    entries: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in output.splitlines() + [""]:
        if not line:
            if current:
                entries.append(current)
                current = {}
            continue
        key, _, value = line.partition(" ")
        if key in {"worktree", "HEAD", "branch"}:
            current[key] = value
    base = (state_path(root) / "worktrees").resolve()
    results: list[dict[str, str]] = []
    for item in entries:
        path = Path(item["worktree"]).resolve()
        try:
            path.relative_to(base)
            managed = True
        except ValueError:
            managed = False
        results.append(
            {
                "path": str(path),
                "head": item.get("HEAD", ""),
                "branch": item.get("branch", ""),
                "managed": managed,
            }
        )
    return results


def create_task_worktree(
    workspace: Path, task_id: str, *, approved: bool = False
) -> dict[str, Any]:
    """Create a clean task branch/worktree; refuse dirty roots and never overwrite paths."""
    if approved is not True:
        raise AEOError("Explicit interactive approval is required before worktree creation.")
    if not isinstance(task_id, str) or not _TASK_ID.fullmatch(task_id):
        raise AEOError("Task id is not safe for a worktree name.")
    root = _repository_root(workspace)
    status = _git(root, "status", "--porcelain", "--untracked-files=all")
    if status:
        raise AEOError("Repository has uncommitted changes; commit or stash them before isolation.")
    parent = state_path(root) / "worktrees"
    parent.mkdir(parents=True, exist_ok=True)
    target = parent / task_id
    if target.exists():
        raise AEOError(f"Task worktree path already exists: {target}")
    branch = f"aeo/task/{task_id}"
    _git(root, "worktree", "add", "-b", branch, str(target), "HEAD", timeout=120)
    from aeo.audit import record_audit_event

    record_audit_event(root, "worktree.created", {"task_id": task_id, "branch": branch})
    return {
        "task_id": task_id,
        "path": str(target.resolve()),
        "branch": branch,
        "created": True,
    }


def get_task_worktree(workspace: Path, task_id: str) -> Path:
    """Return the registered managed worktree for a task; never guess or fall back."""
    if not isinstance(task_id, str) or not _TASK_ID.fullmatch(task_id):
        raise AEOError("Task id is not safe for a worktree name.")
    root = _repository_root(workspace)
    expected = (state_path(root) / "worktrees" / task_id).resolve()
    if not expected.is_dir():
        raise AEOError(f"Managed task worktree not found on disk: {task_id}")
    for item in list_task_worktrees(root):
        if item["managed"] and Path(item["path"]).resolve() == expected:
            return expected
    if expected.exists() or expected.is_symlink():
        raise AEOError(f"Task worktree exists but is not a registered managed worktree: {task_id}")
    raise AEOError(f"Managed task worktree not found: {task_id}")


def ensure_task_worktree(
    workspace: Path, task_id: str, worker_name: str, *, approved: bool = False
) -> Path:
    """Preflight execution gates, then reuse or create a task worktree."""
    from aeo.core import get_task, load_config, load_tasks

    root = _repository_root(workspace)
    config = load_config(root)
    if config.get("execution", {}).get("enabled") is not True:
        raise AEOError("Execution is disabled. Explicitly enable it in .aeo/config.json first.")
    worker = config.get("workers", {}).get(worker_name)
    if not worker or worker.get("enabled") is not True:
        raise AEOError(f"Worker is missing or disabled: {worker_name}")
    command = str(worker.get("command", "")).strip()
    if not command or not shutil.which(command):
        raise AEOError(f"Worker executable not found on PATH: {command or '(empty)'}")
    task = get_task(root, task_id)
    if task.get("status") not in {"pending", "failed"}:
        raise AEOError(f"Task cannot run from status: {task.get('status')}")
    dependencies = task.get("depends_on", [])
    if not isinstance(dependencies, list) or not all(
        isinstance(dependency_id, str) for dependency_id in dependencies
    ):
        raise AEOError("Task dependency metadata is invalid.")
    tasks_by_id = {item.get("id"): item for item in load_tasks(root)}
    incomplete = [
        dependency_id
        for dependency_id in dependencies
        if dependency_id not in tasks_by_id
        or tasks_by_id[dependency_id].get("status") != "completed"
    ]
    if incomplete:
        raise AEOError(
            "Task dependencies must be completed before execution: " + ", ".join(incomplete)
        )
    target = state_path(root) / "worktrees" / task_id
    if target.exists() or target.is_symlink():
        return get_task_worktree(root, task_id)
    created = create_task_worktree(root, task_id, approved=approved)
    return Path(created["path"]).resolve()


def remove_task_worktree(
    workspace: Path, task_id: str, *, approved: bool = False
) -> dict[str, Any]:
    """Remove only a clean AEO-managed worktree; preserve its branch and all dirty work."""
    if approved is not True:
        raise AEOError("Explicit interactive approval is required before worktree removal.")
    if not isinstance(task_id, str) or not _TASK_ID.fullmatch(task_id):
        raise AEOError("Task id is not safe for a worktree name.")
    root = _repository_root(workspace)
    target = (state_path(root) / "worktrees" / task_id).resolve()
    base = (state_path(root) / "worktrees").resolve()
    if target.parent != base or not target.exists():
        raise AEOError(f"Managed task worktree not found: {task_id}")
    _git(root, "worktree", "list", "--porcelain")
    status = _git(target, "status", "--porcelain", "--untracked-files=all")
    if status:
        raise AEOError("Task worktree contains uncommitted changes; refusing removal.")
    _git(root, "worktree", "remove", str(target), timeout=120)
    from aeo.audit import record_audit_event

    record_audit_event(root, "worktree.removed", {"task_id": task_id})
    return {
        "task_id": task_id,
        "path": str(target),
        "removed": True,
        "branch_preserved": True,
    }
