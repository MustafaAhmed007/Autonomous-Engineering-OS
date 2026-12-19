# Roadmap

AEO is an evidence-driven, local-first engineering orchestration control plane. A feature is not accepted merely because code exists or an agent reports success. CI, user-local Windows acceptance and provider smoke tests are tracked separately.

## M0 — Environment and repository baseline
- [x] Public repository, Apache-2.0 license and governance baseline.
- [x] Windows 11 development checkout and repeatable Python virtual environment (user-reported).
- [x] Sanitized timestamped environment inventory generated locally at `.aeo/acceptance-20261219-233202/environment.json`.
- [ ] Review field-level contents and retain a redacted summary; do not commit private machine identifiers or credentials.
- **Status:** Partial pending inventory review.

## M1 — Reliable local control plane
- [x] Python package, CLI, workspace initialization and JSON task ledger.
- [x] Atomic JSON persistence, cross-process locks and concurrent update protection.
- [x] Execution disabled by default; per-run interactive approval; shell-free worker invocation.
- [x] Interrupted-run detection and human-reviewed retry; never auto-retry or auto-complete.
- [x] User Windows acceptance at 8bc94b7 and cross-platform CI evidence recorded in `MILESTONE_LEDGER.md`.
- **Status:** Accepted for supervised MVP scope.

## M2 — Provider-neutral worker adapters
- [x] Antigravity, Claude Code and Codex adapters with normalized result and capability contracts.
- [x] Safe plan/read-only invocation defaults; no permission-bypass flags.
- [x] Antigravity harmless JSON/plan smoke — user-reported pass.
- [x] Codex harmless read-only smoke — user-reported pass.
- [x] Claude auth-status probe and adapter tests.
- [x] Claude live smoke formally deferred for this MVP because the local CLI did not confirm authentication. No secrets are requested or persisted.
- **Status:** Implemented; provider-specific Claude live smoke deferred.

## M3 — Specification and task graph
- [x] Specification schema, constraints, acceptance criteria and dependency validation.
- [x] Deterministic topological order, cycle rejection and versioned persistence.
- [x] PowerShell 5.1 UTF-8 BOM-compatible JSON intake.
- [x] Idempotent task materialization with dependency/criteria traceability.
- [x] Dependency execution guard and read-only readiness scheduler.
- [x] Windows CLI planning smoke previously reported; Git-backed worker/verifier integration tests pass in CI.
- **Boundary:** Prerequisite worktree branches are not automatically committed or merged. The owner must review and explicitly integrate prerequisite work before dependent work consumes it.
- **Status:** Implemented; owner-controlled branch handoff.

## M4 — Browser and desktop automation
- [x] Optional Playwright extra and headless Chromium inspection adapter.
- [x] Fresh ephemeral browser context; no personal profile, downloads, clicks or form submissions.
- [x] Explicit BROWSER approval, HTTP/HTTPS destination policy and bounded page-text extraction.
- [x] Browser policy and adapter lifecycle regression tests.
- [x] User-reported Windows Playwright 1.66.1 / Chromium 161.0.8219.4 smoke against https://example.com (HTTP 200; no persistent profile).
- [x] Native Windows desktop automation explicitly deferred from the MVP. It is not implemented or represented as accepted.
- **Status:** Read-only browser MVP accepted; desktop automation deferred.

## M5 — Verification and orchestration
- [x] Read-only dependency scheduler.
- [x] Independent argv-only verification with explicit VERIFY approval, timeouts, reports and pass-only completion.
- [x] Bounded worker → verifier → repair orchestration with attempt and elapsed-time budgets.
- [x] Cooperative cancellation request tied to active task/run ID.
- [x] File-backed worker output and bounded direct-child stop helper.
- [x] CI regression coverage for success, failed verification → repair, attempt exhaustion, cancellation and inherited-output handling.
- [x] User Windows quality acceptance at 8bc94b7 (113 tests, compile, Ruff and CLI help).
- [x] User-reported Windows 113-test suite at 8bc94b7 includes cancellation, recovery, worktree, Git-backed end-to-end and orchestration tests.
- **Status:** Accepted for supervised MVP; no process-tree containment claim.

## M6 — Worktrees, audit and security
- [x] Git task worktree create/list/remove with approval, clean-root/clean-removal guards and branch preservation.
- [x] Worker and verifier run in the same registered task worktree; control-plane state remains in the control workspace.
- [x] Cross-platform CI run 50520509413 passed all 8 Windows/Ubuntu × Python 3.11–3.14 jobs, 113 tests per job plus Ruff and compile.
- [x] Metadata-only append log with cross-process lock, sequence numbers and SHA-256 hash chain.
- [x] Audit events for task lifecycle, worker approval/run, verification, orchestration, specification, recovery, cancellation and worktree operations.
- [x] User Windows audit smoke created one event and verified a valid one-event chain.
- [x] Static threat review documented in `docs/SECURITY_REVIEW.md`.
- [x] User-reported Windows 113-test suite exercises test-worker worktree execution and independent verification.
- **Boundary:** No OS-level isolation, guaranteed process-tree termination, hard output-spool quota, network egress restriction or credential broker. Do not use for untrusted code or unattended production work.
- **Status:** Accepted for supervised trusted-project MVP; OS-level isolation remains out of scope.

## M7 — End-to-end acceptance and release
- [x] Git-backed specification → enqueue → approved worker → independent verifier test; task output is confined to the task worktree.
- [x] Automated failed verification → bounded repair → successful re-verification tests.
- [x] Automated cancellation and interrupted-run recovery tests.
- [x] Non-empty audit-chain CI coverage and local Windows one-event audit smoke.
- [x] README, tracker, roadmap, architecture/security notes and release instructions reconciled.
- [x] User-local Windows 113-test suite at code-equivalent head 8bc94b7 includes Git-backed specification → enqueue → worker → verifier, failed-verification repair, cancellation, recovery and worktree tests.
- [ ] Review the locally generated machine inventory field-by-field and retain a sanitized summary.
- [x] Documentation CI run 50521591528 passed all 8 jobs on baseline 2e521a; subsequent commits are documentation-only.
- [ ] Review the sanitized machine inventory and record the owner release/merge decision.
- **Status:** Release candidate pending M0 inventory review and owner decision. PR #1 remains draft/unmerged.

## Definition of done
1. Every acceptance criterion maps to a deterministic test or documented inspection.
2. No test is marked passed without inspected CI or user-provided output.
3. No worker bypasses execution approval or independent verification.
4. Retry, timeout and cancellation behavior is bounded and limitations are explicit.
5. Browser inspection cannot silently click, submit forms or download files.
6. No unresolved critical/high issue exists within the explicitly limited supervised, trusted-project MVP threat model.
7. Documentation, tracker and milestone ledger agree.
8. Target-machine release acceptance is complete.
9. PR merge and any production deployment remain separate explicit owner decisions.



## AEO Ω — product expansion roadmap (2026-12-20)

The existing supervised MVP remains the safety foundation. The expanded target is a local-first engineering platform that accepts a project brief, conducts a client interview, produces approved requirements and architecture, plans work, delegates to coding agents, constructs and verifies software, packages deliverables, and supports controlled evolution.

### Product modules and phase mapping

1. Intake (files, PDFs, images, URLs, repositories) — P1.
2. Client interview and decision memory — P1.
3. SRS, user stories, NFRs and acceptance criteria — P1.
4. Architecture, threat model and ADRs — P1.
5. Technology selection using dated evidence — P2.
6. Milestone/task DAG planning — P2.
7. Git repository, branch and worktree lifecycle — P3.
8. Bounded dependency-aware agent orchestration — P3.
9. Antigravity-first provider adapters; Codex/Claude future-ready — P3.
10. Safe command execution and process containment — P3.
11. Reproducible environments and real sandboxing — P4.
12. Software construction templates and build pipeline — P4.
13. Independent code review and separation of duties — P5.
14. Automated QA and acceptance evidence — P5.
15. Test-driven bounded repair and rollback — P5.
16. Executable integration hub (not a registry-only façade) — P6.
17. Security policies, approvals, secrets and audit — P6.
18. Monitoring, cost/health metrics and bounded AutoResearch loop — P6.
19. Build/package/release/deployment gates — P7.
20. Delivery manifest, documentation and versioned change requests — P7.

### Release gates

- All 20 modules have code, tests, failure-path tests and evidence; no placeholder module may be represented as complete.
- Cross-module workflow succeeds in a disposable project from intake through delivery.
- Independent verifier, security reviewer and approval engine cannot be bypassed by the worker.
- Untrusted projects run only inside a demonstrated OS-level sandbox with explicit filesystem, network, process, resource and credential restrictions. Until then, trusted-project supervised mode only.
- Target Windows acceptance and supported CI matrix pass on the exact release commit.
- Reproducible packaging, rollback, backup/restore and a complete evidence manifest are validated.
- Production deployment remains a separate approval and is not implied by a successful local release.
