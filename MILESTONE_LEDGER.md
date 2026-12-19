# Milestone Ledger

| Milestone | Status | Evidence | Blockers |
|---|---|---|---|
| M0 repository creation | Complete | Public repository and Apache-2.0 license verified | None |
| M0 machine audit | Pending | User has supplied Windows 11 / PowerShell 5.1 / Python environment context; current full hardware and dependency audit not yet captured | Run the documented M0 audit |
| M1 foundation | Complete | User-reported Windows acceptance on commit `46148cd79f24896587d85f08b300f9072a7ccac8`: Ruff format (12 files), Ruff lint, pytest (12 passed), and compileall all passed. GitHub Actions CI run `50484255454` for the same commit: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation. PR #1 remains open and unmerged. Recovery uses conservative PID liveness checks; PID reuse and descendant-process containment remain documented limitations. | None for M1; limitations remain tracked for later hardening |
| M2 worker adapters | In progress | User-reported Windows acceptance on `36daed5`: compileall clean, pytest 32 passed, Ruff lint and format checks passed (16 files formatted), clean working tree. CI run `50486138818` passed all 8 jobs on that commit. Since then, provider-neutral capability/health contracts, Antigravity/Claude Code/Codex capability and health probes, Claude Code JSON adapter, Codex JSONL adapter, conservative plan/read-only invocation defaults, normalized provider parsing, and run evidence version/capability metadata have been implemented. CI run `50487165997` exposed two malformed Codex JSONL test fixtures (51 passed, 2 failed); corrected. CI run `50487218900` passed tests but Ruff lint found line-length violations; corrected. CI run `50487296964` passed tests/lint but Ruff formatting found seven files requiring formatting; corrected. Latest commit `4e5fa5167f6bfd378024d84d4a04827b011b7c39`: user-reported Windows acceptance passed compileall, 53 pytest tests, Ruff lint, Ruff format (20 files), and clean working tree. GitHub Actions run `50487778347` passed all 8 Windows/Linux × Python 3.11–3.14 jobs, including tests, lint, format and compile. | Perform live harmless Claude Code/Codex smoke tests on the target Windows machine; verify authentication probes and result parsing against installed CLIs |
| M3 engineering workflow | Not started | — | M1/M2 |
| M4 browser/desktop | Not started | — | Select and verify integrations |
| M5 release | Not started | — | Previous milestones |

## Evidence rules
- Complete means the listed acceptance evidence exists and has been inspected.
- In progress means implementation exists but acceptance is incomplete.
- Blocked means a dependency or safety issue prevents progress.
- Never infer a passing test from source inspection or an agent statement.
- Record command, environment, exit code, date, and log path for every test run.
- User-reported local results are labelled as user-reported until CI logs or reproducible local logs are attached.
- CI run 50485237710 failed on all 8 matrix jobs because the Antigravity orchestration test reached a generic PATH pre-check before the mocked adapter executable; fixed by resolving the executable inside the generic-worker branch. CI run 50485743125 exposed an E501 fixture line, fixed in `387924c`. Current-head CI run `50486138818` then passed all 8 matrix jobs on commit `36daed5`.
- Recovery never auto-retries or marks a task complete. A human-reviewed retry records a rationale and still requires separate RUN approval. PID liveness is not a security boundary and does not prove descendant processes have stopped.

- User-reported Windows acceptance on `36daed5`: `python -m compileall -q src` exited cleanly; `python -m pytest` reported 32 passed; `python -m ruff check .` passed; `python -m ruff format --check .` reported 16 files already formatted; `git status --short` was empty.
- Commits after `36daed5` add `WorkerCapabilities`, `WorkerHealth`, Antigravity capability declarations and an executable/version availability probe. The probe deliberately does not claim authentication status. These changes are not yet validated by CI or user Windows execution.

- Provider CLI behavior is grounded in official CLI references inspected 2026-12-19: Claude Code print mode, JSON output, permission modes and `auth status`; Codex `exec --json`, `--sandbox read-only`, `--ask-for-approval on-request`, and `login status`. No live Claude Code or Codex execution has yet been claimed.
- Current feature-branch head `4e5fa51` has passed Windows quality acceptance and the complete 8-job CI matrix. Live Claude Code and Codex smoke tests remain outstanding; therefore M2 remains in progress. A read-only Codex sandbox is not an AEO security boundary; AEO still does not claim secure sandboxing.
