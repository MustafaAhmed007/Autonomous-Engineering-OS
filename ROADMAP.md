# Roadmap

Milestones are evidence-driven. Files existing or an agent reporting success do not prove completion.

## M0 — Environment and repository baseline
- [x] Create public GitHub repository.
- [x] Add Apache-2.0 license and governance baseline.
- [ ] Audit Windows, PowerShell, CPU, RAM, GPU/VRAM, storage, Git, Python, Node, Antigravity, browser, WSL and Docker.
- [ ] Clone repository into the designated local project directory.
- [x] Run tests and CI on the target Windows environment: latest head `4e5fa51` passed 53 tests, Ruff lint/format and compileall (user-reported); CI run `50487778347` passed all 8 Windows/Linux × Python 3.11–3.14 jobs. Full M0 hardware/dependency audit remains open.

## M1 — Local control-plane foundation
- [x] Python package and CLI foundation.
- [x] Workspace initialization.
- [x] JSON task ledger and explicit verification lifecycle.
- [x] Worker execution disabled by default.
- [x] Interactive approval, shell-free subprocess invocation and timeout.
- [x] Add atomic JSON writes and cross-process ledger locking.
- [x] Add concurrent task-creation and run-evidence tests.
- [x] Verify baseline checks on Windows and supported Python versions (user-reported d7d2edf; 8 tests).
- [x] Add conservative interrupted-run recovery and explicit `aeo recover` command.
- [x] Add interactive human-reviewed retry with rationale and a separate execution approval.
- [x] Validate recovery tests and full quality gate on Windows (user-reported: 12 passed; Ruff format/lint and compileall passed on `46148cd`).
- [x] Confirm complete CI matrix on recovery commit (GitHub Actions run `50484255454`: 8/8 Windows/Linux jobs across Python 3.11–3.14 passed).
- [x] Document PID reuse and child-process limitations; interrupted work remains review-required. Further hardening remains future work.

## M2 — Worker adapters
- [x] Capture Antigravity CLI 1.5.9 version and installed help contract (user-provided).
- [x] Implement Antigravity print-mode invocation builder with plan-mode default, JSON output default, optional sandbox flag, and no permission bypass.
- [x] Route AEO Antigravity runs through the dedicated adapter; retain generic worker support.
- [x] Validate harmless print-mode invocation on Windows; CLI authenticated and returned exact expected response in JSON mode (user-reported smoke test).
- [x] Run Windows quality gate after lock-file race fix: compileall, Ruff format, Ruff lint, and pytest (20 passed; user-reported on branch HEAD `771251a`).
- [x] Add provider-neutral WorkerResult schema v1 and strict Antigravity JSON parser with bounded payload size and field validation.
- [x] Persist normalized Antigravity results; malformed JSON and provider FAILED status fail the run safely.
- [x] Fix adapter executable resolution bug exposed by GitHub Actions test.
- [x] Current-head CI run `50486138818`: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation.
- [x] Implement Claude Code and Codex CLI adapters with plan/read-only invocation defaults, normalized result parsing, version probes and explicit authentication-status probes.
- [x] Add provider-neutral worker capability and health data contracts; Antigravity, Claude Code and Codex expose capability declarations and health probes (new code awaiting CI and local acceptance).
- [x] Add Claude JSON and Codex JSONL parsers; persist normalized result, worker version and capability declarations in run evidence.
- [x] Live harmless Codex smoke on Windows: Codex CLI 0.172.0 returned exact `AEO_CODEX_SMOKE_OK` using `codex exec --json --sandbox read-only --cd .`; confirmed supported flags with `codex exec --help`.
- [x] Current head `a26fd50`: user-reported Windows compileall, 53 pytest tests, Ruff lint, Ruff format and clean working tree; GitHub Actions run `50488124393` passed all 8 Windows/Linux × Python 3.11–3.14 jobs.
- [ ] Live harmless Claude Code smoke: CLI 2.1.346 is installed, but `claude auth status` returned `loggedIn: false` and plan-only print returned `no_credential`; blocked pending normal user login. Never share credentials.

## M3 — Engineering workflow
- [x] Add validated specification intake with acceptance-criterion traceability (`src/aeo/planning.py`).
- [x] Add dependency graph validation, deterministic topological ordering and cycle rejection.
- [x] Add bounded retry-policy contract (1–5 attempts; elapsed-time ceiling).
- [x] Add versioned specification persistence with schema validation and duplicate/unsafe-ID rejection (`src/aeo/specifications.py`).
- [x] Add read-only `aeo spec add`, `list`, `show` and dependency-ordered `plan` commands.
- [x] Validate specification persistence and CLI integration on Windows and CI: user-reported Windows acceptance on `4677107` (69 tests; compileall, Ruff lint/format, all specification CLI help commands; clean tree) and GitHub Actions run `50491935390` (8/8 Windows/Linux × Python 3.11–3.14 jobs passed).
- [x] Execute planning tests on Windows: user-reported `7f3735f` acceptance passed compileall, 59 pytest tests, Ruff lint, Ruff format check (22 files formatted), and clean git status.
- [x] Validate planning code in CI: run `50488592464` passed all 8 Windows/Linux × Python 3.11–3.14 jobs.
- [ ] Integrate specification tasks into the task ledger with explicit traceability and lifecycle semantics (implementation added: `aeo spec enqueue`, idempotent materialization and dependency execution gate; Windows/CI acceptance pending).
- [ ] Git branch/worktree isolation.
- [x] Build/lint/test verification commands and bounded execution/repair orchestration.\n- [ ] Browser and desktop automation adapters.

## M4 — Browser and desktop
- [ ] Playwright MCP integration and browser smoke tests.
- [ ] Windows UI Automation integration.
- [ ] Optional visual desktop adapter after benchmark and threat review.
- [ ] Browser profile and credential isolation.

## M5 — Reliability and release
- [ ] Checkpointing, recovery and rollback.
- [ ] Audit log and evidence report.
- [ ] Cost, token and runtime budgets.
- [ ] Security and dependency audit.
- [ ] End-to-end acceptance project in a disposable repository.
- [ ] Release candidate and documented limitations.

## Definition of done
1. Every acceptance criterion maps to a test or explicit inspection.
2. Tests are executed in the target environment and results captured.
3. No unresolved critical/high security findings.
4. Documentation and configuration are updated.
5. Rollback/recovery is documented for state-changing capabilities.
6. Evidence is recorded in MILESTONE_LEDGER.md.


## Current acceptance follow-up (2026-12-19)
- [ ] Fix task-graph CI lint/format failures and confirm fresh matrix (fixes committed; CI run `50492730203` was in progress at last inspection).
- [ ] Confirm Windows 11 quality gate after BOM compatibility and formatting fixes.
- [ ] Run the disposable CLI graph smoke: BOM JSON import, dependency mapping, second enqueue idempotence, pending status, and no worker execution.
- [ ] Complete M3 task graph acceptance and update `MILESTONE_LEDGER.md`.
- [ ] Track all remaining milestones and blockers in [TRACKER.md](TRACKER.md).


## Accelerated core workflow batch
- [x] Read-only dependency scheduler and `aeo task ready` command (implementation; acceptance pending).
- [x] Independent configured command verifier and interactive `aeo task check` command (implementation; acceptance pending).
- [ ] Confirm scheduler/verifier tests, lint, formatting and compile across Windows/Linux Python 3.11–3.14.
- [ ] Run consolidated Windows acceptance after the integrated batch.
- [x] Add bounded worker → independent verifier → repair orchestration with explicit approval, attempt/time budgets and metadata audit events (CI acceptance pending).
