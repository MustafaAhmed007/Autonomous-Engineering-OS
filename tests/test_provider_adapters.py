from pathlib import Path

import pytest

from aeo.core import AEOError
from aeo.workers import claude_code, codex


@pytest.mark.parametrize(
    ("module", "command", "expected"),
    [
        (
            claude_code,
            "claude",
            ("--print", "inspect safely", "--permission-mode", "plan", "--output-format", "json"),
        ),
        (
            codex,
            "codex",
            ("exec", "--json", "--sandbox", "read-only", "--ask-for-approval", "on-request"),
        ),
    ],
)
def test_worker_invocations_are_noninteractive_and_conservative(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    command: str,
    expected: tuple[str, ...],
) -> None:
    monkeypatch.setattr(module, "resolve_executable", lambda value: f"C:/tools/{command}.exe")
    invocation = module.build_invocation("inspect safely", tmp_path)
    assert invocation.executable == f"C:/tools/{command}.exe"
    assert invocation.args[: len(expected)] == expected
    assert "--dangerously-skip-permissions" not in invocation.args
    assert "--dangerously-bypass-approvals-and-sandbox" not in invocation.args
    assert invocation.cwd == tmp_path.resolve()


def test_claude_code_parser_normalizes_success_and_usage() -> None:
    result = claude_code.parse_result(
        '{"type":"result","subtype":"success","result":"Plan ready","session_id":"s1",'
        '"duration_ms":1200,"num_turns":2,"usage":{"input_tokens":10,"output_tokens":5}}'
    )
    assert result.provider == "claude_code"
    assert result.status == "success"
    assert result.response == "Plan ready"
    assert result.conversation_id == "s1"
    assert result.duration_seconds == 1.2
    assert result.usage == {"input_tokens": 10, "output_tokens": 5}


def test_claude_code_parser_preserves_failure() -> None:
    result = claude_code.parse_result(
        '{"type":"result","subtype":"error","result":"permission denied"}'
    )
    assert result.status == "failed"


def test_claude_code_parser_rejects_malformed_payload() -> None:
    with pytest.raises(AEOError):
        claude_code.parse_result('{"subtype":"success","result":7}')


def test_codex_parser_normalizes_jsonl_success_and_usage() -> None:
    output = (
        '{"type":"thread.started","thread_id":"thread-1"}\n'
        '{"type":"item.completed","item":{"type":"agent_message","text":"Plan ready"}}\n'
        '{"type":"turn.completed","usage":{"input_tokens":20,"output_tokens":7,'
        '"reasoning_output_tokens":2,"cached_input_tokens":3}}'
    )
    result = codex.parse_result(output)
    assert result.provider == "codex"
    assert result.status == "success"
    assert result.response == "Plan ready"
    assert result.conversation_id == "thread-1"
    assert result.usage == {
        "input_tokens": 20,
        "output_tokens": 7,
        "thinking_tokens": 2,
        "cache_read_tokens": 3,
    }


def test_codex_parser_rejects_missing_terminal_success_event() -> None:
    with pytest.raises(AEOError, match="no successful turn.completed"):
        codex.parse_result('{"type":"thread.started","thread_id":"thread-1"}')


def test_codex_parser_preserves_failed_turn() -> None:
    result = codex.parse_result('{"type":"turn.failed","error":{"message":"failed"}}')
    assert result.status == "failed"


def test_codex_parser_rejects_invalid_jsonl() -> None:
    with pytest.raises(AEOError, match="invalid JSONL"):
        codex.parse_result("not-json")
