# Roadmap

AEO is an evidence-driven, local-first engineering orchestration control plane. A feature is not accepted merely because code exists or an agent reports success. CI, Windows-local acceptance and external provider smoke tests are recorded separately.

## M0 — Environment and repository baseline
- [x] Public repository, Apache-2.0 license and governance baseline.
- [x] Windows 11 development checkout and repeatable Python virtual environment (user-reported).
- [ ] Capture sanitized CPU, RAM, GPU/VRAM, free disk, OS, PowerShell, Git, Python, Node, package managers, browser, WSL, Docker and provider CLI inventory.
- [ ] Store timestamped machine inventory without credentials or private machine identifiers.

## M1 — Reliable local control plane
- [x] Python package, CLI, workspace initialization and JSON task ledger.
- [x] Atomic JSON persistence and cross-process locks.
- [x] Concurrent task creation/run-evidence protection.
- [x] Execution disabled by default; per-run interactive approval; shell-free worker invocation.
- [x] Interrupted-run detection and human-reviewed retry; never auto-retry or auto-complete.
- [x] User Windows acceptance and 8-job CI evidence recorded in `MILESTONE_LEDGER.md`.

## M2 — Provider-neutral worker adapters
- [x] Antigravity, Claude Code and Codex invocation adapters and normalized result contracts.
- [x] Safe plan/read-only invocation defaults; no permission-bypass flags.
- [x] Antigravity harmless JSON smoke — user-reported pass.
- [x] Codex harmless read-only smoke — user-reported pass.
- [ ] Claude Code harmless plan smoke — blocked pending normal local authentication; explicitly defer if credentials are not configured.
- [ ] Keep provider health checks secret-free and validate against supported CLI versions.

## M3 — Specification and task graph
- [x] Specification schema, constraints, acceptance criteria and dependency validation.
- [x] Deterministic topological order, cycle rejection and versioned persistence.
- [x] PowerShell 5.1 UTF-8 BOM-compatible JSON intake.
- [x] Idempotent task materialization with dependency/criteria traceability.
- [x] Dependency execution guard and read-only readiness scheduler.
- [x] User-reported Windows disposable CLI smoke for add/plan/enqueue/idempotence.

## M4 — Browser and desktop automation
- [x] Optional Playwright extra and headless Chromium inspection adapter.
- [x] Fresh ephemeral browser context; no personal profile, downloads, clicks or form submissions.
- [x] Explicit BROWSER approval and HTTP/HTTPS/public-destination URL checks.
- [x] Bounded page-text extraction.
- [x] Current-head CI and browser policy regression tests pass: run 50505307306, 8/8 jobs, 111 tests per job.
- [ ] User Windows optional Playwright install and local fixture smoke.
- [ ] Native Windows desktop control is deferred from the current MVP. It requires a separate app allowlist, action-level consent model, rollback/stop contract and Windows-only acceptance; do not imply desktop actions are implemented.

## M5 — Verification and orchestration
- [x] Read-only dependency scheduler.
- [x] Independent argv-only verification with shell disabled, explicit VERIFY approval, timeouts, reports and pass-only completion.
- [x] Bounded worker → verifier → repair orchestration with attempt and elapsed-time budgets.
- [x] Cooperative cancellation request tied to active task/run ID.
- [x] File-backed worker output and bounded direct-child stop helper added to remove inherited-pipe wait risk.
- [x] Current-head CI for the latest process-I/O implementation: run 50505307306, 8/8 jobs. User-local Windows acceptance remains open.
- [ ] Validate timeout, cancellation, descendant and interrupted-process behavior on Windows.

## M6 — Workspaces, audit and security
- [x] Git task worktree create/list/remove with approval, clean-root and clean-removal safeguards.
- [x] Orchestrated execution creates/reuses the registered per-task worktree; workers and independent verification run in that worktree while AEO state remains in the control workspace. Changes are retained for review.
- [x] Current-head CI run `50520509413` passed all 8 Windows/Linux × Python 3.11–3.14 jobs (113 tests per job, Ruff lint, formatting and compilation). User-local Windows acceptance remains a separate gate.
- [x] Metadata-only append log with cross-process lock, sequence numbers and SHA-256 hash chain.
- [x] Audit task lifecycle, worker approval/run, verification, orchestration, specification, recovery, cancellation and worktree events.
- [x] Verify expanded event coverage and audit integrity tests in current-head CI: run 50505307306. User-local Windows audit exercise remains open.
- [ ] Threat-model review of worker permissions, descendant processes, temporary output disk use, DNS rebinding and GET-triggered external effects.
- [ ] Decide whether stronger OS-level containment is required before untrusted-code execution.
- [ ] Never describe worktrees, Playwright or the AEO subprocess wrapper as a secure sandbox.

## M7 — End-to-end acceptance and release
- [x] Added a Git-backed specification → enqueue → approved worker → independent verifier test that asserts output is confined to the task worktree (CI and Windows acceptance pending).
- [ ] Disposable Git repository acceptance: specification → plan → enqueue → dependency guard → approved worker → independent verification.
- [ ] Demonstrate failed verification → bounded repair → re-verification.
- [ ] Demonstrate cancellation and crash recovery without automatic retry.
- [ ] Produce a non-empty audit log, verify its hash chain and preserve a sanitized evidence report.
- [ ] Review README, architecture, security, installation, configuration and troubleshooting docs.
- [ ] Pass current-head Windows/Linux × Python 3.11–3.14 CI matrix.
- [ ] Pass final user-local Windows acceptance on the same code head.
- [ ] Prepare release candidate. Keep PR #1 open/draft/unmerged until explicit owner authorization.

## Definition of done
1. Each acceptance criterion maps to a deterministic test or documented inspection.
2. No tests are marked passed without inspected CI or user-provided local output.
3. No worker can bypass execution approval or independent verification.
4. Retry, timeout and cancellation behavior is bounded and limitations are explicit.
5. Browser/desktop actions cannot silently submit or mutate external systems.
6. No unresolved critical/high security findings for the declared MVP threat model.
7. Documentation, tracker and milestone ledger agree.
8. PR merge remains a separate explicit owner decision.
