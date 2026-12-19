"""Provider-neutral worker result contract and validation."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from typing import Any

MAX_RESULT_CHARS = 200_000
HEALTH_STATES = {"ready", "missing_executable", "unauthenticated", "unavailable", "unknown"}


@dataclass(frozen=True)
class WorkerCapabilities:
    """Declared worker features; declarations are not proof of enforcement."""

    provider: str
    version: str | None = None
    modes: tuple[str, ...] = ()
    output_formats: tuple[str, ...] = ()
    supports_sandbox: bool = False
    supports_cancellation: bool = False
    reports_usage: bool = False

    def __post_init__(self) -> None:
        if not self.provider.strip():
            raise ValueError("Worker capability provider must not be empty.")
        if self.version is not None and len(self.version) > 128:
            raise ValueError("Worker capability version exceeds 128 characters.")
        if any(not item.strip() for item in (*self.modes, *self.output_formats)):
            raise ValueError("Worker modes and output formats must not contain empty values.")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class WorkerHealth:
    """Point-in-time adapter health; it does not imply execution is authorized."""

    provider: str
    status: str
    checked_at: str
    executable: str | None = None
    version: str | None = None
    detail: str = ""

    def __post_init__(self) -> None:
        if not self.provider.strip():
            raise ValueError("Worker health provider must not be empty.")
        if self.status not in HEALTH_STATES:
            raise ValueError(f"Unsupported worker health status: {self.status}")
        if not self.checked_at.strip():
            raise ValueError("Worker health checked_at must not be empty.")
        if len(self.detail) > 2_000:
            raise ValueError("Worker health detail exceeds 2000 characters.")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class WorkerResult:
    """Normalized, bounded result returned by a worker adapter."""

    provider: str
    status: str
    response: str
    conversation_id: str | None = None
    duration_seconds: float | None = None
    num_turns: int | None = None
    usage: dict[str, int] | None = None
    schema_version: int = 1

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def parse_antigravity_json(output: str) -> WorkerResult:
    """Validate Antigravity print-mode JSON; never infer success from exit code."""
    if not isinstance(output, str) or not output.strip():
        raise ValueError("Antigravity returned empty JSON output.")
    if len(output) > MAX_RESULT_CHARS:
        raise ValueError("Antigravity JSON output exceeds the 200000-character limit.")
    try:
        payload = json.loads(output)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Antigravity returned invalid JSON: {exc.msg}.") from exc
    if not isinstance(payload, dict):
        raise ValueError("Antigravity JSON response must be an object.")

    status = payload.get("status")
    if status not in {"SUCCESS", "FAILED"}:
        raise ValueError("Antigravity JSON response has missing or unsupported status.")
    response = payload.get("response")
    if not isinstance(response, str):
        raise ValueError("Antigravity JSON response must contain a string response field.")

    conversation_id = payload.get("conversation_id")
    if conversation_id is not None and (
        not isinstance(conversation_id, str) or len(conversation_id) > 256
    ):
        raise ValueError("Antigravity conversation_id must be a string of at most 256 characters.")

    duration = payload.get("duration_seconds")
    if duration is not None and (
        isinstance(duration, bool)
        or not isinstance(duration, (int, float))
        or not math.isfinite(duration)
        or duration < 0
    ):
        raise ValueError("Antigravity duration_seconds must be a finite non-negative number.")

    turns = payload.get("num_turns")
    if turns is not None and (isinstance(turns, bool) or not isinstance(turns, int) or turns < 0):
        raise ValueError("Antigravity num_turns must be a non-negative integer.")

    usage_payload = payload.get("usage")
    usage: dict[str, int] | None = None
    if usage_payload is not None:
        if not isinstance(usage_payload, dict):
            raise ValueError("Antigravity usage must be an object.")
        usage = {}
        for key in (
            "input_tokens",
            "output_tokens",
            "thinking_tokens",
            "cache_read_tokens",
            "total_tokens",
        ):
            value = usage_payload.get(key)
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    raise ValueError(f"Antigravity usage.{key} must be a non-negative integer.")
                usage[key] = value

    return WorkerResult(
        provider="antigravity",
        status="success" if status == "SUCCESS" else "failed",
        response=response[:MAX_RESULT_CHARS],
        conversation_id=conversation_id,
        duration_seconds=float(duration) if duration is not None else None,
        num_turns=turns,
        usage=usage,
    )
