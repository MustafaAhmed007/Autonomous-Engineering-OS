"""Core workspace and task operations. Standard-library only."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

STATE_DIR = ".aeo"
CONFIG_FILE = "config.json"
TASKS_FILE = "tasks.json"
MAX_OUTPUT_CHARS = 20_000
LOCK_TIMEOUT_SECONDS = 10


class AEOError(Exception):
    """Expected operational error suitable for CLI display."""


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AEOError(f"Cannot read valid JSON from {path}: {exc}") from exc


def _write_json(path: Path, data: Any) -> None:
    """Atomically replace a JSON file without exposing partial writes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2) + "\n"
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary_name = stream.name
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, path)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)


@contextmanager
def _state_lock(workspace: Path, timeout: float = LOCK_TIMEOUT_SECONDS) -> Iterator[None]:
    """Acquire a cross-process workspace lock with a bounded wait."""
    lock_path = state_path(workspace) / ".lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    # Lock byte zero directly. Do not initialize the file with a write here:
    # concurrent Windows callers can race while extending the same empty file.
    # Both msvcrt byte-range locks and POSIX flock work with an empty lock file.
    with lock_path.open("a+b") as stream:
        deadline = time.monotonic() + timeout
        acquired = False
        while not acquired:
            try:
                stream.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
            except (BlockingIOError, OSError):
                if time.monotonic() >= deadline:
                    raise AEOError("Timed out waiting for the workspace state lock.") from None
                time.sleep(0.05)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def _pid_is_running(pid: int | None) -> bool:
    """Return conservatively whether a process may still be alive."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return True
    return True


def recover_interrupted_runs(workspace: Path) -> list[dict[str, str]]:
    """Mark inactive running records interrupted; never retry or complete them."""
    recovered: list[dict[str, str]] = []
    root = workspace.resolve()
    with _state_lock(root):
        tasks = load_tasks(root)
        changed = False
        for task in tasks:
            if task.get("status") != "running":
                continue
            run_id = task.get("active_run_id")
            run = next(
                (item for item in task.get("runs", []) if item.get("run_id") == run_id),
                None,
            )
            if run is None:
                continue
            owner_alive = _pid_is_running(run.get("orchestrator_pid"))
            worker_pid = run.get("worker_pid")
            worker_alive = _pid_is_running(worker_pid)
            if owner_alive or worker_alive:
                continue
            finished = utc_now()
            reason = (
                "Orchestrator and recorded worker process are no longer running."
                if worker_pid is not None
                else "Orchestrator exited before worker PID was durably recorded; "
                "worker completion is unknown."
            )
            run.update(
                {
                    "status": "interrupted",
                    "finished_at": finished,
                    "return_code": None,
                    "recovery_reason": reason,
                    "retry_requires_review": True,
                }
            )
            task.update(
                {
                    "status": "interrupted",
                    "updated_at": finished,
                    "active_run_id": None,
                    "recovery_note": reason,
                }
            )
            _write_json(state_path(root) / "runs" / f"{run_id}.json", run)
            recovered.append({"task_id": task["id"], "run_id": run_id, "status": "interrupted"})
            changed = True
        if changed:
            save_tasks(root, tasks)
    if recovered:
        from aeo.audit import record_audit_event

        record_audit_event(
            root,
            "runs.recovered",
            {"count": len(recovered), "task_ids": [item["task_id"] for item in recovered]},
        )
    return recovered


def state_path(workspace: Path) -> Path:
    return workspace.resolve() / STATE_DIR


def load_config(workspace: Path) -> dict[str, Any]:
    config = _read_json(state_path(workspace) / CONFIG_FILE, None)
    if config is None:
        raise AEOError("AEO workspace not initialized. Run: aeo init")
    if config.get("schema_version") != 1:
        raise AEOError("Unsupported or missing config schema_version.")
    return config


def load_tasks(workspace: Path) -> list[dict[str, Any]]:
    tasks = _read_json(state_path(workspace) / TASKS_FILE, [])
    if not isinstance(tasks, list):
        raise AEOError("Task ledger must be a JSON array.")
    return tasks


def save_tasks(workspace: Path, tasks: list[dict[str, Any]]) -> None:
    _write_json(state_path(workspace) / TASKS_FILE, tasks)


def init_workspace(workspace: Path) -> Path:
    root = workspace.resolve()
    root.mkdir(parents=True, exist_ok=True)
    state = state_path(root)
    state.mkdir(parents=True, exist_ok=True)
    (state / "runs").mkdir(exist_ok=True)
    (state / "reports").mkdir(exist_ok=True)
    config_file, tasks_file = state / CONFIG_FILE, state / TASKS_FILE
    if config_file.exists() or tasks_file.exists():
        raise AEOError(f"Existing AEO state found in {state}; refusing to overwrite.")
    config = {
        "schema_version": 1,
        "project_name": root.name,
        "execution": {"enabled": False, "default_timeout_seconds": 1800},
        "workers": {
            "antigravity": {
                "adapter": "antigravity",
                "command": "agy",
                "mode": "plan",
                "output_format": "json",
                "sandbox": False,
                "enabled": False,
                "timeout_seconds": 1800,
            },
            "claude_code": {
                "adapter": "claude_code",
                "command": "claude",
                "enabled": False,
                "timeout_seconds": 1800,
            },
            "codex": {
                "adapter": "codex",
                "command": "codex",
                "enabled": False,
                "timeout_seconds": 1800,
            },
        },
    }
    _write_json(config_file, config)
    _write_json(tasks_file, [])
    return state


def doctor(workspace: Path) -> list[dict[str, str]]:
    checks = [
        {
            "name": "python",
            "status": "ok" if sys.version_info >= (3, 11) else "fail",
            "detail": sys.version.split()[0],
        }
    ]
    git = shutil.which("git")
    checks.append(
        {
            "name": "git",
            "status": "ok" if git else "missing",
            "detail": git or "Git was not found on PATH.",
        }
    )
    try:
        config = load_config(workspace)
    except AEOError as exc:
        checks.append({"name": "workspace", "status": "fail", "detail": str(exc)})
        return checks
    checks.append({"name": "workspace", "status": "ok", "detail": str(workspace.resolve())})
    for name, worker in config.get("workers", {}).items():
        command = str(worker.get("command", "")).strip()
        found = shutil.which(command) if command else None
        checks.append(
            {
                "name": f"worker:{name}",
                "status": "ok" if found else "missing",
                "detail": found or f"{command or 'No command configured'} not found on PATH.",
            }
        )
    checks.append(
        {
            "name": "execution",
            "status": ("disabled" if not config.get("execution", {}).get("enabled") else "enabled"),
            "detail": "Execution is disabled by default.",
        }
    )
    return checks


def add_task(workspace: Path, title: str, prompt: str) -> dict[str, Any]:
    if not title.strip() or not prompt.strip():
        raise AEOError("Task title and prompt must not be empty.")
    with _state_lock(workspace):
        tasks = load_tasks(workspace)
        now = utc_now()
        task = {
            "id": uuid.uuid4().hex[:10],
            "title": title.strip(),
            "prompt": prompt.strip(),
            "status": "pending",
            "created_at": now,
            "updated_at": now,
            "runs": [],
            "verification_evidence": None,
        }
        tasks.append(task)
        save_tasks(workspace, tasks)
        from aeo.audit import record_audit_event

        record_audit_event(workspace, "task.created", {"task_id": task["id"]})
        return task


def get_task(workspace: Path, task_id: str) -> dict[str, Any]:
    for task in load_tasks(workspace):
        if task.get("id") == task_id:
            return task
    raise AEOError(f"Task not found: {task_id}")


def verify_task(workspace: Path, task_id: str, evidence: str) -> dict[str, Any]:
    if not evidence.strip():
        raise AEOError("Verification evidence must not be empty.")
    with _state_lock(workspace):
        tasks = load_tasks(workspace)
        for task in tasks:
            if task.get("id") == task_id:
                if task.get("status") != "awaiting_verification":
                    raise AEOError("Only tasks awaiting verification can be marked complete.")
                task["status"] = "completed"
                task["verification_evidence"] = evidence.strip()
                task["updated_at"] = utc_now()
                save_tasks(workspace, tasks)
                from aeo.audit import record_audit_event

                record_audit_event(workspace, "task.completed.manual", {"task_id": task_id})
                return task
    raise AEOError(f"Task not found: {task_id}")


def reject_task_verification(
    workspace: Path, task_id: str, report_id: str, reason: str
) -> dict[str, Any]:
    """Move a failed independent verification back to failed, enabling reviewed orchestration."""
    if not report_id.strip() or not reason.strip():
        raise AEOError("Verification report ID and failure reason are required.")
    with _state_lock(workspace):
        tasks = load_tasks(workspace)
        for task in tasks:
            if task.get("id") != task_id:
                continue
            if task.get("status") != "awaiting_verification":
                raise AEOError("Only tasks awaiting verification can be rejected.")
            task["status"] = "failed"
            task["verification_failure"] = {
                "report_id": report_id,
                "reason": reason[:1000],
                "recorded_at": utc_now(),
            }
            task["updated_at"] = task["verification_failure"]["recorded_at"]
            save_tasks(workspace, tasks)
            from aeo.audit import record_audit_event

            record_audit_event(
                workspace,
                "task.verification.failed",
                {"task_id": task_id, "report_id": report_id},
            )
            return task
    raise AEOError(f"Task not found: {task_id}")


def resolve_interrupted_task(workspace: Path, task_id: str, rationale: str) -> dict[str, Any]:
    """Record a human-reviewed retry decision and return the task to pending."""
    if not rationale.strip():
        raise AEOError("A non-empty human review rationale is required.")
    with _state_lock(workspace):
        tasks = load_tasks(workspace)
        for task in tasks:
            if task.get("id") != task_id:
                continue
            if task.get("status") != "interrupted":
                raise AEOError("Only interrupted tasks can be resolved for retry.")
            run_id = task.get("runs", [{}])[-1].get("run_id")
            if not run_id:
                raise AEOError("Interrupted task has no run evidence to review.")
            run_path = state_path(workspace) / "runs" / f"{run_id}.json"
            run = _read_json(run_path, None)
            if not isinstance(run, dict) or run.get("status") != "interrupted":
                raise AEOError("Interrupted run evidence is missing or inconsistent.")
            resolution = {
                "decision": "retry",
                "reviewed_at": utc_now(),
                "rationale": rationale.strip(),
            }
            run["human_resolution"] = resolution
            run["retry_requires_review"] = False
            task["human_resolution"] = resolution
            task["status"] = "pending"
            task["updated_at"] = resolution["reviewed_at"]
            task["recovery_note"] = None
            task["active_run_id"] = None
            for item in task.get("runs", []):
                if item.get("run_id") == run_id:
                    item.update(run)
                    break
            _write_json(run_path, run)
            save_tasks(workspace, tasks)
            from aeo.audit import record_audit_event

            record_audit_event(workspace, "task.retry.reviewed", {"task_id": task_id})
            return task
    raise AEOError(f"Task not found: {task_id}")


def request_task_cancel(workspace: Path, task_id: str) -> dict[str, Any]:
    """Request cancellation for the currently owned worker; the owning process performs it."""
    root = workspace.resolve()
    with _state_lock(root):
        tasks = load_tasks(root)
        task = next((item for item in tasks if item.get("id") == task_id), None)
        if task is None:
            raise AEOError(f"Task not found: {task_id}")
        if task.get("status") != "running" or not task.get("active_run_id"):
            raise AEOError("Task has no active worker run to cancel.")
        run_id = task["active_run_id"]
        run = next(
            (item for item in task.get("runs", []) if item.get("run_id") == run_id),
            None,
        )
        if run is None or run.get("status") != "running":
            raise AEOError("Active run metadata is missing or inconsistent.")
        cancel_dir = state_path(root) / "cancel"
        cancel_dir.mkdir(parents=True, exist_ok=True)
        request_path = cancel_dir / f"{run_id}.json"
        _write_json(
            request_path,
            {"task_id": task_id, "run_id": run_id, "requested_at": utc_now()},
        )
        from aeo.audit import record_audit_event

        record_audit_event(
            root,
            "worker.cancel.requested",
            {"task_id": task_id, "run_id": run_id},
        )
        return {"task_id": task_id, "run_id": run_id, "requested": True}


def _stop_direct_child(process: subprocess.Popen[Any], grace_seconds: float = 5) -> bool:
    """Stop only the owned direct child, with bounded waits; never wait on inherited pipes."""
    if process.poll() is not None:
        return True
    try:
        process.terminate()
        process.wait(timeout=grace_seconds)
        return True
    except subprocess.TimeoutExpired:
        process.kill()
        try:
            process.wait(timeout=grace_seconds)
            return True
        except subprocess.TimeoutExpired:
            return False
    except OSError:
        return process.poll() is not None


def _read_output_tail(stream: Any, limit: int = MAX_OUTPUT_CHARS) -> str:
    """Read only a bounded UTF-8 tail from a temporary output stream."""
    stream.flush()
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(max(0, size - (limit * 4)))
    return stream.read().decode("utf-8", errors="replace")[-limit:]


def run_task(
    workspace: Path,
    task_id: str,
    worker_name: str,
    *,
    approved: bool = False,
    prompt_override: str | None = None,
    timeout_override: int | None = None,
    execution_root: Path | None = None,
) -> dict[str, Any]:
    """Run one approved worker; optional execution_root must be this task's managed worktree."""
    root = workspace.resolve()
    execution_dir = root
    if execution_root is not None:
        from aeo.worktrees import get_task_worktree

        execution_dir = Path(execution_root).resolve()
        if execution_dir != get_task_worktree(root, task_id):
            raise AEOError("Worker execution directory must be the registered task worktree.")
    config = load_config(root)
    if config.get("execution", {}).get("enabled") is not True:
        raise AEOError("Execution is disabled. Explicitly enable it in .aeo/config.json first.")
    if not approved:
        raise AEOError("Interactive approval is required before worker execution.")
    worker = config.get("workers", {}).get(worker_name)
    if not worker or worker.get("enabled") is not True:
        raise AEOError(f"Worker is missing or disabled: {worker_name}")
    command = str(worker.get("command", "")).strip()
    executable: str | None = None
    worker_version: str | None = None
    worker_capabilities: dict[str, Any] | None = None

    with _state_lock(root):
        tasks = load_tasks(root)
        task = next((item for item in tasks if item.get("id") == task_id), None)
        if task is None:
            raise AEOError(f"Task not found: {task_id}")
        if task.get("status") not in {"pending", "failed"}:
            raise AEOError(f"Task cannot run from status: {task.get('status')}")
        dependency_ids = task.get("depends_on", [])
        if not isinstance(dependency_ids, list) or not all(
            isinstance(dependency_id, str) for dependency_id in dependency_ids
        ):
            raise AEOError("Task dependency metadata is invalid.")
        task_by_id = {item.get("id"): item for item in tasks}
        incomplete_dependencies = [
            dependency_id
            for dependency_id in dependency_ids
            if dependency_id not in task_by_id
            or task_by_id[dependency_id].get("status") != "completed"
        ]
        if incomplete_dependencies:
            raise AEOError(
                "Task dependencies must be completed before execution: "
                + ", ".join(incomplete_dependencies)
            )
        prompt = prompt_override if prompt_override is not None else task["prompt"]
        if not isinstance(prompt, str) or not prompt.strip():
            raise AEOError("Worker prompt must not be empty.")
        adapter_name = worker.get("adapter")
        if adapter_name in {"antigravity", "claude_code", "codex"}:
            from aeo.workers import antigravity, claude_code, codex

            adapters = {
                "antigravity": antigravity,
                "claude_code": claude_code,
                "codex": codex,
            }
            adapter = adapters[adapter_name]
            if adapter_name == "antigravity":
                invocation = adapter.build_invocation(
                    prompt,
                    execution_dir,
                    command=command,
                    mode=worker.get("mode", "plan"),
                    output_format=worker.get("output_format", "json"),
                    sandbox=worker.get("sandbox", False) is True,
                )
            else:
                if adapter_name == "claude_code":
                    invocation = adapter.build_invocation(
                        prompt,
                        execution_dir,
                        command=command,
                        mode=worker.get("mode", "plan"),
                    )
                else:
                    invocation = adapter.build_invocation(prompt, execution_dir, command=command)
            worker_version = adapter.get_version(command)
            worker_capabilities = adapter.get_capabilities(command).to_dict()
            executable = invocation.executable
            args = list(invocation.args)
        else:
            executable = shutil.which(command) if command else None
            if not executable:
                raise AEOError(f"Worker executable not found on PATH: {command or '(empty)'}")
            raw_args = worker.get("args", [])
            if not isinstance(raw_args, list) or not all(isinstance(arg, str) for arg in raw_args):
                raise AEOError("Worker args must be a list of strings.")
            values = {
                "{prompt}": prompt,
                "{task_id}": task["id"],
                "{workspace}": str(execution_dir),
            }
            args = [values.get(arg, arg) for arg in raw_args]
        default_timeout = config["execution"].get("default_timeout_seconds", 1800)
        timeout = int(worker.get("timeout_seconds", default_timeout))
        if timeout_override is not None:
            if isinstance(timeout_override, bool) or not isinstance(timeout_override, int):
                raise AEOError("Worker timeout override must be an integer.")
            if not 1 <= timeout_override <= 86400:
                raise AEOError("Worker timeout override must be between 1 and 86400 seconds.")
            timeout = min(timeout, timeout_override)
        if not 1 <= timeout <= 86400:
            raise AEOError("Worker timeout must be between 1 and 86400 seconds.")
        run_id, started = uuid.uuid4().hex[:12], utc_now()
        record: dict[str, Any] = {
            "run_id": run_id,
            "worker": worker_name,
            "started_at": started,
            "finished_at": None,
            "status": "running",
            "return_code": None,
            "stdout": "",
            "stderr": "",
            "orchestrator_pid": os.getpid(),
            "worker_pid": None,
            "retry_requires_review": False,
            "normalized_result": None,
            "worker_version": worker_version,
            "worker_capabilities": worker_capabilities,
            "execution_root": str(execution_dir),
        }
        task["status"], task["updated_at"] = "running", started
        task["active_run_id"] = run_id
        task.setdefault("runs", []).append(record)
        save_tasks(root, tasks)
        _write_json(state_path(root) / "runs" / f"{run_id}.json", record)

    from aeo.audit import record_audit_event

    record_audit_event(
        root,
        "worker.run.approved",
        {"task_id": task_id, "run_id": run_id, "worker": worker_name},
    )

    try:
        run_dir = state_path(root) / "runs"
        run_dir.mkdir(parents=True, exist_ok=True)
        # File-backed output avoids communicate() hanging when a surviving descendant
        # inherits stdout/stderr after the direct worker exits. Output is read back boundedly.
        with (
            tempfile.TemporaryFile(mode="w+b", dir=run_dir) as stdout_stream,
            tempfile.TemporaryFile(mode="w+b", dir=run_dir) as stderr_stream,
        ):
            process = subprocess.Popen(
                [executable or command, *args],
                cwd=str(execution_dir),
                shell=False,
                stdout=stdout_stream,
                stderr=stderr_stream,
                env=os.environ.copy(),
            )
            record["worker_pid"] = process.pid
            with _state_lock(root):
                tasks = load_tasks(root)
                task = next((item for item in tasks if item.get("id") == task_id), None)
                if task is None or task.get("active_run_id") != run_id:
                    _stop_direct_child(process)
                    raise AEOError("Task run ownership changed before worker PID was recorded.")
                for item in task["runs"]:
                    if item.get("run_id") == run_id:
                        item["worker_pid"] = process.pid
                        break
                save_tasks(root, tasks)
                _write_json(state_path(root) / "runs" / f"{run_id}.json", record)

            worker_deadline = time.monotonic() + timeout
            cancel_path = state_path(root) / "cancel" / f"{run_id}.json"
            cancelled = False
            stop_confirmed = True
            status = "running"
            while process.poll() is None:
                if cancel_path.exists():
                    cancelled = True
                    stop_confirmed = _stop_direct_child(process)
                    status = "cancelled" if stop_confirmed else "interrupted"
                    cancel_path.unlink(missing_ok=True)
                    break
                remaining = worker_deadline - time.monotonic()
                if remaining <= 0:
                    stop_confirmed = _stop_direct_child(process)
                    status = "failed" if stop_confirmed else "interrupted"
                    break
                try:
                    process.wait(timeout=min(0.25, remaining))
                except subprocess.TimeoutExpired:
                    continue

            return_code = process.returncode if stop_confirmed else None
            if (
                process.poll() is not None
                and not cancelled
                and status not in {"failed", "interrupted"}
            ):
                status = "awaiting_verification" if return_code == 0 else "failed"
            stdout = _read_output_tail(stdout_stream)
            stderr = _read_output_tail(stderr_stream)
            if cancelled:
                detail = (
                    "Cancellation requested; direct worker process stopped."
                    if stop_confirmed
                    else "Cancellation requested; direct worker termination could not be confirmed."
                )
                stderr = (stderr + "\n" + detail)[-MAX_OUTPUT_CHARS:]
            elif time.monotonic() >= worker_deadline and status in {"failed", "interrupted"}:
                if stop_confirmed:
                    detail = f"Timed out after {timeout} seconds."
                else:
                    detail = f"Timed out after {timeout} seconds; "
                    detail += "direct worker termination unconfirmed."
                stderr = (stderr + "\n" + detail)[-MAX_OUTPUT_CHARS:]

            if (
                status == "awaiting_verification"
                and worker.get("adapter") in {"antigravity", "claude_code", "codex"}
                and return_code == 0
            ):
                from aeo.workers import antigravity, claude_code, codex

                parsers = {
                    "antigravity": antigravity.parse_result,
                    "claude_code": claude_code.parse_result,
                    "codex": codex.parse_result,
                }
                try:
                    normalized = parsers[worker["adapter"]](stdout)
                    record["normalized_result"] = normalized.to_dict()
                    if normalized.status != "success":
                        status = "failed"
                        stderr += "\nWorker reported FAILED status."
                except AEOError as exc:
                    status = "failed"
                    stderr += f"\nResult validation failed: {exc}"
            stdout = stdout[-MAX_OUTPUT_CHARS:]
            stderr = stderr[-MAX_OUTPUT_CHARS:]
    except OSError as exc:
        status, stdout, stderr, return_code = "failed", "", str(exc), None

    finished = utc_now()
    cancel_arrived_after_exit = False
    record.update(
        {
            "finished_at": finished,
            "status": status,
            "return_code": return_code,
            "stdout": stdout,
            "stderr": stderr,
        }
    )
    with _state_lock(root):
        tasks = load_tasks(root)
        task = next((item for item in tasks if item.get("id") == task_id), None)
        if task is None:
            raise AEOError(f"Task disappeared while worker was running: {task_id}")
        if task.get("active_run_id") != run_id:
            raise AEOError(f"Run ownership changed while worker was running: {run_id}")
        cancel_path = state_path(root) / "cancel" / f"{run_id}.json"
        if cancel_path.exists() and status not in {"cancelled", "interrupted"}:
            cancel_path.unlink(missing_ok=True)
            cancel_arrived_after_exit = True
            record["stderr"] = (
                record["stderr"] + "\nCancellation request arrived after the worker exited; "
                "the completed process result was retained."
            )[-MAX_OUTPUT_CHARS:]
        for item in task["runs"]:
            if item.get("run_id") == run_id:
                item.update(record)
                break
        task["status"], task["updated_at"] = status, finished
        task["active_run_id"] = None
        save_tasks(root, tasks)
        _write_json(state_path(root) / "runs" / f"{run_id}.json", record)
    from aeo.audit import record_audit_event

    if cancel_arrived_after_exit:
        record_audit_event(
            root,
            "worker.cancel.too_late",
            {"task_id": task_id, "run_id": run_id},
        )
    record_audit_event(
        root,
        "worker.run.finished",
        {"task_id": task_id, "run_id": run_id, "worker": worker_name, "status": status},
    )
    return record
