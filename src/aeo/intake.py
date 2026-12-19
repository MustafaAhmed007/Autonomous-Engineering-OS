"""Safe, provenance-preserving local project artifact intake.

The first intake slice intentionally supports local files only. Network URLs,
archives, repositories and image/PDF extraction require separate policy gates.
"""
from __future__ import annotations

import hashlib
import mimetypes
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aeo.core import AEOError, _read_json, _state_lock, _write_json, load_config, state_path

INTAKE_SCHEMA_VERSION = 1
DEFAULT_MAX_BYTES = 10 * 1024 * 1024
_ALLOWED_SUFFIXES = {
    ".md", ".txt", ".rst", ".json", ".yaml", ".yml", ".toml", ".py",
    ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".sql", ".pdf",
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".csv", ".xml",
}
_SAFE_ID = re.compile(r"^[a-f0-9]{16}$")


def _manifest_path(workspace: Path) -> Path:
    return state_path(workspace) / "intake" / "manifest.json"


def list_intake_artifacts(workspace: Path) -> list[dict[str, Any]]:
    """List metadata only; never returns artifact bytes or absolute source paths."""
    load_config(workspace)
    record = _read_json(_manifest_path(workspace), {"schema_version": INTAKE_SCHEMA_VERSION, "artifacts": []})
    if not isinstance(record, dict) or record.get("schema_version") != INTAKE_SCHEMA_VERSION:
        raise AEOError("Unsupported or invalid intake manifest.")
    artifacts = record.get("artifacts")
    if not isinstance(artifacts, list) or not all(isinstance(item, dict) for item in artifacts):
        raise AEOError("Invalid intake artifact collection.")
    return sorted(artifacts, key=lambda item: str(item.get("created_at", "")))


def ingest_local_file(
    workspace: Path,
    source: Path,
    *,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> dict[str, Any]:
    """Copy one approved local file into AEO's content-addressed intake store."""
    load_config(workspace)
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or not 1 <= max_bytes <= 100 * 1024 * 1024:
        raise AEOError("max_bytes must be between 1 and 104857600.")
    try:
        candidate = source.expanduser()
        if candidate.is_symlink():
            raise AEOError("Symbolic-link intake is not allowed.")
        resolved = candidate.resolve(strict=True)
        if not resolved.is_file():
            raise AEOError("Intake source must be a regular file.")
        suffix = resolved.suffix.lower()
        if suffix not in _ALLOWED_SUFFIXES:
            raise AEOError(f"Unsupported intake file type: {suffix or '(no extension)'}")
        size = resolved.stat().st_size
        if size < 1 or size > max_bytes:
            raise AEOError(f"Intake file size must be between 1 and {max_bytes} bytes.")
        payload = resolved.read_bytes()
    except AEOError:
        raise
    except OSError as exc:
        raise AEOError(f"Cannot read intake source: {exc}") from exc

    digest = hashlib.sha256(payload).hexdigest()
    artifact_id = digest[:16]
    now = datetime.now(UTC).isoformat()
    directory = state_path(workspace) / "intake" / "objects"
    destination = directory / f"{digest}{suffix}"
    metadata = {
        "artifact_id": artifact_id,
        "sha256": digest,
        "filename": resolved.name,
        "media_type": mimetypes.guess_type(resolved.name)[0] or "application/octet-stream",
        "size_bytes": len(payload),
        "suffix": suffix,
        "created_at": now,
        "source_kind": "local_file",
        "storage_path": str(destination.relative_to(state_path(workspace))),
    }

    with _state_lock(workspace.resolve()):
        artifacts = list_intake_artifacts(workspace)
        existing = next((item for item in artifacts if item.get("sha256") == digest), None)
        if existing:
            return {**existing, "created": False}
        directory.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            with destination.open("xb") as stream:
                stream.write(payload)
        manifest = _read_json(
            _manifest_path(workspace),
            {"schema_version": INTAKE_SCHEMA_VERSION, "artifacts": []},
        )
        if not isinstance(manifest, dict) or manifest.get("schema_version") != INTAKE_SCHEMA_VERSION:
            raise AEOError("Unsupported or invalid intake manifest.")
        entries = manifest.get("artifacts")
        if not isinstance(entries, list):
            raise AEOError("Invalid intake manifest artifact list.")
        entries.append(metadata)
        _write_json(_manifest_path(workspace), manifest)

    from aeo.audit import record_audit_event

    record_audit_event(
        workspace,
        "intake.local_file_added",
        {"artifact_id": artifact_id, "sha256": digest, "size_bytes": len(payload)},
    )
    return {**metadata, "created": True}


def read_intake_artifact(workspace: Path, artifact_id: str) -> bytes:
    """Read an artifact by its opaque ID after validating manifest and content hash."""
    if not isinstance(artifact_id, str) or not _SAFE_ID.fullmatch(artifact_id):
        raise AEOError("Invalid intake artifact id.")
    entries = list_intake_artifacts(workspace)
    metadata = next((item for item in entries if item.get("artifact_id") == artifact_id), None)
    if metadata is None:
        raise AEOError(f"Intake artifact not found: {artifact_id}")
    relative = Path(str(metadata.get("storage_path", "")))
    root = (state_path(workspace) / "intake" / "objects").resolve()
    target = (state_path(workspace) / relative).resolve()
    if root not in target.parents or target.is_symlink() or not target.is_file():
        raise AEOError("Intake artifact storage path is invalid.")
    try:
        payload = target.read_bytes()
    except OSError as exc:
        raise AEOError(f"Cannot read intake artifact: {exc}") from exc
    if hashlib.sha256(payload).hexdigest() != metadata.get("sha256"):
        raise AEOError("Intake artifact integrity check failed.")
    return payload
