"""Provider-neutral worker result contract and validation."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from typing import Any

MAX_RESULT_CHARS = 200_000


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
        raise ValueError(
            "Antigravity JSON response must contain a string response field."
        )

    conversation_id = payload.get("conversation_id")
    if conversation_id is not None and (
        not isinstance(conversation_id, str) or len(conversation_id) > 256
    ):
        raise ValueError(
            "Antigravity conversation_id must be a string of at most 256 characters."
        )

    duration = payload.get("duration_seconds")
    if duration is not None and (
        isinstance(duration, bool)
        or not isinstance(duration, (int, float))
        or not math.isfinite(duration)
        or duration < 0
    ):
        raise ValueError(
            "Antigravity duration_seconds must be a finite non-negative number."
        )

    turns = payload.get("num_turns")
    if turns is not None and (
        isinstance(turns, bool) or not isinstance(turns, int) or turns < 0
    ):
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
                    raise ValueError(
                        f"Antigravity usage.{key} must be a non-negative integer."
                    )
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
