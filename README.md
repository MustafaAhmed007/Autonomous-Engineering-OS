# Autonomous Engineering OS (AEO)

<p align="center">
  <strong>A safety-first control plane for AI-assisted software engineering.</strong><br />
  Plan work. Coordinate coding agents. Verify outcomes. Preserve evidence.
</p>

<p align="center">
  <a href="https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/actions/workflows/ci.yml/badge.svg?branch=feat%2Fm1-reliable-task-store" /></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776AB" />
  <img alt="License Apache 2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue" />
  <img alt="Status supervised MVP development" src="https://img.shields.io/badge/status-supervised%20MVP%20development-orange" />
</p>

> **Status: supervised MVP candidate; not production-ready and not a secure sandbox.** Core planning, worker orchestration, independent verification, bounded repair, managed Git worktrees, audit events and read-only browser inspection are implemented. The user's Windows 113-test suite and one-event audit smoke are reported passed. CI also passed after the first documentation reconciliation; subsequent commits were documentation-only. Final release acceptance depends on local inventory review and an owner decision. Native desktop automation and automatic prerequisite-branch integration are intentionally outside this MVP.

## What AEO does

AEO is a local-first orchestration control plane around coding agents and deterministic engineering tools. It aims to make AI-assisted software delivery observable, bounded and independently verifiable.

1. Capture an engineering request, constraints and acceptance criteria.
2. Store a versioned specification and dependency-aware task graph.
3. Require explicit approval before invoking an enabled worker.
4. Run the worker in a per-task Git worktree.
5. Run configured independent verification in that same worktree.
6. Permit only bounded, approved repair attempts after failed checks.
7. Preserve task/run records, verification reports and metadata-only audit events for human review.

A worker's claim or zero exit code is not sufficient to complete a task. The configured verifier must pass.

## Current capability and acceptance status

| Area | Implementation | Acceptance / boundary |
|---|---|---|
| Workspace and task store | Implemented; atomic JSON writes and cross-process locks | M1 accepted |
| Human approval | Execution disabled by default; interactive RUN / EXECUTE / VERIFY / BROWSER / CANCEL gates | Automated tests and Windows CLI checks passed |
| Worker adapters | Antigravity, Claude Code and Codex adapters; normalized results and health contracts | Antigravity and Codex harmless live smoke tests reported; Claude live smoke deferred because local CLI authentication is unavailable |
| Specification planning | Versioned specification intake, criteria traceability, dependency validation, deterministic planning and idempotent enqueue | Unit/integration tests and earlier Windows CLI smoke reported |
| Dependency execution | Readiness scheduler and incomplete-dependency guard | Implemented; prerequisite worktree branches are not auto-merged |
| Independent verification | Configured argv-only commands, explicit approval, bounded timeouts, reports and pass-only completion | Automated tests passed |
| Bounded orchestration | Worker → verifier → repair with attempt and elapsed-time budgets | Automated success, failed-check repair and budget tests passed |
| Managed Git worktrees | Worker and verifier share a registered task worktree; control state stays in the control workspace | Git-backed integration tests passed; worktree is source-tree separation, not OS isolation |
| Cancellation and recovery | Cooperative direct-child cancellation; interrupted runs require human review | Automated tests and the user's Windows full-suite run passed; descendant-process termination is not guaranteed. A real provider task smoke remains recommended before enabling routine use |
| Audit | Metadata-only JSONL events with sequence numbers and SHA-256 hash chain | Tamper-detection tests passed; Windows smoke produced and verified one real event |
| Browser inspection | Optional Playwright, fresh headless context, bounded text extraction, URL/route checks | Windows smoke against example.com reported HTTP 200; no clicks, form submissions, downloads or personal browser profile |
| Native desktop automation | Not implemented | Explicitly deferred from this MVP |
| OS-level isolation | Not implemented | Use a disposable VM or low-privilege account for higher-risk work |

### Worker integration notes

- **Google Antigravity CLI:** adapter implemented; harmless JSON/plan smoke reported successful.
- **Codex CLI:** adapter implemented; harmless read-only smoke reported successful on the user's installed CLI.
- **Claude Code:** adapter and auth-status probe implemented; a live plan-mode smoke has not been accepted because the local CLI did not confirm authentication. This provider-specific smoke is deferred, not silently marked passed.

Provider adapters do not bypass AEO's execution approval. Provider-level sandbox flags, where supported, do not make the whole AEO process tree a secure sandbox.

## Architecture

```text
Request → Specification → Dependency graph → AEO control plane
                                             |
                        +--------------------+------------------+
                        |                    |                  |
                    Task store          Approval gates      Audit log
                        |                    |
                   Worker adapter → Task Git worktree
                                           |
                                 Independent verifier
                                           |
                                  Bounded repair loop
                                           |
                                   Evidence / review
```

AEO's control-plane state, run records, reports and audit events remain in the control workspace. The worker and verifier use the task worktree. Worktrees and branches are retained for review; AEO does not automatically merge, delete, deploy or publish changes.

Each task worktree starts from the control repository's current HEAD. A dependency being marked completed does not automatically transfer its branch changes to another task. The owner must review and explicitly integrate prerequisite work into the control branch before creating a dependent worktree that needs it.

## Requirements

- Windows 11, Linux or macOS; Windows is the initial target.
- Python 3.11 or newer.
- Git.
- A supported coding-agent CLI only when executing an external worker.
- Internet access only for dependency and provider installation, or tasks that explicitly require it.

The core package has no mandatory third-party runtime dependencies. Development tools are in the `dev` extra; Playwright is optional.

## Quick start

```powershell
git clone https://github.com/MustafaAhmed007/Autonomous-Engineering-OS.git
Set-Location Autonomous-Engineering-OS
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

If activation is restricted, call the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Initialize AEO in the intended project repository root:

```powershell
aeo init
aeo doctor
aeo status
```

Initialization refuses to overwrite existing AEO state. Do not initialize in a directory containing unrelated or valuable data. Back up important work before experimenting with external coding agents.

## Planning workflow

Create a JSON specification containing an `id`, `title`, `objective`, `constraints`, `acceptance_criteria` and `tasks`. Tasks may include `depends_on` and acceptance-criterion references.

```powershell
aeo spec add .\specification.json
aeo spec list
aeo spec show sample-feature
aeo spec plan sample-feature
aeo spec enqueue sample-feature
aeo task ready
```

Specifications are stored under `.aeo\specifications\`. Enqueue creates pending task records only; it does not execute workers or modify source files. Repeated enqueue is idempotent. Invalid, duplicate or cyclic dependencies are rejected.

## Approved execution and verification

Worker execution is disabled in a new workspace. Review `.aeo\config.json`, the worker CLI's own documentation and the task worktree before enabling a worker. Use only trusted workers and verifier commands.

```powershell
aeo task execute <task-id> --worker antigravity
```

The CLI displays the attempt/time budget and requires typing `EXECUTE`. The workspace execution flag and worker-enabled setting must also be true. AEO creates or reuses the task worktree only after preflight and approval. The worker does not mark its own task complete.

Configure trusted verification commands in `.aeo\config.json` under `verification.commands` as argument arrays, for example:

```json
{
  "verification": {
    "commands": [
      {
        "name": "pytest",
        "command": ["python", "-m", "pytest"],
        "timeout_seconds": 600
      },
      {
        "name": "ruff",
        "command": ["python", "-m", "ruff", "check", "."],
        "timeout_seconds": 120
      }
    ]
  }
}
```

The verifier requires a separate interactive `VERIFY` approval when used directly. All configured checks must pass before completion. Failures and timeouts produce reports under `.aeo/reports/`; reports may contain command output, so inspect them for secrets before sharing. Verification commands run with the current user's OS permissions.

## Recovery, cancellation and worktrees

```powershell
aeo recover
aeo task cancel <task-id>
aeo worktree list
aeo audit list --limit 50
aeo audit verify
```

Recovery marks eligible inactive runs as interrupted; it never retries or completes them. Retry requires review rationale and a separate `RETRY` confirmation, followed by a separate `RUN` or `EXECUTE` approval.

Cancellation is cooperative and stops only the worker's direct child process. Descendants, detached processes and external side effects may continue. Inspect processes, files and external systems before retrying.

Worktree removal requires approval and refuses dirty worktrees. It preserves the branch. Never use force cleanup to discard work.

## Browser inspection

Install the optional extra and browser runtime:

```powershell
python -m pip install -e ".[browser,dev]"
python -m playwright install chromium
aeo browser inspect https://example.com
```

The command requires typing `BROWSER`. It uses a fresh headless context without the personal browser profile, disables downloads, applies HTTP/HTTPS and destination checks, and returns bounded page text. It exposes no click, form-submit, upload or download API. DNS rebinding and GET-triggered side effects remain possible. Inspect only trusted public URLs.

## Safety model and limitations

**AEO is not a secure sandbox.** Workers and verifier commands run with the current operating-system user's permissions.

Current safeguards:
- Execution disabled by default and explicit interactive approvals.
- Shell-free subprocess invocation with argument arrays.
- Configurable timeouts and bounded captured output.
- Atomic state writes and cross-process locking.
- Human-reviewed interrupted-run recovery; no automatic retry.
- Independent verification before automated completion.
- Per-task Git worktrees and metadata-only hash-chained audit events.

Residual risks:
- No OS-level process, filesystem, credential or network isolation.
- No guaranteed descendant-process termination or hard quota on temporary worker-output spool files.
- PID liveness checks can be affected by process races and PID reuse.
- Local audit hash chaining is tamper-evident, not tamper-proof against full-file rewrite.
- Browser DNS rebinding and GET-triggered external effects are not fully prevented.
- No automatic dependency branch handoff, native desktop automation or unattended production execution.

For untrusted repositories or code, use a disposable VM or dedicated low-privilege account with minimal credentials and restricted network access. Do not use production credentials or valuable working directories. See [docs/SECURITY.md](docs/SECURITY.md) and [docs/SECURITY_REVIEW.md](docs/SECURITY_REVIEW.md).

## Development and validation

```powershell
python -m pip install -e ".[dev]"
python -m compileall -q src tests
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

CI runs Windows and Ubuntu with Python 3.11, 3.12, 3.13 and 3.14.

### Verified evidence

- GitHub Actions run [#50520509413](https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/actions/runs/50520509413), code commit `76e34ab3d6d8629ae61d39b455c4cae3963356ec`: all 8 matrix jobs passed; each ran 113 tests, Ruff lint, format check and compilation.
- User-reported Windows 11 acceptance at `7d348a8341f0793b7705bda48def498f3fa7e74f`: editable install, compileall, 113 tests, Ruff lint and Ruff format passed. `aeo doctor` was initially invoked from an uninitialized project root and correctly failed; the separate disposable workspace initialized and passed doctor/status checks. The latest disposable-workspace audit smoke verified an empty chain (0 events); a non-empty local audit event is still required for this acceptance session. Earlier one-event audit evidence remains recorded in the milestone ledger.
- User-reported Playwright 1.66.1 / Chromium 161.0.8219.4 smoke: `https://example.com` returned HTTP 200 with bounded text, headless mode and no persistent profile.
- The CI run is on the code commit shown above; later changes to the branch were documentation-only. User-local Windows evidence is user-reported, not independently rerun in this session.

See [TRACKER.md](TRACKER.md), [ROADMAP.md](ROADMAP.md), [MILESTONE_LEDGER.md](MILESTONE_LEDGER.md) and [docs/RELEASE_ACCEPTANCE.md](docs/RELEASE_ACCEPTANCE.md) for the exact remaining release gates.

## Repository layout

```text
src/aeo/                 CLI, core state, orchestration, planning, verification, browser, audit
src/aeo/workers/         Antigravity, Claude Code, Codex adapters and contracts
tests/                   Unit, integration and Git-backed end-to-end tests
docs/                    Architecture, implementation plan, security and release acceptance
.github/workflows/       Cross-platform CI
MILESTONE_LEDGER.md      Evidence-backed milestone history
TRACKER.md               Operational delivery queue
ROADMAP.md               Milestone scope and acceptance criteria
```

## Contributing

Focused contributions are welcome. Include a problem statement, tests for normal and failure behavior, safety/rollback notes, updated documentation and evidence. Never commit credentials, personal data, private source code or raw logs containing secrets. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
