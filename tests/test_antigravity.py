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


def test_parse_result_normalizes_actual_cli_json() -> None:
    result = antigravity.parse_result(
        '{"conversation_id":"abc","status":"SUCCESS","response":"AEO_OK",'
        '"duration_seconds":8.89,"num_turns":1,"usage":{"input_tokens":10,'
        '"output_tokens":2,"total_tokens":12}}'
    )
    assert result.provider == "antigravity"
    assert result.status == "success"
    assert result.response == "AEO_OK"
    assert result.conversation_id == "abc"
    assert result.num_turns == 1
    assert result.usage == {"input_tokens": 10, "output_tokens": 2, "total_tokens": 12}


@pytest.mark.parametrize(
    "output",
    [
        "",
        "not json",
        "[]",
        '{"response":"missing status"}',
        '{"status":"SUCCESS"}',
        '{"status":"SUCCESS","response":7}',
        '{"status":"UNKNOWN","response":"x"}',
        '{"status":"SUCCESS","response":"x","duration_seconds":-1}',
        '{"status":"SUCCESS","response":"x","num_turns":true}',
        '{"status":"SUCCESS","response":"x","usage":{"input_tokens":-1}}',
    ],
)
def test_parse_result_rejects_malformed_or_invalid_json(output: str) -> None:
    with pytest.raises(AEOError):
        antigravity.parse_result(output)


def test_parse_result_preserves_provider_failure() -> None:
    result = antigravity.parse_result('{"status":"FAILED","response":"worker failed"}')
    assert result.status == "failed"



def test_get_capabilities_declares_observed_cli_features() -> None:
    capabilities = antigravity.get_capabilities()
    assert capabilities.provider == "antigravity"
    assert capabilities.modes == ("plan", "accept-edits", "auto")
    assert capabilities.output_formats == ("text", "json", "stream-json")
    assert capabilities.supports_sandbox is True
    assert capabilities.supports_cancellation is False
    assert capabilities.reports_usage is True


def test_check_health_reports_missing_executable_without_claiming_auth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def missing(command: str) -> str:
        raise AEOError(f"Antigravity CLI executable not found on PATH: {command}")

    monkeypatch.setattr(antigravity, "resolve_executable", missing)
    health = antigravity.check_health()
    assert health.status == "missing_executable"
    assert health.provider == "antigravity"


def test_check_health_reports_available_cli_but_not_authentication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(antigravity, "resolve_executable", lambda command: "C:/tools/agy.exe")
    monkeypatch.setattr(antigravity, "get_version", lambda command: "1.5.9")
    health = antigravity.check_health()
    assert health.status == "ready"
    assert health.version == "1.5.9"
    assert "authentication was not checked" in health.detail
