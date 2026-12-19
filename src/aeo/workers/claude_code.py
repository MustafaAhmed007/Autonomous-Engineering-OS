"""Claude Code CLI adapter with conservative print-mode defaults."""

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
class ClaudeInvocation:
    executable: str
    args: tuple[str, ...]
    cwd: Path


def resolve_executable(command: str = "claude") -> str:
    executable = shutil.which(command)
    if not executable:
        raise AEOError(f"Claude Code executable not found on PATH: {command}")
    return executable


def build_invocation(
    prompt: str, workspace: Path, *, command: str = "claude", mode: str = "plan"
) -> ClaudeInvocation:
    if not prompt.strip():
        raise AEOError("Claude Code prompt must not be empty.")
    root = workspace.resolve()
    if not root.is_dir():
        raise AEOError(f"Claude Code workspace does not exist: {root}")
    if mode not in {"plan", "acceptEdits", "auto", "default"}:
        raise AEOError(f"Unsupported Claude Code permission mode: {mode}")
    executable = resolve_executable(command)
    return ClaudeInvocation(
        executable=executable,
        args=("--print", prompt, "--permission-mode", mode, "--output-format", "json"),
        cwd=root,
    )


def get_version(command: str = "claude", *, timeout_seconds: int = 10) -> str:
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
        raise AEOError(f"Unable to inspect Claude Code version: {exc}") from exc
    output = (result.stdout or result.stderr).strip()
    match = VERSION_PATTERN.search(output)
    if result.returncode != 0 or not match:
        raise AEOError(
            f"Claude Code --version failed or returned an unknown version: {output[-1000:]}"
        )
    return ".".join(match.groups())


def get_capabilities(command: str = "claude") -> WorkerCapabilities:
    return WorkerCapabilities(
        provider="claude_code",
        modes=("plan", "acceptEdits", "auto", "default"),
        output_formats=("text", "json", "stream-json"),
        supports_sandbox=False,
        supports_cancellation=False,
        reports_usage=True,
    )


def check_health(command: str = "claude") -> WorkerHealth:
    checked_at = datetime.now(UTC).isoformat()
    try:
        executable = resolve_executable(command)
        version = get_version(command)
    except AEOError as exc:
        status = "missing_executable" if "not found on PATH" in str(exc) else "unavailable"
        return WorkerHealth(
            provider="claude_code", status=status, checked_at=checked_at, detail=str(exc)[:2000]
        )
    return WorkerHealth(
        provider="claude_code",
        status="ready",
        checked_at=checked_at,
        executable=executable,
        version=version,
        detail="Executable and version probe succeeded; authentication was not checked.",
    )


def check_authentication(command: str = "claude", *, timeout_seconds: int = 15) -> WorkerHealth:
    """Use Claude Code's documented read-only auth status command."""
    checked_at = datetime.now(UTC).isoformat()
    try:
        executable = resolve_executable(command)
        result = subprocess.run(
            [executable, "auth", "status"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
            shell=False,
        )
    except (AEOError, OSError, subprocess.TimeoutExpired) as exc:
        return WorkerHealth(
            provider="claude_code",
            status="unavailable",
            checked_at=checked_at,
            detail=str(exc)[:2000],
        )
    try:
        payload = json.loads(result.stdout or "")
    except json.JSONDecodeError:
        payload = None
    if not isinstance(payload, dict):
        return WorkerHealth(
            provider="claude_code",
            status="unavailable",
            checked_at=checked_at,
            executable=executable,
            detail="Authentication status response was not valid JSON object data.",
        )
    logged_in = result.returncode == 0 and payload.get("authMethod", "unknown") != "none"
    return WorkerHealth(
        provider="claude_code",
        status="ready" if logged_in else "unauthenticated",
        checked_at=checked_at,
        executable=executable,
        detail=(
            "Authentication confirmed by CLI."
            if logged_in
            else "CLI did not confirm an authenticated session; response details omitted."
        ),
    )


def parse_result(output: str) -> WorkerResult:
    if not isinstance(output, str) or not output.strip() or len(output) > 200_000:
        raise AEOError("Claude Code JSON output is empty or exceeds the size limit.")
    try:
        payload = json.loads(output)
    except json.JSONDecodeError as exc:
        raise AEOError(f"Claude Code returned invalid JSON: {exc.msg}.") from exc
    if not isinstance(payload, dict):
        raise AEOError("Claude Code JSON response must be an object.")
    subtype = payload.get("subtype")
    if subtype not in {"success", "error"}:
        raise AEOError("Claude Code JSON response has missing or unsupported subtype.")
    response = payload.get("result", "")
    if not isinstance(response, str):
        raise AEOError("Claude Code result must be a string.")
    usage_payload = payload.get("usage")
    usage = None
    if usage_payload is not None:
        if not isinstance(usage_payload, dict):
            raise AEOError("Claude Code usage must be an object.")
        usage = {}
        for source, target in (
            ("input_tokens", "input_tokens"),
            ("output_tokens", "output_tokens"),
            ("cache_read_input_tokens", "cache_read_tokens"),
        ):
            value = usage_payload.get(source)
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    raise AEOError(f"Claude Code usage.{source} must be a non-negative integer.")
                usage[target] = value
    session_id = payload.get("session_id")
    if session_id is not None and (not isinstance(session_id, str) or len(session_id) > 256):
        raise AEOError("Claude Code session_id must be a string of at most 256 characters.")
    turns = payload.get("num_turns")
    if turns is not None and (isinstance(turns, bool) or not isinstance(turns, int) or turns < 0):
        raise AEOError("Claude Code num_turns must be a non-negative integer.")
    duration_ms = payload.get("duration_ms")
    if duration_ms is not None and (
        isinstance(duration_ms, bool)
        or not isinstance(duration_ms, (int, float))
        or duration_ms < 0
    ):
        raise AEOError("Claude Code duration_ms must be a non-negative number.")
    return WorkerResult(
        provider="claude_code",
        status="success" if subtype == "success" else "failed",
        response=response[:200_000],
        conversation_id=session_id,
        duration_seconds=(float(duration_ms) / 1000) if duration_ms is not None else None,
        num_turns=turns,
        usage=usage,
    )
