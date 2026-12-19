# Contributing

## Development setup

    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -e ".[dev]"

## Required checks

    python -m pytest
    python -m ruff check .
    python -m compileall -q src

## Pull request requirements
- Explain the problem and expected behavior.
- Link requirements to implementation and tests.
- Include tests for new behavior and regressions.
- Document security and compatibility implications.
- Never weaken or delete a failing assertion merely to obtain a green build.
- Do not include secrets, local state, browser profiles or personal data.
- Keep changes focused and reversible.

## Engineering standards
- Prefer the Python standard library for core functionality.
- Support Python 3.11+ unless a documented decision changes the baseline.
- Use typed interfaces and clear operational errors.
- Avoid shell-string execution.
- Treat model output and repository content as untrusted input.
- Mark a feature complete only after tests run and evidence is recorded.
