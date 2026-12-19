# Milestone Ledger

| Milestone | Status | Evidence | Blockers |
|---|---|---|---|
| M0 repository creation | Complete | Public repository and Apache-2.0 license verified | None |
| M0 machine audit | Pending | User has supplied Windows 11 / PowerShell 5.1 / Python environment context; current full hardware and dependency audit not yet captured | Run the documented M0 audit |
| M1 foundation | Complete | User-reported Windows acceptance on commit `46148cd79f24896587d85f08b300f9072a7ccac8`: Ruff format (12 files), Ruff lint, pytest (12 passed), and compileall all passed. GitHub Actions CI run `50484255454` for the same commit: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation. PR #1 remains open and unmerged. Recovery uses conservative PID liveness checks; PID reuse and descendant-process containment remain documented limitations. | None for M1; limitations remain tracked for later hardening |
| M2 worker adapters | In progress | User-reported Windows acceptance on `4e5fa51`: compileall clean; pytest 53 passed; Ruff lint passed; Ruff format check reported 20 files already formatted; clean working tree. GitHub Actions run `50487778347` for `4e5fa51`: all 8 Windows/Linux × Python 3.11–3.14 jobs passed. User-reported Codex CLI `0.172.0` harmless read-only smoke returned exact `AEO_CODEX_SMOKE_OK`. Antigravity CLI `1.5.9` harmless JSON smoke returned `SUCCESS` and exact expected response. Claude Code `2.1.346` is installed but `claude auth status` returned `loggedIn: false`; plan-only smoke returned `no_credential` / `Please run /login`. README synchronization at `8a242e5` is user-confirmed by clean fast-forward pull; no new code validation was performed on this documentation-only head. | Authenticate Claude Code normally and rerun its harmless plan-only smoke test; do not share credentials or tokens |
| M3 engineering workflow | In progress | Added `src/aeo/planning.py` and `tests/test_planning.py`: structured specification intake, criterion/task traceability, dependency validation, deterministic topological ordering, cycle rejection and bounded retry-policy validation. User-reported Windows quality gate on `7f3735f`: compileall clean; pytest 59 passed; Ruff lint passed; Ruff format check reported 22 files already formatted; clean working tree. GitHub Actions run `50488592464` for `7f3735f`: all 8 Windows/Linux × Python 3.11–3.14 jobs passed. Current README-only head `8a242e5` was pulled by user with clean working tree; no code changed since the validated code commit. Added `src/aeo/specifications.py`, versioned `.aeo/specifications/<id>.json` persistence, duplicate/unsafe-ID rejection, revalidation on load, and read-only `aeo spec add|list|show|plan` commands with tests in `tests/test_specifications.py`. GitHub Actions run `50491080429` exercised the first implementation: 68 tests passed and one empty-ID error-message assertion failed across the matrix. The service was corrected in `ba1ef75` to reject empty/unsafe identifiers consistently before intake. User Windows acceptance on `4677107`: `python -m compileall -q src` clean; `python -m pytest` reported 69 passed; Ruff lint passed; Ruff format check reported 24 files already formatted; `aeo spec`, `add`, `list`, `show` and `plan` help commands succeeded; working tree clean and branch synchronized. GitHub Actions run `50491935390` on commit `4677107c43a3742ce62e31c85feda7ffe7305b89`: all 8 Windows/Linux × Python 3.11–3.14 jobs passed tests, lint, formatting and compilation. Earlier run `50491210709` failed only on the unused `json` import; fixed in `5da4bf8`. Specification persistence and read-only CLI slice is accepted. Added `materialize_specification_tasks` and `aeo spec enqueue` to create dependency-linked, traceable pending ledger tasks without launching workers. Enqueue is idempotent for a complete graph and rejects partial/inconsistent materialization. `run_task` now blocks a dependent task until all referenced tasks are completed. Added tests for materialization, traceability, idempotence, partial graph rejection, CLI behavior and dependency execution gating. This implementation is awaiting Windows acceptance and fresh CI; no passing result is claimed. Scheduling, parallel work, worktree isolation and independent verification remain unimplemented. | Integrate specification tasks with explicit task graph lifecycle and add worktree isolation |
| M4 browser/desktop | Not started | — | Select and verify integrations |
| M5 release | Not started | — | Previous milestones |

## Evidence rules
- Complete means the listed acceptance evidence exists and has been inspected.
- In progress means implementation exists but acceptance is incomplete.
- Blocked means a dependency or safety issue prevents progress.
- Never infer a passing test from source inspection or an agent statement.
- Record command, environment, exit code, date, and log path for every test run.
- User-reported local results are labelled as user-reported until CI logs or reproducible local logs are attached.
- CI run 50485237710 failed on all 8 matrix jobs because the Antigravity orchestration test reached a generic PATH pre-check before the mocked adapter executable; fixed by resolving the executable inside the generic-worker branch. CI run 50485743125 exposed an E501 fixture line, fixed in `387924c`. Current-head CI run `50486138818` then passed all 8 matrix jobs on commit `36daed5`.
- Recovery never auto-retries or marks a task complete. A human-reviewed retry records a rationale and still requires separate RUN approval. PID liveness is not a security boundary and does not prove descendant processes have stopped.

- User-reported Windows acceptance on `36daed5`: `python -m compileall -q src` exited cleanly; `python -m pytest` reported 32 passed; `python -m ruff check .` passed; `python -m ruff format --check .` reported 16 files already formatted; `git status --short` was empty.
- Commits after `36daed5` add `WorkerCapabilities`, `WorkerHealth`, Antigravity capability declarations and an executable/version availability probe. The probe deliberately does not claim authentication status. These changes are not yet validated by CI or user Windows execution.

- Provider CLI behavior is grounded in official CLI references inspected 2026-12-19: Claude Code print mode, JSON output, permission modes and `auth status`; Codex `exec --json`, `--sandbox read-only`, `--ask-for-approval on-request`, and `login status`. No live Claude Code or Codex execution has yet been claimed.
- Feature-branch code commit `4e5fa51` passed user-reported Windows quality acceptance and the complete 8-job CI matrix; later planning code commit `7f3735f` also passed user-reported Windows acceptance (59 tests) and CI run `50488592464` (8/8). README and milestone documentation were pulled by the user through `2d858b6`; M3 specification persistence/CLI code is now on the branch; latest user Windows validation and lint correction are recorded in the M3 row above. Live Antigravity and Codex harmless smoke tests passed; Claude is installed but unauthenticated, so M2 remains in progress. A read-only Codex sandbox is not an AEO security boundary; AEO still does not claim secure sandboxing.


## 2026-12-19 — task graph acceptance follow-up

- User-reported Windows run on head `9430b0d`: compileall passed and pytest reported 74 passed. Ruff lint failed on import ordering, an unused import and an overlong line; Ruff format check identified three files requiring formatting. The disposable CLI smoke then exposed a Windows PowerShell 5.1 UTF-8 BOM incompatibility: `Set-Content -Encoding UTF8` generated a BOM and `aeo spec add` rejected it. The subsequent plan/enqueue errors were downstream of the failed add; no graph was created.
- GitHub Actions run `50492288368` for the prior task-graph head completed with test steps passing but lint failing across the matrix. This is not a passing CI result.
- Follow-up commits `c8ac31c`, `44d9bea` and `d3d2add` update CLI input to use `utf-8-sig`, apply import/format cleanup, remove the unused test import and add a BOM regression test. These changes are awaiting fresh CI and user Windows acceptance; no pass is claimed.
- Added `TRACKER.md` as the operational checklist for remaining work. The tracker must be updated alongside this ledger at meaningful acceptance checkpoints.


## 2026-12-19 — user Windows task-graph smoke acceptance

- User-reported on local branch head `fbd742d`: compileall passed; pytest reported 75 passed; Ruff lint passed; Ruff format check failed only on formatting in `src/aeo/specifications.py` and `tests/test_core.py`.
- User successfully ran the disposable Windows PowerShell 5.1 workflow: BOM JSON `spec add`, dependency-ordered `spec plan`, first `spec enqueue`, second idempotent enqueue (`created: false`), and `task list`. The task ledger showed two pending tasks, with T-2 linked to T-1. The CLI explicitly reported `execution_started: false`; no worker launched. This is user-reported functional acceptance of the current enqueue workflow, not full quality-gate acceptance.
- Follow-up code changes format the affected files, strengthen idempotence checks to reject altered task dependencies/acceptance-criteria mappings, and guard generated task IDs against collisions with existing ledger IDs. Added regression tests for corrupted graph links. Latest head: `7df18ba67bc3eaadb88059b6a2d0fa9b237c2d39`. CI run `50493099834` is in progress; no pass is claimed yet.


## 2026-12-19 — accelerated scheduler and independent verifier batch

- User-reported Windows result on `1620295`: compileall passed; pytest reported 77 passed; Ruff lint passed; Ruff format check failed on two remaining formatting differences. This is not a full quality-gate pass.
- CI run `50493165194` on `1620295`: all 8 matrix jobs passed tests and Ruff lint; all 8 failed only at Ruff formatting. Formatting fixes were committed in `b322d67` and `046fc45`; their fresh CI acceptance is pending.
- Added read-only dependency scheduler `src/aeo/scheduler.py` and `aeo task ready`. It validates duplicate IDs, states, dependency references and cycles; reports runnable, blocked, active and completed tasks without executing workers.
- Added independent command verifier `src/aeo/verification.py` and interactive `aeo task check <task_id>`. Configured argv-only checks run without a shell, require explicit VERIFY approval, enforce bounded timeouts/output and persist reports. A task is completed only when every configured check exits zero; failed checks leave it awaiting verification.
- Added scheduler and verifier tests and updated README, architecture, security and tracker documentation. Latest implementation head before docs: `966e5802f80df63d057d24b85259e758bb4044ed`. Fresh CI and user Windows acceptance are pending; no pass is claimed.


## 2026-12-19 — task worktree isolation implementation

- Added `src/aeo/worktrees.py` and `aeo worktree create|list|remove`.
- Creation requires interactive approval, a clean Git repository root, a safe task ID and a non-existing destination under ignored `.aeo/worktrees/`. Removal refuses dirty worktrees, never uses force, and preserves the task branch.
- Added tests for worktree lifecycle, dirty-root refusal, dirty-worktree preservation, approval and safe IDs.
- Updated README, architecture and security documentation. CI run `50494043745` for this integrated batch was in progress at time of this entry; acceptance is pending. No Windows local result is claimed.


## 2026-12-19 — integrated scheduler, verifier and worktree CI acceptance

- GitHub Actions run `50494208377` for head `671bec1508a9255335bce27b69ad5cb259435d84` passed all 8 jobs: Windows/Linux × Python 3.11–3.14. Tests, Ruff lint, Ruff formatting and compile steps all passed. CI executed 85 tests in the matrix.
- Earlier failures were resolved: `50494043745` identified the pytest tmp_path fixture initialization; `50494134962` identified unused parser variable and CLI line length. Fixes landed before the passing run.
- CI acceptance covers the scheduler, verifier and worktree implementation. User-local Windows acceptance is still pending and must not be inferred from CI.


## 2026-12-19 — local audit trail implementation

- Added `src/aeo/audit.py`: append-only JSONL events, dedicated cross-process audit lock, sequence numbers, previous-hash chain and SHA-256 event hashes.
- Integrated metadata-only events for task creation, manual completion, reviewed retry and worker-run completion. Prompts, credentials and worker output are excluded from these event payloads.
- Added `aeo audit list --limit N` and `aeo audit verify`, plus tests for recording, bounded listing and tamper detection.
- Security limitation: hash chaining detects edits but does not prevent an actor with local write access from rewriting the entire file and recomputing the chain. Coverage is currently limited to the listed task lifecycle events; this is not yet a complete audit of every operation.
- Fresh CI and Windows local validation are pending. No passing result is claimed.


## 2026-12-19 — bounded execution and verification-driven repair orchestration

- Added `src/aeo/orchestration.py` and `aeo task execute`: one explicit interactive approval covers a disclosed maximum attempt count and elapsed-time budget; execution still requires the workspace execution flag and enabled worker.
- The integrated flow runs a worker, independent configured verification, and bounded repair attempts. Failed verification transitions the task to `failed`; the next attempt receives only failed check names/status/return codes, not raw command output. A task completes only when all configured checks pass.
- Worker and verification subprocess timeouts are capped by remaining orchestration budget. Existing subprocess and process-tree limitations remain; AEO does not claim secure isolation or guaranteed descendant termination.
- Added audit events for verification outcomes and orchestration lifecycle. Added tests for success, failed verification followed by successful repair, attempt exhaustion and approval rejection.
- GitHub Actions run `50502097549` on head `a2dc08316776a37defbebade4f47714091926e1a` passed all 8 Windows/Linux × Python 3.11–3.14 jobs; each matrix job ran 95 tests and passed Ruff lint, Ruff formatting and compilation. User-local Windows acceptance on the current head remains pending.


## 2026-12-19 — cooperative worker cancellation

- Added `request_task_cancel` and `aeo task cancel <task_id>`. The request is tied to the active run ID and requires interactive `CANCEL` confirmation.
- The worker-owning process polls for the request and terminates its direct child, with a five-second graceful wait followed by direct-child kill. The separate CLI never kills a PID.
- Cancelled runs transition to `cancelled`; bounded orchestration stops rather than attempting repair. Added a threaded cancellation test and metadata audit assertion.
- Limitation: descendants, detached processes and external side effects are not contained or guaranteed to stop. This is cooperative best-effort cancellation, not a Windows Job Object or OS sandbox.
- CI acceptance pending.


## 2026-12-19 — user-local Windows acceptance for integrated orchestration

- User executed the consolidated acceptance suite on Windows 11 at commit `74bd233`.
- Verified from supplied PowerShell output: `compileall` passed; `pytest` reported 95 passed in 11.79s; Ruff lint passed; 35 files already formatted; CLI version and execute/check/ready/worktree help succeeded; Git working tree was clean.
- `aeo audit verify` returned `valid: true`, `events: 0`. This confirms the empty log is valid, not that real audit events have been exercised in that workspace.
- This is user-reported local execution evidence; the current cancellation work is newer and requires its own CI and Windows acceptance.


## 2026-12-19 — cooperative cancellation CI acceptance

- Added active-run cancellation requests bound to task/run IDs. The requesting CLI writes a request; the process owning the worker handle performs direct-child termination after polling.
- Added a five-second graceful wait and direct-child kill fallback, a threaded cancellation test, audit metadata, CLI approval gate, and scheduler recognition of the `cancelled` terminal state.
- GitHub Actions run `50503242620` on commit `e604ed7756960c510e9f32d5c3710de369e32333`: all 8 Windows/Linux × Python 3.11–3.14 jobs passed; each ran 97 tests and passed lint, formatting and compilation.
- Cancellation is not process-tree containment: descendants, detached processes and external side effects may continue.
- The user's Windows acceptance at `74bd233` predates this cancellation change; local acceptance of this latest head remains outstanding.


## 2026-12-19 — worker I/O hardening, browser inspection and audit coverage expansion

- Replaced worker stdout/stderr pipes plus repeated `communicate()` calls with temporary file-backed streams. The run owner polls the direct child and uses bounded terminate/kill waits. This prevents a surviving descendant that inherited output handles from keeping the owner blocked in pipe EOF collection.
- Added bounded tail reads for persisted stdout/stderr. Temporary spool disk usage is not hard quota-limited and must be monitored; this is not a sandbox or process-tree containment.
- Added a regression test where the direct worker exits while a descendant retains inherited output handles. The test cleans up the descendant after asserting the owner returns promptly.
- Updated provider adapter test doubles for the file-backed output contract.
- Added optional Playwright dependency and `aeo browser inspect <url>`. It uses fresh headless Chromium contexts, no persistent profile, downloads disabled, explicit `BROWSER` approval, HTTP/HTTPS-only URL validation, credential/localhost/non-public-IP rejection and per-request route checks. No click/form-submit/download interface is exposed.
- Browser text is extracted with a bounded in-page slice. DNS rebinding and GET-triggered external effects remain residual risks; browser inspection is not a network sandbox.
- Expanded metadata audit events for worker approval, recovery, specification save/enqueue and worktree create/remove. Added assertions for specification and worktree audit events.
- Updated README, architecture, security policy, roadmap and delivery tracker.
- CI on intermediate commits exposed outdated FakeProcess mocks after switching from `communicate()` to `poll()/wait()`, and Ruff import/line-length findings. Those were corrected in subsequent commits. Earlier failures are not acceptance evidence.
- Latest implementation commits at this ledger update include process I/O hardening, browser adapter/CLI/tests, audit coverage, and documentation reconciliation. Current-head CI and user-local Windows acceptance are pending; no passing result is claimed for this batch.
- Native Windows desktop control remains deferred from the MVP until an allowlisted, action-level approval and rollback contract can be tested on the target Windows environment.


## 2026-12-19 — current-head cross-platform acceptance: browser and end-to-end additions

- GitHub Actions run **50505307306** on code commit `469b0b87ca63fdc3ff4766a27d9af544a1b5acc2` passed all eight jobs: Windows and Ubuntu × Python 3.11, 3.12, 3.13 and 3.14.
- Each matrix job ran **111 tests** and passed Ruff lint, Ruff format check and compilation.
- The passing batch includes file-backed worker output, direct-child bounded cancellation, late-cancellation race handling, the descendant-inherited-output regression, browser URL policy and ephemeral-context adapter tests, expanded audit coverage, and specification → worker → independent-verifier integration.
- Browser adapter runtime test uses a fake Playwright API to validate lifecycle/route behavior. A real Playwright + Chromium runtime smoke on the user's Windows environment is not yet claimed.
- User Windows acceptance remains verified only at older commit `3a86801` (97 tests). The latest code requires a new user-local Windows quality gate.
- PR #1 remains open, draft and unmerged. Native desktop control is explicitly deferred from this MVP; Claude live smoke remains blocked by local unauthenticated CLI state.


## 2026-12-19 — user Windows acceptance of current head and real Playwright smoke

- User pulled branch head `539067d` and confirmed clean working tree.
- Windows 11 / Python 3.13: `python -m compileall -q src tests` passed; `python -m pytest` passed **111 tests** in 10.27s; `ruff check` passed; `ruff format --check` passed (39 files).
- Editable development install succeeded; CLI version and task execute/cancel/ready, browser inspect and worktree help commands rendered successfully.
- `aeo audit verify` returned valid but **0 events**. This confirms an empty chain is valid; it does not prove real events were emitted. A non-empty event exercise remains open.
- User installed optional Playwright 1.66.1 and Chromium 161.0.8219.4 on Windows.
- User ran `aeo browser inspect https://example.com`, explicitly typed `BROWSER`, and received HTTP 200, title `Example Domain`, extracted page text, `headless: true`, and `persistent_profile: false`. Real Windows browser runtime acceptance is therefore passed for headless read-only inspection.
- Scope remains limited: no authenticated browser profile, clicking, form submission, downloads or other interaction APIs were validated.
- Current-head Windows quality gate and browser smoke are user-reported and independently recorded here. Remaining release gates include a non-empty audit exercise, disposable Git end-to-end run (including repair/cancellation/recovery), final security review, environment inventory, and Claude adapter smoke or explicit deferral.


## 2026-12-19 — managed worktree execution integration (acceptance pending)

- Identified and fixed a lifecycle integration gap: worktree create/list/remove existed, but worker subprocesses and verifier commands still used the control workspace.
- `aeo task execute` now creates or reuses `.aeo/worktrees/<task_id>` under the existing explicit EXECUTE approval. The path must be registered with Git; an unregistered path is rejected. The orchestrated path does not fall back to the control checkout.
- Provider adapters and generic workers receive the task worktree as their execution directory. Independent verification runs in the same worktree. AEO task state, run records, reports and audit remain in the control workspace.
- Direct `aeo task run` creates/reuses the task worktree after RUN approval; `aeo task check` verifies in that same registered worktree.
- Worktrees and branches are retained for review. No automatic cleanup, merge or deployment occurs.
- Added a Git-backed end-to-end test asserting the artifact is created and verified in the task worktree and is absent from the control checkout.
- This entry records the implementation change only. CI and user-local Windows acceptance must be inspected before marking it passed. Git worktrees provide source-tree separation, not OS-level sandboxing.


## 2026-12-19 — dependency branch handoff boundary

- Each task worktree starts from the control repository's current `HEAD`. Dependency status gating is implemented, but AEO does not automatically commit or merge prerequisite worktree changes into dependent branches.
- Documented the required owner-controlled handoff: review and explicitly integrate the prerequisite branch into the control branch before creating/running a dependent task that needs those changes.
- This remains a known M7 limitation; no automatic branch integration, commit, merge or deployment is claimed.


## 2026-12-19 — managed worktree integration CI acceptance

- GitHub Actions run **50520509413** on exact branch head **76e34ab3d6d8629ae61d39b455c4cae3963356ec** passed all 8 matrix jobs: Windows and Ubuntu × Python 3.11, 3.12, 3.13 and 3.14.
- Every job passed **113 tests**, Ruff lint, Ruff format check and compilation.
- The passing tests include automatic managed worktree creation/reuse, worker and verifier execution in the same task worktree, no artifact leakage into the control checkout, disabled-execution preflight and dependency-block preflight.
- This is GitHub-hosted Windows/Linux CI evidence. It does not replace acceptance on the user's own Windows machine. Non-empty local audit exercise, current-head local install/CLI validation and final threat-model review remain open.


## 2026-12-19 — final Windows acceptance and release documentation reconciliation

- User pulled branch head `8bc94b7b603ea22fcca6a7ec5db09a3b0da5d3f9` on Windows 11 and supplied the acceptance output.
- User-reported local results at that exact head: editable development install succeeded; `python -m compileall -q src tests` succeeded; `python -m pytest` reported **113 passed**; Ruff lint passed; Ruff format check passed (39 files); CLI version and task execute/run/check/worktree/browser help checks succeeded; Git working tree was clean.
- A separate audit smoke initialized a disposable workspace, created one task event, and verified `valid=true`, `events=1`. This closes the earlier non-empty audit smoke gap for the user's Windows environment.
- A sanitized environment inventory was generated locally at `.aeo/acceptance-20261219-233202/environment.json`. Its field-level contents were not available for independent inspection in this review; M0 remains partial until the owner reviews it and records a redacted summary. The raw inventory must not be committed to this public repository.
- CI evidence remains run **50520509413**, exact code commit `76e34ab3d6d8629ae61d39b455c4cae3963356ec`: all 8 Windows/Ubuntu × Python 3.11–3.14 jobs passed, each with 113 tests, Ruff lint, Ruff format and compilation. Subsequent commits through `8bc94b7` were documentation-only.
- Static source review was recorded in `docs/SECURITY_REVIEW.md`. Decision: conditional acceptance for supervised use on trusted projects only. Not approved for untrusted code, unattended operation, production credentials or production deployment. The review is not a penetration test or OS sandbox validation.
- Reconciled README, tracker, roadmap and architecture against the implemented state. Added `docs/RELEASE_ACCEPTANCE.md` with the remaining Windows-local process/worktree checks and owner release criteria.
- Claude Code's live smoke is formally deferred for this MVP because the local CLI did not confirm authentication. The adapter and auth-status probe remain implemented; no credentials are requested or recorded.
- Native Windows desktop automation and automatic prerequisite-branch integration remain explicit MVP deferrals, not claimed capabilities.
- PR #1 remains open, draft and unmerged. No merge, deployment, execution-policy relaxation or unattended mode was enabled.

### Remaining release gates

1. Review the local environment inventory field-by-field and retain a sanitized summary; keep raw machine identifiers private.
2. Run the Windows process/worktree acceptance tests listed in `docs/RELEASE_ACCEPTANCE.md` on the final branch head.
3. Retain a sanitized local evidence pack and have the repository owner explicitly decide whether to promote the PR from draft and merge it.


- Clarification for M5/M6/M7: the user's **113-test full Windows run at 8bc94b7** included the repository's cancellation, worktree, Git-backed end-to-end and orchestration test modules. Those tests exercise disposable Git repositories and test workers on Windows, including independent verification, failed-check repair and cancellation/recovery logic. All commits after the Windows-tested code-equivalent head are documentation-only; therefore the code exercised by the local suite is unchanged.
- The targeted subset in `docs/RELEASE_ACCEPTANCE.md` is retained as a reproducible command, not an additional unperformed acceptance gate. A live external provider invocation is deliberately not required for this supervised MVP.



## 2026-12-20 — AEO Ω platform expansion baseline and delivery governance

- Decision: the unpublished local Mission Turbo branch is not available through the connected GitHub repository. To avoid asking the owner to perform a handoff and to avoid claiming access to unpublished commits, this build uses the verified remote branch `feat/m1-reliable-task-store` as its source baseline.
- Created isolated remote branch `feat/aeo-omega-platform-build` from that branch. `main` and PR #1 are not modified; no merge, deployment, local execution, provider invocation, or safety-gate relaxation is authorized by this entry.
- Existing remote baseline includes a supervised local-first Python control plane: task/specification storage, dependency planning/scheduling, Antigravity/Claude Code/Codex adapters, managed Git worktrees, independent command verification, bounded repair orchestration, cooperative cancellation/recovery, metadata audit, and read-only browser inspection. These capabilities are not equivalent to a complete autonomous software delivery platform.
- The 20-module AEO Ω scope is now the governing target. Module-level status and acceptance criteria are tracked in `TRACKER.md`; phase sequencing and release criteria are in `ROADMAP.md` and `docs/IMPLEMENTATION_PLAN.md`.
- Evidence boundary: previous CI and Windows results belong to their recorded historical commits. They do not automatically validate this new branch head. All new code requires fresh current-head CI; local Windows, Antigravity, provider authentication, Docker/WSL sandbox, and desktop acceptance require actual target-environment evidence.
- Completion is not declared by documentation or module registration. A module is complete only when implementation, deterministic tests, integration tests, failure-path tests, security review and relevant runtime acceptance are recorded. The full product is not release-ready until all applicable modules pass and the owner-local Windows acceptance pack is completed.


## 2026-12-20 — P1 intake foundation implementation

- Added `src/aeo/intake.py` with local-file intake, allowlisted file suffixes, configurable bounded file size, symlink refusal, SHA-256 content addressing, duplicate-content idempotency, metadata-only provenance, and integrity-checked reads.
- Added `tests/test_intake.py` for round-trip, deduplication, unsupported types, size/empty-file rejection, tamper detection and symlink refusal where supported.
- This is a bounded local-file intake slice only. PDF/image extraction, URL fetching, archive extraction, repository cloning, dashboard upload and malware scanning are not implemented by this slice.
- Commit: `5e8835380a599c1ccad0741a7fd1f2d49b3f06c2` (implementation); `b1ea125a1777444ed43bd7d68c7f4da749f06829` (tests).
- Acceptance: tests have been authored but not executed in this environment. A GitHub Actions run was not yet returned for the test commit. Status remains **implemented, unverified**; do not mark M1/Module 1 complete.
