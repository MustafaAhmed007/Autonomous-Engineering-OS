"""OpenAI Codex CLI adapter with read-only, approval-required defaults."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from aeo.core import AEOError
from aeo.workers.contracts import WorkerCapabilities, WorkerHealth, WorkerResult

VERSION_PATTERN = re.compile(r"(?<!\d)(\d+)\.(\d+)\.(\d+)(?!\d)")


@dataclass(frozen=True)
class CodexInvocation:
    executable: str
    args: tuple[str, ...]
    cwd: Path


def resolve_executable(command: str = "codex") -> str:
    executable = shutil.which(command)
    if not executable:
        raise AEOError(f"Codex CLI executable not found on PATH: {command}")
    return executable


def build_invocation(prompt: str, workspace: Path, *, command: str = "codex") -> CodexInvocation:
    if not prompt.strip():
        raise AEOError("Codex prompt must not be empty.")
    root = workspace.resolve()
    if not root.is_dir():
        raise AEOError(f"Codex workspace does not exist: {root}")
    executable = resolve_executable(command)
    return CodexInvocation(
        executable=executable,
        args=(
            "exec",
            "--json",
            "--sandbox",
            "read-only",
            "--ask-for-approval",
            "on-request",
            "--cd",
            str(root),
            prompt,
        ),
        cwd=root,
    )


def get_version(command: str = "codex", *, timeout_seconds: int = 10) -> str:
    executable = resolve_executable(command)
    try:
        result = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
            shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AEOError(f"Unable to inspect Codex CLI version: {exc}") from exc
    output = (result.stdout or result.stderr).strip()
    match = VERSION_PATTERN.search(output)
    if result.returncode != 0 or not match:
        raise AEOError(f"Codex --version failed or returned an unknown version: {output[-1000:]}")
    return ".".join(match.groups())


def get_capabilities(command: str = "codex") -> WorkerCapabilities:
    return WorkerCapabilities(
        provider="codex",
        modes=("read-only",),
        output_formats=("jsonl",),
        supports_sandbox=True,
        supports_cancellation=False,
        reports_usage=True,
    )


def check_health(command: str = "codex") -> WorkerHealth:
    checked_at = datetime.now(UTC).isoformat()
    try:
        executable = resolve_executable(command)
        version = get_version(command)
    except AEOError as exc:
        status = "missing_executable" if "not found on PATH" in str(exc) else "unavailable"
        return WorkerHealth(
            provider="codex", status=status, checked_at=checked_at, detail=str(exc)[:2000]
        )
    return WorkerHealth(
        provider="codex",
        status="ready",
        checked_at=checked_at,
        executable=executable,
        version=version,
        detail="Executable and version probe succeeded; authentication was not checked.",
    )


def parse_result(output: str) -> WorkerResult:
    if not isinstance(output, str) or not output.strip() or len(output) > 200_000:
        raise AEOError("Codex JSONL output is empty or exceeds the size limit.")
    events = []
    for line in output.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise AEOError(f"Codex returned invalid JSONL: {exc.msg}.") from exc
        if not isinstance(event, dict):
            raise AEOError("Every Codex JSONL event must be an object.")
        events.append(event)
    thread_id = None
    response_parts = []
    usage = None
    status = "failed"
    for event in events:
        event_type = event.get("type")
        if event_type == "thread.started":
            thread_id = event.get("thread_id")
        elif event_type == "item.completed":
            item = event.get("item")
            if isinstance(item, dict) and item.get("type") == "agent_message":
                message = item.get("text")
                if isinstance(message, str):
                    response_parts.append(message)
        elif event_type == "turn.completed":
            status = "success"
            usage_payload = event.get("usage")
            if isinstance(usage_payload, dict):
                usage = {}
                for source, target in (
                    ("input_tokens", "input_tokens"),
                    ("output_tokens", "output_tokens"),
                    ("reasoning_output_tokens", "thinking_tokens"),
                    ("cached_input_tokens", "cache_read_tokens"),
                ):
                    value = usage_payload.get(source)
                    if value is not None:
                        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                            raise AEOError(f"Codex usage.{source} must be a non-negative integer.")
                        usage[target] = value
        elif event_type == "turn.failed" or event_type == "error":
            status = "failed"
    if status == "failed" and not any(event.get("type") == "turn.failed" for event in events):
        raise AEOError("Codex JSONL stream has no successful turn.completed event.")
    if thread_id is not None and (not isinstance(thread_id, str) or len(thread_id) > 256):
        raise AEOError("Codex thread_id must be a string of at most 256 characters.")
    return WorkerResult(
        provider="codex",
        status=status,
        response="\n".join(response_parts)[:200_000],
        conversation_id=thread_id,
        usage=usage,
    )
