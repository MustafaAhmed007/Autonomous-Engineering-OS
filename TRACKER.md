# AEO Delivery Tracker

Last updated: 2026-12-19  
Repository: `MustafaAhmed007/Autonomous-Engineering-OS`  
Branch: `feat/m1-reliable-task-store`  
PR #1: open, draft, unmerged — https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/pull/1

This tracker separates implementation from acceptance. CI evidence and user-local Windows evidence are recorded independently in `MILESTONE_LEDGER.md`.

## Current milestone status

| Milestone | Current state | Remaining acceptance |
|---|---|---|
| M0 — Environment baseline | Partial | Capture a sanitized, timestamped machine/dependency inventory |
| M1 — Reliable task store | Accepted | None for current scope |
| M2 — Worker adapters | Implemented; Antigravity/Codex smoke reported; Claude unauthenticated | Claude harmless smoke after user login, or formally defer |
| M3 — Specification and task graph | Implemented; current-head CI and Windows quality gate passed | Full disposable Git workflow |
| M4 — Browser and desktop automation | Playwright inspection accepted on Windows; desktop control deferred | None for browser-inspection MVP |
| M5 — Verification and orchestration | Implemented; 111-test Windows acceptance passed | Disposable workflow and final process lifecycle review |
| M6 — Isolation, audit and security | Managed worktree execution integrated; 8-job CI passed on `76e34ab` (113 tests/job) | Windows-local lifecycle test, non-empty audit exercise and final threat-model review; no secure-sandbox claim |
| M7 — End-to-end and release | Not accepted | Disposable end-to-end run, evidence pack, docs review, final acceptance and release decision |

## Active execution queue

- [x] **AEO-041 — Stabilize file-backed worker output and bounded cancellation.** Added inherited-pipe regression, bounded direct-child stop and late-cancellation race handling; current CI passed.
- [x] **AEO-042 — Pass current 8-job CI matrix.** CI run 50505307306 passed all eight Windows/Linux × Python 3.11–3.14 jobs on 469b0b8; 111 tests per job plus Ruff lint, format and compile.
- [x] **AEO-043 — Pass browser policy tests.** URL scheme, embedded credentials, localhost/private IP, DNS resolution, route guard, approval and ephemeral context lifecycle are covered by tests.
- [x] **AEO-044 — Verify real browser runtime on Windows.** User ran Playwright 1.66.1 + Chromium headless against https://example.com after typing BROWSER; HTTP 200, title/text extracted, fresh context, persistent_profile=false.
- [x] **AEO-045 — Complete current-head Windows quality acceptance.** User pulled 539067d; compileall, 111 pytest tests, Ruff lint, Ruff format, CLI help, browser help, audit verify and clean Git status all passed. Audit log was empty (0 events), so non-empty event exercise remains open.
- [x] **AEO-046 — Add integrated specification-to-verification acceptance test.** CI verifies spec save → enqueue → approved worker → independent verifier → completed task and non-empty valid audit chain. A full Git-repository scenario and user-local recovery smoke remain release gates.
- [x] **AEO-049 — Bind worker and verifier execution to managed task worktrees.** Orchestration creates/reuses a registered worktree after preflight, provider adapters and generic workers execute there, and independent checks use the same directory. Git-backed end-to-end regression asserts the artifact is absent from the control checkout. CI run `50520509413` passed all 8 Windows/Linux × Python 3.11–3.14 jobs (113 tests/job, Ruff lint, format and compile). User-local Windows acceptance remains pending.
- [ ] **AEO-050 — Multi-task branch handoff.** Dependency readiness is enforced, but prerequisite worktree changes are not automatically committed or merged into dependent task branches. Owner must review/integrate prerequisite branches; automation is intentionally deferred.
- [ ] **AEO-047 — Security and release review.** Check approval boundaries, output storage, audit limitations, worktree safety, URL routing and external side effects.
- [ ] **AEO-048 — Final documentation/ledger reconciliation and release candidate.** Keep PR draft/unmerged until all acceptance evidence exists and the owner explicitly authorizes merge.

## M0 — Environment baseline

- [ ] Capture CPU, RAM, GPU/VRAM, free disk, Windows build and PowerShell version.
- [ ] Capture Git, Python, Node.js, package manager and virtual-environment versions.
- [ ] Capture Antigravity, Claude Code and Codex CLI versions/auth status without collecting secrets.
- [ ] Capture browser, WSL and Docker availability/versions.
- [ ] Store only sanitized, timestamped evidence in the repository.

## M1 — Reliable task store

- [x] Atomic JSON persistence and cross-process locking.
- [x] Concurrent task creation and run-evidence protection.
- [x] Conservative interrupted-run recovery; no automatic retry.
- [x] Human-reviewed retry with rationale and separate RUN approval.
- [x] Windows acceptance and 8-job CI evidence recorded in the ledger.

## M2 — Worker adapters

- [x] Antigravity, Claude Code and Codex provider adapters and normalized result contracts.
- [x] Antigravity harmless JSON/plan smoke — user-reported.
- [x] Codex harmless read-only smoke — user-reported.
- [ ] Claude harmless plan-only smoke — blocked by unauthenticated local CLI; do not share credentials.
- [x] No permission-bypass flags are inserted by adapters.

## M3 — Specification and task graph

- [x] Validated specification intake, acceptance criteria, dependency graph and cycle checks.
- [x] Versioned specification persistence and BOM-compatible PowerShell 5.1 import.
- [x] Deterministic plan and idempotent pending-task enqueue.
- [x] Dependency completion guard and read-only readiness scheduler.
- [x] User-reported Windows graph/enqueue/idempotence smoke.

## M4 — Browser and desktop automation

- [x] Optional Playwright dependency and Chromium inspection adapter.
- [x] Fresh headless context, downloads disabled, no persistent user profile.
- [x] HTTP/HTTPS-only URL policy; reject credentials, localhost and non-public IPs; recheck routed requests.
- [x] Explicit BROWSER approval; no click/form-submit/download operations.
- [x] Current-head CI and deterministic browser policy/adapter lifecycle tests passed (run 50505307306, 8/8).
- [ ] Native Windows desktop automation: deferred from this release unless a safe, testable allowlisted contract is justified.

## M5 — Verification and orchestration

- [x] Read-only dependency scheduler.
- [x] Independent argv-only verifier with explicit VERIFY approval, timeouts, reports and pass-only completion.
- [x] Bounded worker → verifier → repair orchestration with attempt/time budgets.
- [x] Cooperative cancellation request tied to active task/run ID.
- [x] Final process-I/O/cancellation regression tests and current-head CI passed (run 50505307306).
- [x] User-local Windows quality acceptance at 539067d (111 tests); dedicated real worker cancellation smoke remains part of M7.
- [x] Cancellation is explicitly not process-tree containment.

## M6 — Isolation, audit and security

- [x] Git worktree create/list/remove with approval, clean-root/clean-removal guards and branch preservation.
- [x] Metadata-only hash-chained audit log and integrity verification.
- [x] Audit events for task lifecycle, worker approval/run, verification, orchestration, specification save/enqueue, recovery, cancellation and worktree operations.
- [x] Verify expanded audit coverage and tamper handling in current-head CI (run 50505307306).
- [ ] User-local Windows audit exercise with a non-empty event log.
- [ ] Final threat-model review, including process descendants, disk output, DNS rebinding, user permissions and GET side effects.
- [ ] No secure-sandbox claim; OS-level containment remains outside this MVP.

## M7 — End-to-end and release

- [ ] Run a disposable Git repository through the full specification-to-verification workflow; the CI temp-workspace integration test already covers the spec → worker → verifier path.
- [ ] Demonstrate failed verification → bounded repair → re-verification.
- [ ] Demonstrate cancellation and interrupted-run recovery without automatic retry.
- [ ] Produce an evidence report and non-empty audit log, then verify its chain.
- [ ] Review README, architecture, security, install, configuration and troubleshooting instructions.
- [ ] Pass current-head GitHub CI and user Windows acceptance.
- [ ] Prepare release candidate; PR #1 stays unmerged until explicit authorization.

## Operating rules

1. Continue through normal engineering work without asking between milestones.
2. Stop only for genuine blockers, missing credentials, required user-local validation or safety authorization.
3. Never merge, deploy, run live migrations, enable unrestricted execution or bypass permissions.
4. Never mark a test passed without inspected CI or user-provided output.
5. Keep workers disabled by default and preserve per-run approval.
6. Update this tracker and `MILESTONE_LEDGER.md` after meaningful implementation/acceptance checkpoints.
