# AEO Delivery Tracker

Last updated: 2026-12-19  
Repository: `MustafaAhmed007/Autonomous-Engineering-OS`  
Active branch: `feat/m1-reliable-task-store`  
Pull request: [#1](https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/pull/1) — open, draft, unmerged  
Latest implementation head at update: `d3d2add4ead427665098ba604dcbbf7a6fd85f1c`

This is the operational source of truth for remaining work. A checkbox is completed only when its acceptance evidence is recorded in `MILESTONE_LEDGER.md`. User-run Windows checks are labelled USER-REPORTED; CI checks are labelled CI-VERIFIED. Implementation alone is not acceptance.

## Current status

| Area | Status | Next gate |
|---|---|---|
| M0 — environment baseline | In progress | Capture full machine/dependency audit |
| M1 — reliable task store | Accepted | No remaining M1 acceptance task |
| M2 — provider adapters | Partially accepted | Claude Code authenticated smoke, or explicitly defer provider validation |
| M3 — specification/task graph | Acceptance pending | Fresh CI matrix + Windows lint/format + enqueue smoke |
| M4 — browser/desktop automation | Not started | Design threat model and browser isolation before implementation |
| M5 — verification/reliability | Not started | Independent verifier and bounded repair loop |
| M6 — isolation/security | Not started | Worktree isolation, containment limits, audit and security tests |
| M7 — end-to-end/release | Not started | Disposable end-to-end project and release-readiness review |

## Active work — do these first

- [ ] **AEO-031 — Confirm latest CI matrix.** CI run 50492730203 was queued for the latest code head when this tracker was written. Confirm all Windows/Linux × Python 3.11–3.14 jobs complete successfully; investigate any failure before proceeding.
- [ ] **AEO-032 — Pull latest fixes on Windows.** Pull branch head after the latest commits; rerun compileall, pytest, Ruff lint and Ruff format check.
- [x] **AEO-033 — Verify BOM-compatible specification intake.** USER-REPORTED: Windows PowerShell 5.1 `Set-Content -Encoding UTF8` JSON imported successfully after the `utf-8-sig` fix.
- [x] **AEO-034 — Verify specification graph enqueue.** USER-REPORTED: two tasks materialized as pending and T-2 references T-1's generated ID.
- [x] **AEO-035 — Verify enqueue idempotence.** USER-REPORTED: second enqueue returned `created: false` and retained the same task IDs.
- [ ] **AEO-036 — Verify execution gate.** Unit test exists; run fresh CI and local Windows quality gate. No live worker was enabled.
- [ ] **AEO-037 — Record M3 acceptance.** Await latest 8-job CI and Windows formatting acceptance.

## M0 — Environment baseline

- [ ] Record CPU, RAM, GPU/VRAM, free disk, Windows build and PowerShell version.
- [ ] Record Git, Python, Node.js, package manager and virtual-environment versions.
- [ ] Record Antigravity, Claude Code and Codex CLI versions and authentication status without collecting secrets.
- [ ] Record browser, WSL and Docker availability/versions.
- [ ] Save sanitized audit output under the project documentation/evidence directory.

Acceptance: reproducible machine inventory with timestamps; no credentials, tokens or personal secrets in committed evidence.

## M1 — Reliable task store

- [x] Atomic JSON persistence and cross-process locking.
- [x] Concurrent task creation and run-evidence tests.
- [x] Conservative interrupted-run recovery; no automatic retry.
- [x] Human-reviewed retry with rationale and separate run approval.
- [x] User-reported Windows acceptance and 8-job CI matrix recorded in milestone ledger.

## M2 — Worker adapters

- [x] Antigravity CLI adapter, safe plan-mode default and normalized result contract.
- [x] Claude Code adapter, safe plan-mode default and normalized result contract.
- [x] Codex adapter, read-only invocation default and normalized result contract.
- [x] Codex harmless read-only smoke test — USER-REPORTED pass.
- [x] Antigravity harmless JSON smoke test — USER-REPORTED pass.
- [ ] Claude Code harmless plan-only smoke test — currently blocked because the CLI reported `loggedIn: false` / `no_credential`.
- [ ] Confirm provider health/auth reporting is consistent and never exposes credentials.

Acceptance: each provider has a captured harmless smoke result or a documented, explicitly deferred provider status. Do not share credentials with the assistant or commit them.

## M3 — Specification and task graph

- [x] Structured specification intake and schema validation.
- [x] Acceptance-criterion traceability and dependency validation.
- [x] Deterministic topological ordering and cycle rejection.
- [x] Versioned specification persistence and read-only add/list/show/plan CLI.
- [x] User-reported Windows acceptance for specification persistence/CLI (69 tests) and 8-job CI run recorded.
- [x] Implement pending task materialization, traceability and dependency links.
- [x] Implement idempotent enqueue and reject partial graph materialization.
- [x] Implement dependency completion guard before worker launch.
- [ ] Fix PowerShell 5.1 UTF-8 BOM compatibility in CLI input — patch committed; awaiting CI/Windows acceptance.
- [ ] Complete fresh CI and Windows quality gates for graph integration.
- [ ] Complete real CLI enqueue/idempotence smoke in disposable workspace.
- [ ] Strengthen materialization consistency checks to validate existing dependency/acceptance-criteria mappings, not only task IDs.
- [ ] Add collision-safe generated task ID handling and tests.
- [ ] Define explicit task states, allowed transitions and terminal-state rules.
- [ ] Add dependency-aware scheduler (serial first); parallel scheduling only after isolation is proven.

Acceptance: complete task graph is materialized exactly once; dependencies and criteria remain traceable; blocked dependencies never launch; no worker starts during planning/enqueue.

## M4 — Browser and desktop automation

- [ ] Select Playwright integration and document exact version/API contract.
- [ ] Implement isolated browser contexts and deterministic browser smoke tests.
- [ ] Define credential/profile isolation; do not reuse a personal browser profile by default.
- [ ] Evaluate Windows UI Automation / Windows-MCP capabilities and threat model.
- [ ] Implement desktop actions behind explicit approval and allowlisted operations.
- [ ] Add screenshots/logs as evidence with secrets redacted.

Acceptance: repeatable browser tests in isolated context; desktop automation has explicit scope, approval, evidence and stop conditions.

## M5 — Independent verification and reliability

- [ ] Implement independent verifier separate from the coding worker.
- [ ] Define per-task verification plans from acceptance criteria.
- [ ] Run build, lint, typecheck, tests and policy checks as configured.
- [ ] Require evidence-backed verification before marking a task completed.
- [ ] Implement bounded repair loop with attempt, time and cost limits.
- [ ] Add timeout, cancellation and partial-failure tests.
- [ ] Persist verifier findings, commands, exit codes and artifact references.

Acceptance: worker success alone never completes a task; verifier evidence is required; repair loops stop at configured limits.

## M6 — Isolation, audit and security

- [ ] Implement Git worktree isolation without overwriting user changes.
- [ ] Define safe workspace cleanup and rollback; preserve untracked/modified user files.
- [ ] Add process-tree tracking and document Windows containment limits.
- [ ] Add explicit path allowlists and denylist for dangerous commands/targets.
- [ ] Add secret redaction and ensure credentials are never written to task prompts/logs.
- [ ] Add append-only audit events for approvals, execution, verification and recovery.
- [ ] Add dependency/security scans and threat-model review.
- [ ] Test crash recovery, stale locks, PID reuse and interrupted subprocesses.
- [ ] Decide whether stronger OS-level sandboxing is required before any untrusted code execution.

Acceptance: no critical/high unresolved findings; rollback and recovery demonstrated; AEO is not described as a secure sandbox until independently demonstrated.

## M7 — End-to-end acceptance and release

- [ ] Create a disposable test repository with a small, fully specified change.
- [ ] Run intake → plan → enqueue → dependency-aware execution → independent verification.
- [ ] Demonstrate failed verification → bounded repair → re-verification.
- [ ] Demonstrate interruption and safe recovery without automatic retry.
- [ ] Produce complete evidence report and audit trail.
- [ ] Review README, architecture, security, installation, configuration and troubleshooting docs.
- [ ] Run full Windows/Linux × supported Python CI matrix and Windows local acceptance.
- [ ] Resolve or document all limitations; prepare release candidate.
- [ ] Keep PR #1 unmerged until the user explicitly authorizes merge and all release gates pass.

## Operating rules

1. Continue through milestones without asking for approval between ordinary engineering phases.
2. Stop only at genuine blockers, missing credentials, destructive/security-sensitive actions, or required user-local validation.
3. Never merge, deploy, run live migrations, enable unrestricted execution, or restart services without explicit authorization.
4. Never claim tests passed without captured output or inspected CI results.
5. Keep workers disabled by default; all live runs require the existing per-run approval.
6. Update this tracker and `MILESTONE_LEDGER.md` at every meaningful acceptance checkpoint.


## Acceleration plan (2026-12-19)

To reduce cycle time, implement the remaining MVP as three integrated delivery batches rather than many micro-milestones:

1. **Core workflow batch:** task lifecycle validation, serial dependency scheduler, independent command-based verification, bounded repair limits and evidence reports.
2. **Workspace safety batch:** Git worktree creation/status/cleanup, preserve user changes, process timeout/cancellation, audit events and recovery tests. No claim of secure sandboxing.
3. **Automation and release batch:** Playwright browser automation in isolated contexts, optional Windows UI automation behind approvals, end-to-end disposable repository, docs/security review and release candidate.

Do not implement unattended desktop control, personal browser profile reuse, automatic production deployment, or unrestricted worker permissions as MVP features. Keep Claude Code live smoke as a provider-authentication follow-up; it must not block provider-neutral features.
