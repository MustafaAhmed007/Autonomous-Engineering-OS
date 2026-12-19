"""Tests for safe local project artifact intake."""
import hashlib
from pathlib import Path

import pytest

from aeo.core import AEOError, init_workspace
from aeo.intake import ingest_local_file, list_intake_artifacts, read_intake_artifact


def test_local_file_intake_round_trip_and_audit(tmp_path: Path):
    workspace = tmp_path / "workspace"
    init_workspace(workspace)
    source = tmp_path / "brief.md"
    source.write_text("# Project\nBuild a useful tool.\n", encoding="utf-8")

    result = ingest_local_file(workspace, source)
    assert result["created"] is True
    assert result["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert read_intake_artifact(workspace, result["artifact_id"]) == source.read_bytes()
    assert list_intake_artifacts(workspace)[0]["filename"] == "brief.md"
    assert "source_path" not in result


def test_duplicate_content_is_idempotent(tmp_path: Path):
    workspace = tmp_path / "workspace"
    init_workspace(workspace)
    first = tmp_path / "one.txt"
    second = tmp_path / "two.txt"
    first.write_text("same content", encoding="utf-8")
    second.write_text("same content", encoding="utf-8")

    created = ingest_local_file(workspace, first)
    duplicate = ingest_local_file(workspace, second)
    assert created["created"] is True
    assert duplicate["created"] is False
    assert len(list_intake_artifacts(workspace)) == 1


@pytest.mark.parametrize("filename", ["script.exe", "payload.zip", "no_extension"])
def test_unsupported_file_types_are_rejected(tmp_path: Path, filename: str):
    workspace = tmp_path / "workspace"
    init_workspace(workspace)
    source = tmp_path / filename
    source.write_text("not accepted", encoding="utf-8")
    with pytest.raises(AEOError, match="Unsupported intake file type"):
        ingest_local_file(workspace, source)


def test_size_limit_and_empty_file_are_rejected(tmp_path: Path):
    workspace = tmp_path / "workspace"
    init_workspace(workspace)
    source = tmp_path / "large.txt"
    source.write_text("12345", encoding="utf-8")
    with pytest.raises(AEOError, match="file size"):
        ingest_local_file(workspace, source, max_bytes=4)
    source.write_text("", encoding="utf-8")
    with pytest.raises(AEOError, match="file size"):
        ingest_local_file(workspace, source)


def test_artifact_tampering_is_detected(tmp_path: Path):
    workspace = tmp_path / "workspace"
    init_workspace(workspace)
    source = tmp_path / "brief.md"
    source.write_text("original", encoding="utf-8")
    result = ingest_local_file(workspace, source)
    stored = workspace / ".aeo" / result["storage_path"]
    stored.write_text("tampered", encoding="utf-8")
    with pytest.raises(AEOError, match="integrity"):
        read_intake_artifact(workspace, result["artifact_id"])


def test_symlink_intake_is_rejected_when_supported(tmp_path: Path):
    workspace = tmp_path / "workspace"
    init_workspace(workspace)
    source = tmp_path / "real.md"
    source.write_text("content", encoding="utf-8")
    link = tmp_path / "link.md"
    try:
        link.symlink_to(source)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable in this environment.")
    with pytest.raises(AEOError, match="Symbolic-link"):
        ingest_local_file(workspace, link)
