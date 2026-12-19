"""Append-only, hash-chained workspace audit events."""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from aeo.core import AEOError, state_path, utc_now

AUDIT_FILE = "audit.jsonl"
GENESIS = "0" * 64


@contextmanager
def _audit_lock(workspace: Path) -> Iterator[None]:
    lock_path = state_path(workspace) / ".audit.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+b") as stream:
        deadline = time.monotonic() + 10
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
                    raise AEOError("Timed out waiting for the audit log lock.") from None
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


def _event_hash(event: dict[str, Any]) -> str:
    payload = json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def record_audit_event(
    workspace: Path, event_type: str, details: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Append a bounded metadata-only event; callers must not pass prompts or secrets."""
    if not event_type or len(event_type) > 80:
        raise AEOError("Audit event type must contain 1-80 characters.")
    safe_details = details or {}
    if not isinstance(safe_details, dict):
        raise AEOError("Audit event details must be an object.")
    encoded = json.dumps(safe_details, ensure_ascii=True)
    if len(encoded) > 2000:
        raise AEOError("Audit event details exceed the 2000-character limit.")
    root = workspace.resolve()
    path = state_path(root) / AUDIT_FILE
    with _audit_lock(root):
        integrity = verify_audit_log(root)
        if not integrity["valid"]:
            raise AEOError("Audit log integrity check failed; refusing to append.")
        previous = GENESIS
        if path.exists():
            lines = path.read_text(encoding="utf-8").splitlines()
            if lines:
                try:
                    previous = json.loads(lines[-1])["event_hash"]
                except (json.JSONDecodeError, KeyError, TypeError) as exc:
                    raise AEOError("Audit log tail is invalid; refusing to append.") from exc
        event = {
            "sequence": len(lines) + 1 if path.exists() else 1,
            "timestamp": utc_now(),
            "event_type": event_type,
            "details": safe_details,
            "previous_hash": previous,
        }
        event["event_hash"] = _event_hash(event)
        with path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(event, sort_keys=True) + "\n")
            stream.flush()
        return event


def list_audit_events(workspace: Path, limit: int = 100) -> list[dict[str, Any]]:
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise AEOError("Audit limit must be between 1 and 1000.")
    path = state_path(workspace) / AUDIT_FILE
    if not path.exists():
        return []
    try:
        events = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line
        ]
    except (OSError, json.JSONDecodeError) as exc:
        raise AEOError(f"Cannot read audit log: {exc}") from exc
    return events[-limit:]


def verify_audit_log(workspace: Path) -> dict[str, Any]:
    path = state_path(workspace) / AUDIT_FILE
    if not path.exists():
        return {"valid": True, "events": 0, "last_hash": GENESIS}
    previous = GENESIS
    count = 0
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        for expected_sequence, line in enumerate(lines, start=1):
            event = json.loads(line)
            claimed_hash = event.pop("event_hash")
            if event.get("sequence") != expected_sequence or event.get("previous_hash") != previous:
                return {
                    "valid": False,
                    "events": count,
                    "error": f"Chain mismatch at event {expected_sequence}.",
                }
            calculated = _event_hash(event)
            if claimed_hash != calculated:
                return {
                    "valid": False,
                    "events": count,
                    "error": f"Hash mismatch at event {expected_sequence}.",
                }
            previous = claimed_hash
            count += 1
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        return {"valid": False, "events": count, "error": f"Invalid audit log: {exc}"}
    return {"valid": True, "events": count, "last_hash": previous}
