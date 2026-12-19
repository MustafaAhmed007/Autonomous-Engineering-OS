# Milestone Ledger

| Milestone | Status | Evidence | Blockers |
|---|---|---|---|
| M0 repository creation | Complete | Public repository and Apache-2.0 license verified | None |
| M0 machine audit | Pending | User has supplied Windows 11 / PowerShell 5.1 / Python environment context; current full hardware and dependency audit not yet captured | Run the documented M0 audit |
| M1 foundation | In progress | User-reported Windows gate on d7d2edf: format, lint, 8 tests and compile passed. CI run 50483454426 on d7d2edf: 7/8 jobs passed; Ubuntu/Python 3.12 was in progress at last inspection. Recovery code now persists orchestrator/worker PIDs, adds explicit recover command, preserves run evidence and marks dead runs interrupted/review-required. Three recovery tests added. | Validate new recovery commit locally; await complete CI matrix; assess PID-reuse/process-tree limitations |
| M2 worker adapters | Not started | — | Verify Antigravity CLI contract; then define adapters |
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
- Recovery is conservative: it never retries or marks a task complete. PID liveness is not a security boundary and does not prove descendant processes have stopped; retries require human review.
