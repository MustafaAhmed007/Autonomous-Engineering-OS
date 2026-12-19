# Milestone Ledger

| Milestone | Status | Evidence | Blockers |
|---|---|---|---|
| M0 repository creation | Complete | Public repository and Apache-2.0 license verified | None |
| M0 machine audit | Pending | User has supplied Windows 11 / PowerShell 5.1 / Python environment context; current full hardware and dependency audit not yet captured | Run the documented M0 audit |
| M1 foundation | Complete | User-reported Windows acceptance on commit `46148cd79f24896587d85f08b300f9072a7ccac8`: Ruff format (12 files), Ruff lint, pytest (12 passed), and compileall all passed. GitHub Actions CI run `50484255454` for the same commit: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation. PR #1 remains open and unmerged. Recovery uses conservative PID liveness checks; PID reuse and descendant-process containment remain documented limitations. | None for M1; limitations remain tracked for later hardening |
| M2 worker adapters | In progress | Antigravity CLI 1.5.9 help/version and successful harmless print-mode JSON smoke response supplied by user. Windows quality gate on branch HEAD `771251af78eb40a07b7130aa4a9f31978d0065ec`: compileall passed, Ruff format passed (15 files), Ruff lint passed, pytest 20 passed in 1.92s. The initial 40-task concurrency test also passed after removing the racy lock-file initialization write. | CI for current HEAD not yet evidenced; parse and validate real Antigravity JSON response; implement remaining worker contracts/adapters |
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
- CI run 50485237710 failed on all 8 matrix jobs because the Antigravity orchestration test reached a generic PATH pre-check before the mocked adapter executable. The failure was reproduced from GitHub Actions logs and fixed by resolving the executable inside the generic-worker branch. CI run 50485743125 reached tests successfully on Linux/Python 3.13 and Linux/Python 3.12, but Ruff found one E501 line-length violation in the new orchestration fixture. The fixture was wrapped in commit 387924c; a clean full-matrix rerun is still required. Local Windows validation also remains required.
- Recovery never auto-retries or marks a task complete. A human-reviewed retry records a rationale and still requires separate RUN approval. PID liveness is not a security boundary and does not prove descendant processes have stopped.
