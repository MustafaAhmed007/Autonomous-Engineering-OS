# Milestone Ledger

| Milestone | Status | Evidence | Blockers |
|---|---|---|---|
| M0 repository creation | Complete | Public repository and Apache-2.0 license verified | None |
| M0 machine audit | Pending | User has supplied Windows 11 / PowerShell 5.1 / Python environment context; current full hardware and dependency audit not yet captured | Run the documented M0 audit |
| M1 foundation | In progress | Workspace CLI, default-off execution, per-run approval, shell-free process launch, timeouts, bounded output, atomic JSON writes, cross-process state lock, concurrent creation test and run evidence test. User-reported Windows run: 8 pytest tests passed; compileall passed. Ruff lint and format issues have been corrected in the branch; local revalidation and fresh CI are pending. | Re-run full local quality gate; await corrected-head CI matrix |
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
