# AEO Delivery Tracker

Last updated: 2026-12-19  
Repository: `MustafaAhmed007/Autonomous-Engineering-OS`  
Active branch: `feat/m1-reliable-task-store`  
Pull request: [#1](https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/pull/1) — open, draft, unmerged  
Latest implementation head at update: `cb7b528773a31f33b2f9ee02150dcfa3bb1fc972`

This is the operational source of truth for remaining work. A checkbox is completed only when its acceptance evidence is recorded in `MILESTONE_LEDGER.md`. User-run Windows checks are labelled USER-REPORTED; CI checks are labelled CI-VERIFIED. Implementation alone is not acceptance.

## Current status

| Area | Status | Next gate |
|---|---|---|
| M0 — environment baseline | In progress | Capture full machine/dependency audit |
| M1 — reliable task store | Accepted | No remaining M1 acceptance task |
| M2 — provider adapters | Partially accepted | Claude Code authenticated smoke, or explicitly defer provider validation |
| M3 — specification/task graph | Functional smoke passed; quality gate pending | Fresh CI matrix + Windows formatting + execution-gate acceptance |
| M4 — browser/desktop automation | Not started | Design threat model and browser isolation before implementation |
| M5 — verification/reliability | In progress | Independent command verifier implemented; CI and Windows acceptance pending; bounded repair loop remains |
| M6 — isolation/security | In progress | Git worktree lifecycle implemented; CI/Windows acceptance pending; OS-level containment and audit remain |
| M7 — end-to-end/release | Not started | Disposable end-to-end project and release-readiness review |

## Active work — do these first

- [ ] **AEO-031 — Confirm latest CI matrix.** Earlier run 50493165194: all 8 matrix jobs passed tests and lint but failed formatting. Formatting fixes and scheduler/verifier implementation have since been committed; inspect the newest CI run.
- [ ] **AEO-032 — Pull latest fixes on Windows.** After the integrated scheduler/verifier batch reaches CI green, pull once and run the consolidated Windows quality gate.
- [x] **AEO-033 — Verify BOM-compatible specification intake.** USER-REPORTED: Windows PowerShell 5.1 `Set-Content -Encoding UTF8` JSON imported successfully after the `utf-8-sig` fix.
- [x] **AEO-034 — Verify specification graph enqueue.** USER-REPORTED: two tasks materialized as pending and T-2 references T-1's generated ID.
- [x] **AEO-035 — Verify enqueue idempotence.** USER-REPORTED: second enqueue returned `created: false` and retained the same task IDs.
- [ ] **AEO-036 — Verify execution gate.** Unit test exists; CI and Windows acceptance pending. No live worker was enabled.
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
- [x] Add read-only dependency scheduler (`aeo task ready`) with cycle, duplicate-ID, invalid-state and missing-dependency checks.
- [ ] Add serial execution coordinator after workspace isolation and per-run approvals are designed; no automatic worker launch.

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

- [x] Implement independent configured command verifier separate from coding worker.
- [ ] Define per-task verification plans from acceptance criteria.
- [x] Run configured build/lint/test commands as argv arrays with shell disabled.
- [x] Require all configured checks to pass before marking a task completed.
- [x] Implement per-command timeouts, bounded output and local verification reports.
- [ ] Add Windows/CI acceptance for verifier and scheduler.
- [ ] Implement bounded repair loop with attempt, time and cost limits.
- [ ] Add process-tree cancellation and partial-failure tests.

Acceptance: worker success alone never completes a task; verifier evidence is required; repair loops stop at configured limits.

## M6 — Isolation, audit and security

- [x] Implement conservative Git worktree create/list/remove; dirty root and dirty worktree are refused, removal is non-forced and preserves branch.
- [ ] Define safe workspace cleanup and rollback beyond clean worktree removal; preserve untracked/modified user files.
- [ ] Run worktree integration tests on Windows and Linux; CI run `50494208377` passed all 8 Windows/Linux × Python 3.11–3.14 jobs (tests, lint, formatting and compilation).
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


## New integrated implementation batch (2026-12-19)

- [x] Read-only dependency scheduler in `src/aeo/scheduler.py`; CLI `aeo task ready`.
- [x] Scheduler tests for ready/blocked tasks, completed dependencies, unknown dependencies, cycles, duplicate IDs and invalid states.
- [x] Independent configured command verifier in `src/aeo/verification.py`; CLI `aeo task check <task_id>`.
- [x] Verifier requires interactive `VERIFY`, argv-only commands, shell disabled, 1–3600 second timeouts, bounded output and a report in `.aeo/reports`.
- [x] Task completion occurs only if every configured check exits zero; failed checks leave task awaiting verification.
- [ ] Fresh CI and Windows acceptance pending. Latest code commits: scheduler `4e2b66f`, CLI `9b47113`, tests `a03e2dc`, verifier `c105267`, verifier tests `5476fd5`, CLI `966e580`. Documentation commits follow.


## Second integrated batch (2026-12-19)

- [x] Git task worktree lifecycle in `src/aeo/worktrees.py`: requires explicit approval, repository-root workspace, clean root, safe task ID and absent destination; removes only clean managed worktrees without force and preserves branch.
- [x] CLI `aeo worktree create|list|remove`; create requires existing task and interactive WORKTREE confirmation; remove requires REMOVE confirmation.
- [x] Tests cover create/list/remove, branch preservation, dirty-root refusal, dirty-worktree preservation, approval and path-safe task IDs.
- [ ] Validate worktree tests and full 8-job CI matrix; latest run `50494043745` is in progress.
- [ ] User Windows acceptance for scheduler, verifier and worktree batch remains required.


## Latest integrated MVP work (2026-12-19)

- Scheduler: `aeo task ready` reports runnable/blocked/active/completed tasks without execution.
- Verifier: `aeo task check <task_id>` runs configured checks after interactive approval; pass-only completion and local reports.
- Worktrees: `aeo worktree create|list|remove` with clean-root/clean-removal safeguards and preserved branches.
- CI run `50494043745` exposed a pytest fixture issue and `50494134962` exposed two CLI lint findings; both were fixed. Latest full matrix run `50494208377` passed 8/8 jobs on head `671bec1`.
- No CI or Windows acceptance is claimed for the latest integrated batch until the full matrix is green.


## CI acceptance checkpoint — 2026-12-19

<badge>CI VERIFIED</badge> GitHub Actions run `50494208377` passed all 8 jobs: Windows and Ubuntu, Python 3.11, 3.12, 3.13 and 3.14. The run includes 85 tests plus lint, formatting and compile steps for the integrated scheduler/verifier/worktree batch. The user must still run the consolidated local Windows acceptance because CI does not validate the user's actual machine or CLI environment.


## Audit trail batch (2026-12-19)

- [x] Add metadata-only append-only JSONL audit events with dedicated cross-process locking and SHA-256 hash chaining.
- [x] Record task creation, manual completion, human-reviewed retry and worker-run completion.
- [x] Add `aeo audit list --limit N` and `aeo audit verify`.
- [x] Add tests for lifecycle event recording, bounded listing and tamper detection.
- [ ] Run fresh CI and user Windows validation for this batch.
- [ ] Expand event coverage to specification, verifier, recovery and worktree actions after the core audit contract is accepted.
- [ ] Add a signed or remote audit anchor only if the threat model requires protection against full local-log rewrite.
