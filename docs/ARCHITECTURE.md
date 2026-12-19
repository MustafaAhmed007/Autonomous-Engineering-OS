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
- Orchestrator: dependency-aware launch guard plus bounded worker → verifier → repair cycle; attempt and elapsed-time budgets are enforced across worker and verifier command timeouts.
- Verifier: build/test/security/browser evidence (planned).
- Integrations: Git, Playwright MCP and Windows UI Automation (planned).

## Task lifecycle
pending (dependencies satisfied) -> running -> awaiting_verification -> completed\nawaiting_verification -> failed (verification rejected) -> running (bounded, approved repair)\n\n`aeo task execute` requires one explicit interactive approval for the complete disclosed attempt/time budget. Each worker call also passes the existing execution-enabled and approval gates. A verifier failure is reduced to check names/status/return codes for repair feedback; raw command output is not added to the repair prompt.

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


## Dependency scheduler and verifier

- `aeo task ready` computes runnable, blocked, active and completed task summaries from the ledger. It validates task IDs, dependency references and cycles. It is read-only and never launches workers.
- `aeo task check <task_id>` runs configured `verification.commands` as argv arrays with `shell=False`, per-command timeouts (1–3600 seconds), bounded output, and a separate interactive `VERIFY` confirmation.
- All configured checks must exit zero before the verifier calls the task completion transition. A failed or timed-out check writes a report but leaves the task in `awaiting_verification`; the bounded orchestrator records a failed-verification transition before a repair attempt.
- Verification commands execute with the current user's OS permissions. Configure only trusted commands and use a disposable workspace. Reports may contain command output; inspect them for secrets before sharing.


## Task worktree isolation

The worktree manager creates one branch and working directory per task under `.aeo/worktrees/<task_id>`. The approved `aeo task execute` lifecycle creates or reuses this worktree before starting a worker. Both provider adapters and independent verification commands receive that same execution directory; task state, run records, reports and audit events remain in the control workspace. The worktree path is validated against Git's registered worktree list, and there is no fallback to the control workspace in the orchestrated path. Creation requires a clean repository root, a safe task identifier and an unused destination. Removal is non-forced, refuses dirty worktrees and preserves the branch. Worktrees are retained for review. The manager does not copy credentials or claim process/network/filesystem isolation. Git worktrees isolate checked-out files and branch state only.


## Multi-task graph integration boundary

Each task worktree is created from the control repository's current `HEAD`. The dependency scheduler prevents a task from starting before its prerequisites are marked completed, but AEO does not automatically commit, cherry-pick or merge a prerequisite task's worktree branch into the control branch. Therefore, dependent tasks do not automatically inherit uncommitted changes from prerequisite worktrees. Before running a dependent task that needs prerequisite code, the owner must review and explicitly integrate the prerequisite branch into the control branch; the next task worktree is then based on that updated `HEAD`. AEO never performs this integration automatically.

## Audit evidence

The audit subsystem appends bounded metadata events to `.aeo/audit.jsonl` using a dedicated cross-process lock, sequence numbers and a SHA-256 previous-hash chain. `aeo audit list` displays recent events and `aeo audit verify` checks sequence continuity and hashes. The audit integration records task creation, manual completion, reviewed retry, worker-run completion, verification outcomes and bounded orchestration start/stop/completion. It does not yet claim complete coverage of every CLI or filesystem action. Hash chaining is tamper-evident, not tamper-proof against full-file rewrite by a local user.


## Cooperative worker cancellation

- `aeo task cancel <task_id>` writes a cancellation request for the task's active run after an interactive confirmation.
- The process that owns the `Popen` handle polls for that request, terminates its direct child, waits up to five seconds, then kills that direct child if needed. The owner—not the requesting CLI—performs process termination, avoiding arbitrary PID-based kill requests.
- Cancellation transitions the task to `cancelled`, records a metadata event, and stops bounded orchestration without starting another repair attempt.
- This is not process-tree containment. Descendants, detached processes, network requests and already-triggered external side effects may continue. Cancellation is best-effort and requires post-cancel inspection.


## Optional Playwright browser inspection

`aeo browser inspect <url>` performs one read-only page inspection after interactive `BROWSER` approval. Playwright is an optional dependency. Each invocation creates a fresh headless Chromium browser context with downloads disabled and no persistent profile. A route guard validates HTTP/HTTPS URLs and blocks localhost/non-public IP destinations on each request. The result contains a bounded page-text excerpt, title, final URL and HTTP status. There is no click, form-submit, upload or download API. DNS rebinding and GET-triggered external effects remain possible; do not treat this feature as a sandbox or use it with untrusted URLs.
