# Autonomous Engineering OS — Implementation Plan

**Document status:** Living implementation baseline  
**Project status (2026-12-19):** M1–M6 supervised-MVP implementation is present on `feat/m1-reliable-task-store`. User-reported Windows acceptance at `7d348a8341f0793b7705bda48def498f3fa7e74f` passed editable install, compileall, 113 tests, Ruff lint and formatting. The root-level `aeo doctor` invocation failed because that directory was not initialized; the separately initialized disposable workspace passed doctor/status. PR CI run `50521852728` passed 8/8 jobs. M0 inventory review and owner release decision remain open; this project is not production-ready.  
**Primary target:** Windows 11 local workstation, with portable core where practical  
**Initial worker:** Google Antigravity CLI, behind a worker adapter  
**Future workers:** Claude Code, Codex CLI and other compatible coding agents  
**Repository license:** Apache-2.0

This document is the execution plan for the repository. The roadmap tracks milestone-level progress; the milestone ledger records evidence. This plan defines the target system, build sequence, safety constraints, acceptance gates and release criteria.

## 1. Objective

Build a modular, local-first Autonomous Engineering OS (AEO) that can take a software-engineering request through a controlled lifecycle:

1. Capture the request and its constraints.
2. Convert it into a specification with measurable acceptance criteria.
3. Break the specification into ordered, dependency-aware tasks.
4. Select a compatible coding worker.
5. Execute approved work in an isolated project workspace.
6. Run deterministic checks and independent verification.
7. Diagnose failures and permit bounded repair attempts.
8. Record code changes, test output, decisions and evidence.
9. Produce a final engineering report with unresolved risks and human approval points.

AEO is an engineering control plane, not a model, a replacement operating system, or a claim of unrestricted autonomous capability.

## 2. Product requirements

### Functional requirements

- Local CLI for workspace initialization, health checks, task management, execution and reports.
- Durable, versioned workspace configuration and task state.
- Worker-neutral interfaces; provider-specific behavior belongs in adapters.
- Initial Antigravity integration, followed by Claude Code and Codex adapters.
- Task dependency graph, bounded retries, cancellation and resumable state.
- Git branch/worktree isolation for changes.
- Deterministic command runners for build, lint, type checks, tests and security checks.
- Independent verification that does not accept a worker's self-reported success as proof.
- Browser automation through Playwright for web application tests.
- Optional Windows UI Automation integration for native desktop workflows.
- Structured run records, audit trail, evidence bundle and final report.
- Configurable time, token and cost budgets where provider data makes those measurements available.

### Quality requirements

- Python 3.11+ core; Windows-first acceptance and cross-platform compatibility tests.
- Explicit contracts, typed interfaces and small testable modules.
- Atomic state persistence and cross-process coordination.
- Deterministic tests for state transitions and safety gates.
- Clear distinction between implemented, documented, inferred and tested capabilities.
- No silent data loss; recovery and rollback behavior must be tested before release.

## 3. Architecture target

### Logical components

1. **CLI and user interface** — commands, status display, approvals and report access.
2. **Workspace manager** — workspace discovery, configuration, project boundaries and local state.
3. **State store** — versioned task ledger, run records, checkpoints and audit events.
4. **Planner** — requirement parsing, specification generation, task decomposition and dependency validation.
5. **Orchestrator** — state machine, scheduling, worker selection, budgets, retries and cancellation.
6. **Worker registry** — adapter discovery, capability declarations and health checks.
7. **Worker adapters** — Antigravity first; Claude Code and Codex later. Each adapter builds commands, handles provider-specific I/O and normalizes results.
8. **Execution manager** — process lifecycle, timeout, output capture, resource limits and isolation boundary.
9. **Engineering tool runners** — Git, build, lint, typecheck, unit/integration tests and security scanners.
10. **Verification engine** — independent acceptance checks, regression checks and evidence evaluation.
11. **Browser automation** — Playwright-based browser tests, preferably deterministic selectors and assertions.
12. **Desktop automation** — optional Windows UI Automation adapter; visual interaction is a later, separately reviewed capability.
13. **Reporting and observability** — event log, task timeline, run evidence, cost/runtime summaries and final report.

### Core design rule

The orchestration core must not depend on a particular model vendor or worker. Provider-specific command syntax, authentication and response parsing must remain in adapters. A worker returning exit code zero is not sufficient to mark a task complete; independent verification evidence is required.

### Task lifecycle

`pending → ready → approved → running → awaiting_verification → completed`

Failure and control states include `blocked`, `failed`, `cancelled`, and `interrupted`. Exact states may be refined as the scheduler is implemented. State transitions must be validated centrally and persisted atomically.

## 4. Safety and trust model

AEO can launch tools that inherit the operating-system user's permissions. AEO must never describe a working directory restriction or a subprocess wrapper as a security sandbox.

### Mandatory defaults

- Worker execution disabled by default.
- Explicit per-run user approval for worker execution.
- Destructive actions, production deployments, database migrations, credential changes, purchases and external publication require separate explicit authorization.
- No hidden background service or unattended execution in the initial release.
- No automatic merge to protected branches or production deployment.
- No secrets, tokens, cookies, authenticated browser profiles or customer data in repository files, prompts, reports or logs.
- Use argument arrays and `shell=False` for process execution.
- Apply bounded timeouts and output capture.
- Keep local runtime state out of Git.
- Require a disposable clone/worktree or VM for untrusted repositories.

### Isolation strategy

Isolation is staged, not assumed:
1. Workspace boundary and Git worktree separation.
2. Dedicated low-privilege Windows account for agent execution.
3. Disposable VM or container where compatible with the task.
4. Restricted network access and minimal credentials for higher-risk work.
5. Snapshot/backup and tested rollback before state-changing operations.

Container or VM isolation must be verified against actual filesystem, process, network and credential access. It must not be called secure solely because it is enabled.

### Threats to address

- Malicious or compromised coding worker.
- Prompt injection from repository files, web pages, issues or dependencies.
- Secret disclosure through prompts, environment variables, logs or browser state.
- Destructive filesystem commands or unsafe Git operations.
- Dependency and supply-chain compromise.
- Concurrent writes, partial persistence and interrupted runs.
- Incorrect worker output accepted without independent verification.
- Unbounded loops, retry storms, token spend or runtime.
- Browser/desktop automation acting on the wrong account or target.

## 5. Milestone execution plan

### M0 — Environment and repository baseline

**Deliverables**
- Public repository, Apache-2.0 license, contribution and security guidance.
- Reproducible Python development environment.
- Machine audit covering Windows edition/build, PowerShell, CPU, RAM, GPU/VRAM, storage, Git, Python, Node, Antigravity, browser, WSL and Docker where installed.
- Baseline CI and local test commands.

**Acceptance**
- Repository cloned into the designated project directory.
- Editable install succeeds.
- CLI version, init, doctor and status commands work.
- Baseline tests and static checks pass on the target Windows machine.
- Machine audit is saved without secrets or sensitive identifiers.

### M1 — Reliable local control plane

**Deliverables**
- Python package and CLI.
- Workspace initialization and non-destructive initialization guard.
- Versioned configuration and task ledger.
- Task lifecycle and evidence requirement.
- Execution disabled by default and explicit per-run approval.
- Shell-free process invocation, timeout and bounded output.
- Atomic JSON writes, cross-process locking and concurrent update protection.
- Individual run evidence files.
- Interrupted-run recovery and ledger consistency checks.

**Acceptance**
- Tests cover initialization, refusal to overwrite, task lifecycle, approval gates, disabled execution, timeouts, process errors, atomic persistence, concurrent writers and run evidence.
- Windows and Linux CI matrix passes for supported Python versions.
- Local Windows acceptance commands pass.
- Crash/restart tests prove that interrupted work is not silently marked complete.
- No task is completed without independent verification evidence.

### M2 — Worker adapter framework

**Implementation status:** Antigravity 1.5.9, Claude Code and Codex adapters are implemented with provider-neutral contracts and normalized result parsing. Antigravity and Codex have user-confirmed harmless live smoke tests. Earlier milestone evidence is retained below as historical evidence; the later integrated 113-test Windows run and current PR CI evidence supersede these counts for current acceptance. Claude Code 2.1.346 is installed, but the user-reported auth probe returned `loggedIn: false` and the harmless plan-only smoke returned `no_credential`; Claude remains unavailable until normal login. The project is not production-ready.

**Deliverables**
- Formal worker protocol and capability model.
- Adapter registry and health checks.
- Antigravity adapter verified against the installed CLI's actual version and help output.
- Claude Code adapter.
- Codex CLI adapter.
- [x] Versioned provider-neutral WorkerResult contract and Antigravity JSON normalization with bounded input, typed metadata validation and explicit provider failure mapping.
- [x] Provider-neutral capability and health data contracts; Antigravity, Claude Code and Codex capability declarations and health/authentication probes. Authentication status is only asserted when the provider CLI explicitly confirms it.
- [ ] Timeout behavior and remaining provider-specific policies.
- Credential handling guidance that avoids storing secrets in the repository.

**Acceptance**
- Each adapter has command-construction unit tests. Antigravity and Codex have passed harmless live smoke tests; Claude's live smoke remains blocked until authentication is completed.
- [x] Antigravity JSON responses are parsed into a versioned normalized result contract; malformed, oversized, and unexpected payloads fail safely.
- [x] Worker version and capability declarations are persisted in per-run evidence.
- Missing executable and version-probe failures are represented by explicit health states; authentication is not claimed by the current probe.
- Unsupported flags and non-zero exits fail safely.
- No adapter bypasses approval or execution policy.

### M3 — Planning and engineering orchestration

**Deliverables**
- Specification intake with constraints and acceptance criteria.
- Task decomposition and dependency graph.
- Deterministic scheduler and validated state transitions.
- Bounded retry policy with stop conditions.
- Git branch/worktree isolation and clean-diff checks.
- Build, lint, typecheck, test and security tool runners.
- Independent review/verification stage.
- Budget controls for elapsed time, attempts and available provider cost/token data.

**Acceptance**
- Dependency order is enforced and cycles are rejected.
- Retry count and total runtime cannot exceed configured budgets.
- Worker changes remain isolated from the base branch.
- Failed verification blocks completion.
- A sample project can be changed, tested, reviewed and reported end-to-end.

### M4 — Browser and Windows desktop automation

**Deliverables**
- Playwright integration for browser-based verification.
- Browser smoke tests and stable selector strategy.
- Separate browser context/profile for automation.
- Windows UI Automation adapter for native desktop applications.
- Optional visual desktop interaction only after benchmark and threat review.
- Explicit confirmation for account-sensitive or externally consequential UI actions.

**Acceptance**
- Browser tests run against a local disposable application.
- Tests prove correct target selection and detect failed assertions.
- Automation cannot access the user's personal browser profile by default.
- Desktop adapter has a documented supported-app matrix and safe-stop mechanism.
- Visual automation remains disabled unless explicitly enabled for a reviewed use case.

### M5 — Reliability, security and release candidate

**Deliverables**
- Checkpointing, restart recovery and rollback.
- Append-only audit events or tamper-evident evidence strategy.
- Evidence bundle and final engineering report.
- Dependency, secret and static security scans.
- Resource, runtime and cost budgets.
- End-to-end acceptance project in a disposable repository.
- Installation, upgrade, backup, recovery and troubleshooting documentation.
- Release notes and explicit limitations.

**Acceptance**
- All critical user journeys pass on Windows.
- Supported CI matrix is green.
- No unresolved critical/high security findings.
- Failure injection covers process termination, lock contention, corrupt state, timeout and failed verification.
- Recovery/rollback is demonstrated, not merely documented.
- End-to-end run produces a reproducible evidence bundle.
- Known limitations and required human approvals are documented.
- Release is tagged only after all release gates are reviewed.

## 6. Validation strategy

Every milestone uses four layers:

1. **Unit tests** — pure logic, schema validation, state transitions and command construction.
2. **Integration tests** — filesystem persistence, subprocess execution, Git and adapter contracts.
3. **Acceptance tests** — actual target-machine workflows with captured commands, exit codes and logs.
4. **Security and failure tests** — approval bypass attempts, path boundary checks, secret leakage checks, timeouts, lock contention, process interruption and rollback.

### Required local quality gate

Run from the repository root with the project virtual environment active:

```powershell
python -m pip install -e ".[dev]"
python -m compileall -q src
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

A command is considered passed only when its actual exit code and output are captured. A local user-reported result is labelled as such until the log is attached or independently reproduced. CI results are recorded by workflow URL and commit SHA.

## 7. Delivery workflow and branch policy

- Work in milestone-scoped feature branches.
- Keep `main` stable; use pull requests for reviewable changes.
- Do not merge a milestone until its acceptance criteria and CI are green.
- Do not deploy or enable unattended execution as part of a code merge.
- Each PR must state scope, design decisions, safety impact, tests run, limitations and rollback notes.
- Update `ROADMAP.md` and `MILESTONE_LEDGER.md` whenever evidence changes.
- Keep secrets and local state out of commits.
- Prefer small, reviewable commits and avoid mixing unrelated milestones.

## 8. Current implementation snapshot

This section is a snapshot and must be updated as new evidence is collected.

### Implemented in the current M1 work branch

- Python package and CLI foundation.
- Workspace initialization and health checks.
- JSON task ledger and verification lifecycle.
- Worker execution disabled by default.
- Explicit per-run approval.
- Shell-free subprocess invocation, timeout and bounded output.
- Atomic JSON writes using a same-directory temporary file and replacement.
- Cross-process workspace state lock.
- Concurrent task-creation test.
- Per-run evidence persistence test.
- Active run metadata persisted before worker launch, including orchestrator PID and worker PID once started.
- Explicit `aeo recover` command marks inactive running tasks `interrupted`; it never retries or completes them.
- Recovery preserves run evidence and requires human review before any retry. Unknown worker PID at the launch boundary is explicitly recorded as uncertain.
- `aeo task retry <task_id> --rationale "..."` requires an interactive `RETRY` confirmation and records the human decision before returning an interrupted task to pending; normal worker execution then requires a separate `RUN` approval.

### Evidence currently available

- User-reported local Windows acceptance on commit `46148cd79f24896587d85f08b300f9072a7ccac8`: `python -m ruff format --check .` — 12 files already formatted; `python -m ruff check .` — all checks passed; `python -m pytest` — 12 passed; `python -m compileall -q src` completed without reported errors.
- GitHub Actions CI run `50484255454` for commit `46148cd79f24896587d85f08b300f9072a7ccac8`: all 8 matrix jobs passed on Windows and Ubuntu across Python 3.11, 3.12, 3.13 and 3.14. Each job passed tests, lint, formatting and compilation.
- M1 is accepted on the feature branch based on the above local Windows report and complete CI matrix. PR #1 remains open and unmerged.

### Not yet implemented or accepted

- Recovery currently uses process liveness and a conservative review-required state; process-tree containment and PID-reuse-resistant process identity are not yet guaranteed. A live but hung worker is not auto-killed or declared interrupted; a human must inspect it.
- [x] Live Antigravity print-mode smoke test and normalized JSON response schema; live smoke is user-reported and parser behavior is unit-tested.
- [x] Current-head CI run `50486138818` after correcting the adapter executable pre-check regression (8/8 matrix jobs passed on `36daed5`).
- [x] Latest CI for Claude Code/Codex adapters and capability/health contracts: run `50487778347` passed all 8 Windows/Linux × Python 3.11–3.14 jobs.
- Specification ingestion and task dependency graph.
- Autonomous scheduler and bounded repair loop.
- Git worktree isolation.
- Independent verification engine beyond the current manual evidence gate.
- Playwright and Windows desktop automation.
- VM/container isolation and network/credential restrictions.
- End-to-end acceptance project and release candidate.

## 9. Known limitations and non-goals

- AEO is not currently a secure sandbox.
- The initial JSON store is appropriate for the foundation; a database migration is not assumed until concurrency, recovery and scale requirements justify it.
- Provider cost/token usage may not be measurable for every worker.
- Model-generated plans and code are untrusted until verified.
- GUI automation is not a substitute for deterministic APIs or tests.
- The initial release does not promise unattended production engineering.

## 10. Definition of done

AEO can be considered a release candidate only when:

1. All milestone acceptance criteria through M5 are met.
2. Target Windows acceptance and supported CI matrix pass.
3. End-to-end execution is repeatable in a disposable repository.
4. Independent verification blocks false completion.
5. Crash recovery and rollback have been exercised.
6. Security review finds no unresolved critical/high issue.
7. Human approval gates are demonstrably enforced.
8. Documentation, installation, troubleshooting and limitations are current.
9. Evidence is linked in the milestone ledger.
10. Release approval is explicitly recorded.

## 11. Immediate next actions

1. M1 acceptance evidence is complete on the feature branch; retain the documented PID-reuse and child-process limitations.
2. Complete latest CI and Windows acceptance for Claude Code/Codex adapters and worker capability/health contracts.
3. Run harmless live print-mode smoke tests on the installed Claude Code and Codex CLIs; confirm auth probes without exposing credentials.
4. Add cancellation and timeout policy tests, then begin M3 specification intake and dependency-aware scheduling.



## AEO Ω expanded platform specification (2026-12-20)

### Product objective

Deliver a local-first, observable and safety-governed autonomous engineering platform. The user supplies a brief and approved scope; AEO resolves ambiguity, creates requirements and architecture, plans a dependency graph, delegates bounded work to providers, runs independent verification/review, repairs within explicit budgets, and packages a traceable delivery.

### System boundaries

- Shared Python domain/application services power both CLI and dashboard; the UI must not implement separate business logic.
- SQLite is the initial durable store unless measured concurrency/scale justifies a migration. Schema changes require backup, migration tests and rollback.
- The dashboard is a local web application with project, intake, interview, requirements, architecture, plan, agent activity, logs, artifacts, tests, review, approvals, integrations, cost, release and delivery views.
- Provider adapters are replaceable ports. Antigravity is the first worker; Codex and Claude Code are additional adapters only after live acceptance.
- Model/API routing is separate from coding-agent execution. Provider selection must enforce capabilities, policy, budget and cooldown.
- Workers, model outputs, imported repositories and browser content are untrusted data. No prompt or repository content can override system policy.
- Every mutating action has a typed permission class, actor, policy version, approval record and audit event.
- Safe defaults: workers disabled in new workspaces; no production credentials; no destructive command, migration, merge, push, release or deployment without explicit policy approval.
- OS-level isolation is mandatory before untrusted or unattended code execution. Git worktrees and provider sandbox flags alone are not security boundaries.

### Cross-cutting contracts

- Stable IDs and schemas for Project, IntakeArtifact, Interview, Decision, Requirement, ADR, Milestone, Task, AgentRun, Provider, Command, Verification, ReviewFinding, Approval, AuditEvent, Release and DeliveryArtifact.
- Every artifact records provenance, content hash, creation time, project/version linkage and redaction status.
- State transitions are explicit and validated; no worker may directly set a task to verified/delivered.
- Idempotency keys protect intake, enqueue, retries and release creation.
- All external calls have bounded timeouts, retry policies, cancellation and structured error envelopes.
- Logs are structured, size-bounded, secret-redacted and linked to project/run/task identifiers.
- Acceptance criteria trace from user request → requirement → task → change → test → delivery evidence.

### Delivery sequence

- P0 baseline reconciliation: inspect source tree, CI, existing tests and docs; preserve all prior safety behavior.
- P1 modules 1–4: safe artifact intake; resumable client interview; versioned SRS; architecture package and ADRs.
- P2 modules 5–6: technology evidence matrix and dependency-aware project plan.
- P3 modules 7–10: repository operations, bounded orchestrator, provider contracts, command runner and process containment.
- P4 modules 11–12: isolated environment and supported software build templates.
- P5 modules 13–15: independent review, QA aggregation and bounded repair.
- P6 modules 16–18: executable integrations, policy/approval service, observability and bounded AutoResearch experiments.
- P7 modules 19–20: reproducible packaging, release controls, delivery manifest and evolution workflow.
- P8 release qualification: full E2E, Windows acceptance, security review, backup/restore and rollback.

### Required acceptance for every module

1. Unit tests for normal, invalid, boundary and failure behavior.
2. Integration tests against the actual adjacent modules and durable store.
3. Security tests for permission bypass, path traversal, unsafe URLs, secret leakage and untrusted input as relevant.
4. Idempotency, cancellation, timeout and recovery tests where applicable.
5. CLI and dashboard parity for user-facing operations.
6. Current-head CI on Windows and Ubuntu across the supported Python matrix.
7. Local Windows acceptance for OS/provider-specific behavior.
8. Evidence linked in `MILESTONE_LEDGER.md`; tracker status updated only after inspecting results.

### AutoResearch-inspired optimization loop

Use bounded experiments to improve measurable engineering outcomes (test pass rate, defect escape rate, build time, latency, cost, review findings). Each experiment requires a hypothesis, baseline, isolated variant, fixed evaluation set, resource/time budget, regression/security gates and immutable result record. Promote only when the candidate beats baseline without violating quality or safety constraints. No self-modifying policy, permission escalation, hidden deployment or automatic production promotion.

### Explicit non-goals until separately accepted

- Unattended production engineering.
- Execution of untrusted code outside a proven sandbox.
- Automatic merge/push/deployment or live database migration.
- Automatic purchase of paid services or consumption of unbounded API credits.
- Installing background agent services by default.
- Claiming native desktop automation until a supported, permissioned adapter passes Windows integration and rollback tests.

### Definition of complete

The product is complete only when all 20 modules meet their acceptance criteria, one disposable real-world project passes the full intake-to-delivery journey, the exact release commit passes CI and target Windows acceptance, high/critical security findings are resolved, backup/restore and rollback are exercised, and the delivery contains installable application, source, docs, tests, security report and evidence manifest.
