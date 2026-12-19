# Milestone Ledger

| Milestone | Status | Evidence | Blockers |
|---|---|---|---|
| M0 repository creation | Complete | Public repository and Apache-2.0 license verified | None |
| M0 machine audit | Pending | User has supplied Windows 11 / PowerShell 5.1 / Python environment context; current full hardware and dependency audit not yet captured | Run the documented M0 audit |
| M1 foundation | Complete | User-reported Windows acceptance on commit `46148cd79f24896587d85f08b300f9072a7ccac8`: Ruff format (12 files), Ruff lint, pytest (12 passed), and compileall all passed. GitHub Actions CI run `50484255454` for the same commit: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation. PR #1 remains open and unmerged. Recovery uses conservative PID liveness checks; PID reuse and descendant-process containment remain documented limitations. | None for M1; limitations remain tracked for later hardening |
| M2 worker adapters | In progress | Current branch head `a26fd50a54a2f0d5345b91af63505d3fbc494306`. User-reported Windows acceptance: `python -m compileall -q src` clean; `python -m pytest` 53 passed in 2.94s; `python -m ruff check .` passed; `python -m ruff format --check .` reported 20 files already formatted; `git status --short` empty. User-reported Codex CLI `0.172.0` smoke test using `codex exec --json --sandbox read-only --cd .` returned exact `AEO_CODEX_SMOKE_OK`; `codex exec --help` confirms supported flags and does not include the previously attempted `--ask-for-approval` flag. GitHub Actions run `50488124393` for `a26fd50`: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation. Antigravity 1.5.9 harmless JSON smoke previously returned `SUCCESS` and exact expected response. Claude Code `2.1.346` is installed but user-reported `claude auth status` returned `loggedIn: false`; harmless print-mode smoke returned `no_credential` / `Please run /login`. Claude live smoke is blocked by authentication and has not passed. | Authenticate Claude Code normally and rerun its harmless plan-only smoke test; do not share credentials or tokens |
| M3 engineering workflow | In progress | Added `src/aeo/planning.py` and `tests/test_planning.py` on commits `de05fc4`–`86e8f75`: structured specification intake, criterion/task traceability, dependency validation, deterministic topological ordering, cycle rejection and bounded retry-policy validation. No CI run or local test result exists for these new files yet. | Run current-head Windows quality gate and CI; then integrate planner into CLI/orchestrator and implement worktree isolation and verification runners |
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
- Current feature-branch head `a26fd50` has passed user-reported Windows quality acceptance and the complete 8-job CI matrix. Live Antigravity and Codex harmless smoke tests passed; Claude is installed but unauthenticated, so its live smoke remains blocked and M2 remains in progress. A read-only Codex sandbox is not an AEO security boundary; AEO still does not claim secure sandboxing.
