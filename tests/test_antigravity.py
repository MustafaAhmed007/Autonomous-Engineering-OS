from pathlib import Path

import pytest

from aeo.core import AEOError
from aeo.workers import antigravity


def test_build_invocation_uses_documented_print_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(antigravity, "resolve_executable", lambda command: "C:/tools/agy.exe")
    invocation = antigravity.build_invocation("Inspect this project", tmp_path)
    assert invocation.executable == "C:/tools/agy.exe"
    assert invocation.args == (
        "--print",
        "Inspect this project",
        "--output-format",
        "json",
        "--mode",
        "plan",
    )
    assert invocation.cwd == tmp_path.resolve()
    assert "--dangerously-skip-permissions" not in invocation.args


def test_build_invocation_can_explicitly_select_edit_mode_and_sandbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(antigravity, "resolve_executable", lambda command: "agy")
    invocation = antigravity.build_invocation(
        "Make a small change", tmp_path, mode="accept-edits", sandbox=True
    )
    assert invocation.mode == "accept-edits"
    assert invocation.args[-1] == "--sandbox"


@pytest.mark.parametrize("prompt", ["", "   "])
def test_build_invocation_rejects_empty_prompt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, prompt: str
) -> None:
    monkeypatch.setattr(antigravity, "resolve_executable", lambda command: "agy")
    with pytest.raises(AEOError, match="prompt must not be empty"):
        antigravity.build_invocation(prompt, tmp_path)


def test_build_invocation_rejects_unknown_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(antigravity, "resolve_executable", lambda command: "agy")
    with pytest.raises(AEOError, match="Unsupported Antigravity mode"):
        antigravity.build_invocation("prompt", tmp_path, mode="unsafe")


def test_build_invocation_rejects_unknown_output_format(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(antigravity, "resolve_executable", lambda command: "agy")
    with pytest.raises(AEOError, match="Unsupported Antigravity output format"):
        antigravity.build_invocation("prompt", tmp_path, output_format="yaml")


def test_version_parser_uses_actual_cli_version_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Completed:
        returncode = 0
        stdout = "1.5.9\\n"
        stderr = ""

    monkeypatch.setattr(antigravity, "resolve_executable", lambda command: "agy")
    monkeypatch.setattr(antigravity.subprocess, "run", lambda *args, **kwargs: Completed())
    assert antigravity.get_version() == "1.5.9"
