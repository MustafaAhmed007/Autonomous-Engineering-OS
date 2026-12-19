"""Google Antigravity CLI adapter.

The adapter only constructs and inspects invocations. It never enables AEO
execution, grants Antigravity permissions, or bypasses Antigravity safeguards.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from aeo.core import AEOError
from aeo.workers.contracts import (
    WorkerCapabilities,
    WorkerHealth,
    WorkerResult,
    parse_antigravity_json,
)

SUPPORTED_OUTPUT_FORMATS = {"text", "json", "stream-json"}
SUPPORTED_MODES = {"plan", "accept-edits", "auto"}
VERSION_PATTERN = re.compile(r"(?<!\d)(\d+)\.(\d+)\.(\d+)(?!\d)")


@dataclass(frozen=True)
class AntigravityInvocation:
    """Validated command details for one Antigravity print-mode run."""

    executable: str
    args: tuple[str, ...]
    cwd: Path
    mode: str
    output_format: str


def resolve_executable(command: str = "agy") -> str:
    """Resolve the Antigravity executable without invoking a shell."""
    executable = shutil.which(command)
    if not executable:
        raise AEOError(f"Antigravity CLI executable not found on PATH: {command}")
    return executable


def get_version(command: str = "agy", *, timeout_seconds: int = 10) -> str:
    """Return the installed CLI version using its documented --version flag."""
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
        raise AEOError(f"Unable to inspect Antigravity CLI version: {exc}") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()[-2000:]
        raise AEOError(f"Antigravity --version failed ({result.returncode}): {detail}")
    output = (result.stdout or result.stderr).strip()
    match = VERSION_PATTERN.search(output)
    if not match:
        raise AEOError(f"Unrecognized Antigravity version output: {output!r}")
    return ".".join(match.groups())


def build_invocation(
    prompt: str,
    workspace: Path,
    *,
    command: str = "agy",
    mode: str = "plan",
    output_format: str = "json",
    sandbox: bool = False,
) -> AntigravityInvocation:
    """Build a print-mode invocation using flags observed in agy --help.

    Plan mode is the safe default. accept-edits and auto must be selected
    explicitly in worker configuration. This function never adds the
    dangerous permission-bypass flag.
    """
    if not prompt.strip():
        raise AEOError("Antigravity prompt must not be empty.")
    if mode not in SUPPORTED_MODES:
        raise AEOError(f"Unsupported Antigravity mode: {mode}")
    if output_format not in SUPPORTED_OUTPUT_FORMATS:
        raise AEOError(f"Unsupported Antigravity output format: {output_format}")
    root = workspace.resolve()
    if not root.is_dir():
        raise AEOError(f"Antigravity workspace does not exist: {root}")

    args = ["--print", prompt, "--output-format", output_format, "--mode", mode]
    if sandbox:
        args.append("--sandbox")
    return AntigravityInvocation(
        executable=resolve_executable(command),
        args=tuple(args),
        cwd=root,
        mode=mode,
        output_format=output_format,
    )


def parse_result(output: str) -> WorkerResult:
    """Normalize and validate one Antigravity JSON print-mode response."""
    try:
        return parse_antigravity_json(output)
    except ValueError as exc:
        raise AEOError(str(exc)) from exc



def get_capabilities(command: str = "agy") -> WorkerCapabilities:
    """Return capabilities observed in the Antigravity CLI help output."""
    return WorkerCapabilities(
        provider="antigravity",
        modes=("plan", "accept-edits", "auto"),
        output_formats=("text", "json", "stream-json"),
        supports_sandbox=True,
        supports_cancellation=False,
        reports_usage=True,
    )


def check_health(command: str = "agy") -> WorkerHealth:
    """Check executable/version availability without claiming authentication."""
    try:
        executable = resolve_executable(command)
    except AEOError as exc:
        return WorkerHealth(
            provider="antigravity",
            status="missing_executable",
            checked_at=__import__("datetime").datetime.now(
                __import__("datetime").UTC
            ).isoformat(),
            detail=str(exc)[:2_000],
        )
    try:
        version = get_version(command)
    except AEOError as exc:
        return WorkerHealth(
            provider="antigravity",
            status="unavailable",
            checked_at=__import__("datetime").datetime.now(
                __import__("datetime").UTC
            ).isoformat(),
            executable=executable,
            detail=str(exc)[:2_000],
        )
    from datetime import UTC, datetime

    return WorkerHealth(
        provider="antigravity",
        status="ready",
        checked_at=datetime.now(UTC).isoformat(),
        executable=executable,
        version=version,
        detail="Executable and version probe succeeded; authentication was not checked.",
    )
