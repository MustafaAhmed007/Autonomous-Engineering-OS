# Architecture

## Design principles
1. Worker-agnostic core: orchestration must not depend on one vendor or model.
2. Deterministic verification: test runners and browser assertions provide evidence; model confidence is not evidence.
3. Least privilege: workers receive only the workspace and credentials needed.
4. Human-controlled risk: destructive operations, deployments, migrations, purchases and credential changes require explicit authorization.
5. Recoverability: state transitions and runs are recorded.
6. Honest status: implemented, documented and tested capabilities are reported separately.

## Initial component boundaries
- CLI: commands and interactive approval.
- Workspace store: versioned config, task ledger, run records and reports.
- Worker adapters: command construction, health checks, timeout and result normalization.
- Orchestrator: dependency-aware launch guard and state transitions (partial); scheduling, retries and budgets remain planned.
- Verifier: build/test/security/browser evidence (planned).
- Integrations: Git, Playwright MCP and Windows UI Automation (planned).

## Task lifecycle
pending (dependencies satisfied) -> running -> awaiting_verification -> completed

A task with dependencies cannot start until every referenced task is completed. A non-zero exit or timeout transitions to failed. A zero exit does not complete a task. Verification evidence is required.

## Worker command boundary
The initial adapter uses an executable plus argument array and never invokes a shell. Prompt placeholders are expanded as individual arguments. Worker processes inherit the current user's OS permissions; this is not a sandbox.

Before enabling a worker:
- Verify executable path and version.
- Inspect CLI help for exact invocation flags.
- Configure only required flags.
- Use a disposable clone or isolated VM.
- Keep credentials out of prompts and logs.
- Set a bounded timeout.

## Planned evolution
The first implementation is intentionally small and dependency-light. Scheduling, MCP transport, model routing, GUI control and background execution follow only after contracts and acceptance tests exist.
