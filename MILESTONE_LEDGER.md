# Milestone Ledger

| Milestone | Status | Evidence | Blockers |
|---|---|---|---|
| M0 repository creation | Complete | Public repository verified; initial README commit created | None |
| M0 machine audit | Pending | Current audit not yet supplied | Need current Windows audit |
| M1 foundation | In progress | Python control plane, tests, docs and CI scaffold committed | Local Windows execution and CI results pending |
| M2 worker adapters | Not started | — | Verify actual Antigravity CLI |
| M3 engineering workflow | Not started | — | M1/M2 |
| M4 browser/desktop | Not started | — | Select and verify integrations |
| M5 release | Not started | — | Previous milestones |

## Evidence rules
- Complete means the listed acceptance evidence exists and has been inspected.
- In progress means implementation exists but acceptance is incomplete.
- Blocked means a dependency or safety issue prevents progress.
- Never infer a passing test from source inspection or an agent statement.
- Record command, environment, exit code, date, and log path for every test run.
