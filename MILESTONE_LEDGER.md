# Milestone Ledger

| Milestone | Status | Evidence | Blockers |
|---|---|---|---|
| M0 repository creation | Complete | Public repository and Apache-2.0 license verified | None |
| M0 machine audit | Pending | User has supplied Windows 11 / PowerShell 5.1 / Python environment context; current full hardware and dependency audit not yet captured | Run the documented M0 audit |
| M1 foundation | Complete | User-reported Windows acceptance on commit `46148cd79f24896587d85f08b300f9072a7ccac8`: Ruff format (12 files), Ruff lint, pytest (12 passed), and compileall all passed. GitHub Actions CI run `50484255454` for the same commit: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation. PR #1 remains open and unmerged. Recovery uses conservative PID liveness checks; PID reuse and descendant-process containment remain documented limitations. | None for M1; limitations remain tracked for later hardening |
| M2 worker adapters | In progress | Antigravity CLI 1.5.9 harmless print-mode JSON smoke confirmed by user. User-reported Windows acceptance on `36daed5`: compileall clean, pytest 32 passed, Ruff lint and format checks passed (16 files formatted), clean working tree. GitHub Actions run `50486138818` for `36daed5`: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation. New provider-neutral capability/health contracts and Antigravity capability/availability probes committed after that CI run; these latest changes still require CI and Windows validation. | Claude Code/Codex adapters; CI and Windows acceptance for latest contract/probe changes |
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
