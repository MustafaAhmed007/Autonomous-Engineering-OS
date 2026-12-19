# Architecture

## Product boundary

Autonomous Engineering OS (AEO) is a local-first control plane for supervised AI-assisted software engineering. It coordinates external coding workers and deterministic verification commands. It is not a model, a secure sandbox, a background service or an autonomous production deployment system.

## Design principles

1. Worker-agnostic core: provider-specific command syntax and response parsing stay in adapters.
2. Deterministic verification: worker self-report is never sufficient evidence of completion.
3. Least privilege: use trusted commands, minimal credentials and disposable workspaces.
4. Human-controlled risk: execution, verification, browser inspection, cancellation and retry require explicit interactive approval.
5. Recoverability: state transitions and runs are recorded; interrupted work is not silently retried.
6. Honest status: implemented, documented, CI-tested and user-local-tested capabilities are reported separately.

## Components

- **CLI:** workspace/task operations, interactive approvals, status and reports.
- **Workspace store:** versioned configuration, task ledger, run records and verification reports.
- **Audit:** metadata-only JSONL event stream with cross-process lock, sequence numbers and SHA-256 hash chain.
- **Planner:** validated specifications, acceptance criteria, dependency graph and deterministic readiness planning.
- **Worker registry/adapters:** Antigravity, Claude Code and Codex command construction, health checks and normalized results.
- **Orchestrator:** dependency guard plus bounded worker → verifier → repair loop with attempt and elapsed-time budgets.
- **Execution manager:** shell-free subprocess launch, bounded timeouts/output and cooperative direct-child cancellation.
- **Worktree manager:** registered per-task Git branch/worktree creation, reuse and conservative removal.
- **Verifier:** explicitly configured argv-only checks with a separate VERIFY approval, bounded timeouts and persisted reports.
- **Browser inspection:** optional Playwright headless inspection in a fresh ephemeral context; read-only, bounded text output and route checks.

## Task lifecycle

```text
pending → running → awaiting_verification → completed
                    |                       |
                    +→ failed → running ----+
                    |
                    +→ cancelled

running → interrupted → human-reviewed retry → pending
```

A task with dependencies cannot start until each dependency is marked completed. A zero worker exit code does not complete the task. Configured independent checks must pass.

`aeo task execute` requires one explicit interactive approval for the disclosed attempt/time budget. The workspace execution flag and selected worker's enabled flag must also be true. Each worker invocation uses the existing execution gate. Verification commands are separately configured and execute with the current OS user's permissions.

A failed verification is reduced to failed check names, statuses and return codes for repair feedback; raw command output is not injected into the repair prompt. The loop stops at its attempt or elapsed-time budget. Cancellation stops the loop without another repair attempt.

## Worker command boundary

Workers are launched using executable plus argument arrays and `shell=False`. Provider adapters do not add permission-bypass flags. Worker processes inherit the current user's OS permissions; a provider CLI's own sandbox mode does not prove the whole AEO process tree is contained.

Before enabling a worker:
- Verify executable path, version and provider CLI help.
- Configure only necessary arguments and least-permissive mode.
- Use a disposable clone or isolated VM for higher-risk work.
- Keep credentials out of prompts, logs and repository files.
- Set bounded timeouts and attempt budgets.

## Task worktree boundary

The task worktree manager creates a branch and directory under `.aeo/worktrees/<task_id>`. The approved execution path preflights worker, task status and dependencies, then creates or reuses a registered worktree. Worker and verifier run in that same worktree; task state, run records, reports and audit remain in the control workspace. The path is validated against Git's registered worktree list and the orchestrated path does not fall back to the control checkout.

Worktrees are retained for review. Creation requires a clean repository root, safe task identifier and unused destination. Removal requires approval, refuses dirty worktrees and preserves the branch. Git worktrees isolate checked-out source trees only; they do not isolate filesystem, process, network, registry or credentials.

## Multi-task branch integration boundary

Each task worktree starts from the control repository's current HEAD. The dependency scheduler prevents a task from starting before its prerequisites are completed, but AEO does not automatically commit, cherry-pick or merge prerequisite task branches. A dependent task therefore does not automatically inherit unintegrated prerequisite changes. The owner must review and explicitly integrate prerequisite work into the control branch before creating/running a dependent task that needs it.

## Process lifecycle and recovery

Worker stdout/stderr are spooled to temporary files and only bounded tails are persisted. This avoids waiting for pipe EOF when a child descendant inherits output handles. Spool disk usage is not hard-quota-limited.

Cancellation requests are bound to the active task/run ID. The process owning the direct child handle polls for the request, attempts graceful termination, waits up to five seconds and then kills the direct child. This is not process-tree containment; descendants, detached processes and external effects may continue.

Recovery checks recorded orchestrator/worker PID liveness and marks eligible inactive runs interrupted. PID reuse and process races remain possible. Recovery never retries or marks a task complete. A human must inspect the workspace and explicitly approve retry with a rationale.

## Audit evidence

The audit subsystem appends bounded metadata events under a dedicated cross-process lock. Events contain sequence numbers, timestamps, event types, details, previous hash and SHA-256 event hash. `aeo audit verify` checks sequence continuity and event hashes.

The log is tamper-evident, not tamper-proof: a local actor able to rewrite the complete file can recompute the chain. It has no remote anchor or signature. Event payloads must not contain prompts, tokens, credentials or raw worker output.

## Browser inspection boundary

`aeo browser inspect <url>` performs one read-only page inspection after interactive BROWSER approval. Playwright launches headless Chromium in a fresh non-persistent context with downloads disabled. The command does not load the user's profile or expose click, form-submit, upload or download actions. HTTP/HTTPS URLs are validated; localhost/non-public destinations and embedded credentials are rejected, and each routed request is checked again.

DNS rebinding/time-of-check-to-time-of-use and GET-triggered server-side effects remain possible. Browser inspection is not an SSRF-proof boundary or a network sandbox. Inspect only trusted public URLs.

## Deferred capabilities

- Native Windows desktop automation: deferred until an app allowlist, action-level consent, safe-stop/rollback contract and Windows acceptance exist.
- Automatic prerequisite branch handoff: deferred; owner-controlled Git integration is required.
- OS-level process/filesystem/network isolation and credential brokering: not implemented.
- Unattended execution, automatic merge and production deployment: not in the supervised MVP scope.

## Security review

See [SECURITY.md](SECURITY.md), [SECURITY_REVIEW.md](SECURITY_REVIEW.md) and [RELEASE_ACCEPTANCE.md](RELEASE_ACCEPTANCE.md) for the explicit threat boundary, review findings and remaining target-machine gates.
