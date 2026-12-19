# Autonomous Engineering OS (AEO)

<p align="center">
  <strong>A safety-first control plane for AI-assisted software engineering.</strong>
  <br />
  Plan work. Coordinate coding agents. Verify outcomes. Preserve evidence.
</p>

<p align="center">
  <a href="https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/actions/workflows/ci.yml/badge.svg?branch=feat%2Fm1-reliable-task-store" /></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776AB" />
  <img alt="License Apache 2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue" />
  <img alt="Status active development" src="https://img.shields.io/badge/status-active%20development-orange" />
</p>

> **Project status: active development — not production-ready.** The repository now includes specification planning, approval-gated worker execution, independent verification, bounded repair, managed task worktrees, cancellation and read-only browser inspection. Full autonomous multi-task branch integration, OS-level execution isolation, native desktop automation and release hardening remain incomplete.

---

## What is AEO?

Autonomous Engineering OS (AEO) is a local-first orchestration layer intended to make AI-assisted software delivery more controlled, observable, and verifiable.

Instead of trusting a coding agent to plan, change files, run tests, and declare success, AEO is being built around a stricter lifecycle:

1. Capture an engineering request and its constraints.
2. Convert the request into traceable specifications and tasks.
3. Route approved work to a compatible coding worker.
4. Record the worker invocation, output, and execution metadata.
5. Run independent checks against explicit acceptance criteria.
6. Preserve evidence and require human review for consequential decisions.

The goal is **not another coding chatbot**. It is a control plane around coding agents and deterministic engineering tools.

## Design principles

- **Worker-agnostic:** orchestration should not depend on one model vendor or CLI.
- **Human-controlled:** execution is disabled by default and each task run requires explicit interactive approval.
- **Evidence-first:** a worker's claim is not proof that a task is complete.
- **Recoverable:** interrupted work is recorded for review, never silently retried.
- **Deterministic where possible:** prefer tests, linters, Git and structured command output over visual guesswork.
- **Local-first:** project state and task records are stored in the selected workspace.
- **Incremental and testable:** capabilities are introduced behind focused tests and milestone acceptance gates.

## Current capabilities

| Area | Current state |
|---|---|
| Workspace control plane | Implemented |
| JSON task ledger | Implemented with atomic writes and cross-process locking |
| Run evidence | Structured run records, bounded output, timestamps and worker metadata |
| Interrupted-run recovery | Detects inactive runs and marks them for human review; no automatic retry |
| Human approvals | Execution disabled by default; interactive `RUN` confirmation per task |
| Worker adapters | Antigravity CLI, Claude Code and Codex CLI adapters implemented |
| Normalized worker results | Provider-neutral result and capability contracts implemented |
| Specification intake | Validated JSON specification intake with acceptance-criterion traceability |
| Persistent specifications | Versioned `.aeo/specifications/` records with duplicate and unsafe-ID rejection |
| Dependency planning | Read-only dependency-ordered plans with cycle rejection and deterministic ordering |
| Persistent planning workflow | Implemented; CI and user-reported Windows CLI smoke passed |
| Independent verification pipeline | Configured argv-only checks, bounded timeouts, persisted reports and pass-only completion |
| Bounded orchestration | `aeo task execute` runs an approval-gated worker → verifier → repair sequence with attempt and elapsed-time budgets |
| Managed task execution | Creates/reuses a per-task Git worktree; worker and verifier run there; changes are retained for review |
| Git worktree isolation | Source-tree separation only; not an OS security boundary |
| Browser and desktop automation | Read-only Playwright inspection implemented; native desktop control deferred |
| Production security hardening | Not complete |

### Worker integration status

- **Google Antigravity CLI:** adapter implemented; a harmless JSON/plan-mode smoke test has been reported successful on the target machine.
- **Codex CLI:** adapter implemented; a harmless read-only JSON smoke test has been reported successful on Codex CLI 0.172.0.
- **Claude Code:** adapter implemented; live smoke testing remains blocked until the local CLI is authenticated.

A successful harmless smoke test confirms basic CLI invocation and response parsing for that environment. It does not prove that every provider capability, edit mode, or long-running workflow is production-ready.

## Architecture at a glance

```text
Engineering request
        |
        v
Specification intake
        |
        v
Task graph and acceptance criteria
        |
        v
AEO control plane
  |      |       |
  |      |       +--> Durable task and run records
  |      +----------> Human approval and recovery controls
  +-----------------> Worker adapter interface
                           |
             +-------------+-------------+
             |             |             |
        Antigravity    Claude Code     Codex CLI
             |             |             |
             +-------------+-------------+
                           |
                           v
                 Worker result contract
                           |
                           v
             Independent verification layer
                 (under development)
                           |
                           v
                 Evidence and human review
```

The architecture is deliberately staged. The integrated `aeo task execute` path creates or reuses `.aeo/worktrees/<task-id>`, then runs the worker and independent verifier in that same task worktree. AEO state, run records, reports and audit events remain in the control workspace. The worktree and its branch are retained for human review; AEO does not automatically merge or delete them. Browser inspection is read-only, native desktop automation is deferred, and Git worktrees are not a secure OS sandbox.

## Requirements

- Windows 11, Linux, or macOS for development; Windows is the initial target environment.
- Python **3.11 or newer**.
- Git.
- A supported coding-agent CLI only if you intend to execute an external worker.
- Internet access for installing development dependencies and provider CLIs.

The core package currently has no mandatory third-party runtime dependencies. Development tools are installed through the `dev` extra.

## Quick start

### 1. Clone the repository

```powershell
git clone https://github.com/MustafaAhmed007/Autonomous-Engineering-OS.git
cd Autonomous-Engineering-OS
```

### 2. Create the development environment

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

If PowerShell blocks virtual-environment activation, use an approved local execution-policy approach for your machine, or invoke the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

### 3. Initialize an AEO workspace

Choose a project directory where you want AEO's local state to live. From that directory, run:

```powershell
aeo init
aeo doctor
aeo status
```

AEO creates a `.aeo\` directory containing configuration, the task ledger, run records, and report storage. Initialization refuses to overwrite existing AEO state.

You can also run the CLI from the source checkout without installing the console command:

```powershell
python -m aeo init
python -m aeo doctor
python -m aeo status
```

> Run initialization in the intended project workspace, not in a directory containing unrelated or valuable data. Back up important work before experimenting with external coding agents.

## Basic task workflow

The current CLI supports a deliberately small workflow.

### Add a task

```powershell
aeo task add --title "Add input validation" --prompt "Inspect the existing implementation and propose a minimal input-validation change. Do not modify files."
```

### Inspect tasks

```powershell
aeo task list
aeo status
```

### Inspect prerequisites and configured workers

```powershell
aeo doctor
```

### Run an enabled worker

Worker execution is disabled in a newly initialized workspace. Review `.aeo\config.json` and the worker's CLI documentation before changing any configuration.

When execution is enabled, AEO requires an interactive confirmation. After you approve, it creates or reuses `.aeo/worktrees/<task-id>` and launches the worker there. The worktree branch is retained for review; AEO does not merge or delete it. The command below is illustrative; replace `<task-id>` with an actual task ID and select a worker configured in your workspace:

```powershell
aeo task run <task-id> --worker antigravity
```

A successful worker process does **not** automatically complete the task. The task moves to `awaiting_verification` so that evidence can be reviewed.

## Specification workflow (planning only)

AEO can store and inspect validated JSON specifications, then explicitly materialize their task graph into the task ledger. Enqueueing creates pending records only: it never launches workers or modifies project source files.

Create `specification.json` with an ID, objective, acceptance criteria and tasks. Tasks can declare `depends_on` and acceptance-criterion references.

```json
{
  "id": "sample-feature",
  "title": "Deliver sample feature",
  "objective": "Implement and verify a small feature",
  "constraints": ["Do not change production systems"],
  "acceptance_criteria": [
    {
      "id": "AC-1",
      "description": "Automated tests pass",
      "verification": "python -m pytest exits with code 0"
    }
  ],
  "tasks": [
    {"id": "T-1", "title": "Design", "description": "Inspect and plan"},
    {
      "id": "T-2",
      "title": "Implement",
      "description": "Implement the approved change",
      "depends_on": ["T-1"],
      "acceptance_criteria": ["AC-1"]
    }
  ]
}
```

Run these commands from an initialized AEO workspace:

```powershell
aeo spec add .\specification.json
aeo spec list
aeo spec show sample-feature
aeo spec plan sample-feature
aeo spec enqueue sample-feature
```

Specifications are stored under `.aeo\specifications\` as schema-versioned JSON. Existing specifications are never silently overwritten. Planning prints a deterministic dependency order. `enqueue` creates traceable task-ledger entries with specification/task IDs, acceptance-criterion references and dependency links. Repeating `enqueue` is idempotent; a partially materialized graph is rejected rather than silently repaired. A dependent task cannot be launched until every referenced dependency is marked `completed`. Each task worktree starts from the control repository's current `HEAD`; AEO does not automatically merge prerequisite task branches. If a dependent task needs code from a prerequisite, review and explicitly integrate that prerequisite branch into the control branch before creating/running the dependent task. The normal execution-disabled setting and interactive `RUN` approval still apply. Enqueueing itself does not execute tasks or start workers.

### Record verification evidence

After independently reviewing the change and its test evidence:

```powershell
aeo task verify <task-id> --evidence "Reviewed diff and test report: <reference-to-evidence>"
```

The current command records supplied evidence; it does not itself prove that the evidence is truthful or that a test was run. Automated verification is a planned capability.

### Recover interrupted runs

```powershell
aeo recover
```

Recovery marks eligible inactive runs as interrupted. It does not restart, kill, or mark them successful.

A retry requires a recorded rationale and an interactive confirmation:

```powershell
aeo task retry <task-id> --rationale "Reviewed the interrupted run and confirmed the workspace is safe to retry."
```

The user must type `RETRY` at the prompt. A subsequent execution still requires the separate `RUN` approval.

## Safety model and limitations

AEO adds workflow-level safeguards, but **it is not currently a secure sandbox**.

Current safeguards include:

- Worker execution disabled by default.
- Separate explicit configuration and per-run interactive approval.
- Shell-free subprocess invocation using argument arrays.
- Workspace working-directory selection.
- Configurable timeouts and bounded captured output.
- Atomic JSON state writes and cross-process state locking.
- Interrupted-run recovery that requires human review before retry.
- Conservative worker result parsing; a zero process exit code alone does not complete a task.

Important limitations:

- A worker process may inherit the operating-system permissions of the account running AEO.
- A working-directory restriction is not filesystem isolation.
- A CLI's own read-only or sandbox option is not proof that the entire AEO process tree is contained.
- PID checks can be affected by process races and PID reuse; descendant-process containment is not yet guaranteed.
- The current task verification command records human-supplied evidence; it is not an independent test runner.
- Browser profiles, cookies, credentials, API keys, and private project data must never be committed to this repository.

For experiments with untrusted prompts or code, use a disposable clone, a dedicated low-privilege account, or a properly configured virtual machine/container with independently validated isolation. Do not use production credentials or valuable working directories.

See [docs/SECURITY.md](docs/SECURITY.md) for the security model and known limitations.

## Development and quality checks

Install the development dependencies:

```powershell
python -m pip install -e ".[dev]"
```

Run the project checks from the repository root:

```powershell
python -m compileall -q src
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

The CI workflow runs the quality gate across Windows and Linux with Python 3.11, 3.12, 3.13 and 3.14.

### Latest recorded validation

GitHub Actions run [#50505307306](https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/actions/runs/50505307306) on commit `469b0b87ca63fdc3ff4766a27d9af544a1b5acc2` passed all eight Windows/Linux × Python 3.11–3.14 jobs. Each job ran **111 tests**, Ruff lint, Ruff formatting and Python compilation successfully.

The latest user-reported Windows 11 acceptance remains at earlier commit `3a86801`: 97 tests passed, compilation passed, Ruff lint/format passed, CLI help checks passed, and the working tree was clean. That local result predates the newer worker I/O, Playwright, audit and end-to-end changes. Current-head Windows acceptance is still required.

The browser adapter's deterministic tests use a fake Playwright API to verify approval, route guarding, ephemeral context cleanup and bounded text handling. A real local Playwright/Chromium runtime smoke on the user's Windows machine remains pending.
## Repository map

```text
.
├── src/
│   └── aeo/
│       ├── cli.py              # Command-line interface
│       ├── core.py             # Workspace, task ledger and run control
│       ├── planning.py         # Specification and dependency primitives
│       ├── specifications.py   # Versioned specification persistence and planning
│       └── workers/            # Provider adapters and result contracts
├── tests/                      # Unit and integration tests
├── docs/
│   ├── ARCHITECTURE.md
│   ├── IMPLEMENTATION_PLAN.md
│   └── SECURITY.md
├── .github/workflows/          # Cross-platform CI
├── MILESTONE_LEDGER.md         # Evidence-backed milestone record
├── ROADMAP.md
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Roadmap

The work is tracked in [ROADMAP.md](ROADMAP.md) and [MILESTONE_LEDGER.md](MILESTONE_LEDGER.md).

| Milestone | Focus | Status |
|---|---|---|
| M0 | Repository, environment and engineering baseline | In progress / audit items remain |
| M1 | Durable task store and safe control plane | Complete |
| M2 | Worker adapters and normalized results | In progress; Claude live authentication test remains |
| M3 | Specification intake, task graphs, scheduling, worktrees and verification | In progress |
| M4 | Browser and desktop automation with bounded controls | Planned |
| M5 | Recovery, security testing, auditability and end-to-end release gates | Planned |

A milestone is complete only when its documented acceptance evidence exists. Source code or a passing unit test alone does not establish production readiness.

## Contributing

Contributions are welcome, especially focused changes with:

1. A clear problem statement and scope.
2. Tests covering normal behavior and failure modes.
3. Explicit safety and rollback considerations where relevant.
4. Updated documentation and milestone evidence.
5. No committed credentials, personal data, or generated secrets.

Start with [CONTRIBUTING.md](CONTRIBUTING.md). For security-sensitive findings, follow [the security policy](docs/SECURITY.md).

## License

AEO is distributed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for attribution notices.


## Live delivery tracker

Use [TRACKER.md](TRACKER.md) as the operational checklist for all remaining work, blockers and acceptance gates. The tracker is updated at each meaningful milestone checkpoint; `MILESTONE_LEDGER.md` remains the evidence record.


## Dependency readiness and independent verification

Inspect the dependency scheduler without starting workers:

```powershell
aeo task ready
```

It reports runnable tasks, dependency-blocked tasks, active tasks and completed count. The command is read-only and rejects malformed or cyclic task graphs.

To independently verify a task in `awaiting_verification`, configure trusted commands in `.aeo/config.json`:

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

Then run:

```powershell
aeo task check <task_id>
```

The CLI requires typing `VERIFY`. Checks run as argv arrays without a shell. Every check must pass before AEO records completion; failure leaves the task awaiting verification and saves a report under `.aeo/reports/`. These commands run with the current user's OS permissions and are not sandboxed. Configure only trusted commands and inspect report output for secrets before sharing.


## Isolated Git task worktrees

AEO can create a separate Git branch and working directory for a task:

```powershell
aeo worktree list
aeo worktree create <task_id>
aeo worktree remove <task_id>
```

Creation and removal require an interactive confirmation. Creation refuses a dirty repository and an existing target path. Removal refuses a dirty task worktree and never force-removes files; the task branch is preserved. Worktrees are stored under the ignored `.aeo/worktrees/` directory. This provides Git working-tree separation, **not** an OS security sandbox: processes retain the user's permissions.


## Workspace audit trail

AEO records metadata-only task lifecycle events in `.aeo/audit.jsonl`. The log is append-only through the CLI workflow and each event includes a sequence number, timestamp, previous-event hash and SHA-256 event hash.

Inspect and verify it:

```powershell
aeo audit list --limit 50
aeo audit verify
```

The hash chain detects accidental or unauthorized edits to existing entries, but it is not a tamper-proof security boundary: a party able to rewrite the entire local log can recompute the chain. Prompts, credentials and worker output are intentionally excluded from emitted task events. Keep the local audit log private.


## Worker cancellation

A running worker can receive a cooperative cancellation request from a second terminal:

```powershell
aeo task cancel <task_id>
```

The command requires typing `CANCEL`. The AEO process that launched the worker observes the request, terminates its own direct child process, waits up to five seconds, and then kills that direct child if necessary. The task is marked `cancelled` and the request is recorded in the metadata audit log. This does **not** guarantee termination of descendants, detached processes or external side effects; inspect the workspace and process state before retrying.


## Approval-gated browser inspection

Browser support is optional and uses Playwright Chromium in a fresh, headless, non-persistent context. It does not reuse your personal browser profile, save cookies, submit forms, click controls or download files.

Install the optional browser dependency and Chromium:

```powershell
python -m pip install -e ".[browser]"
python -m playwright install chromium
```

Inspect a public page:

```powershell
aeo browser inspect https://example.com
```

The CLI requires typing `BROWSER` before navigation. Only HTTP/HTTPS destinations are accepted; embedded URL credentials, localhost and non-public IP destinations are rejected. Requests and redirects are checked. Navigation still sends network requests: even GET requests can trigger external side effects, and DNS validation is not a substitute for a network sandbox. Use only trusted URLs. Browser automation is inspection-only; no click, form submission or download API is exposed.

Worker output is temporarily spooled to per-run temporary files to avoid inherited-pipe hangs. The persisted stdout/stderr tail is bounded, but temporary disk use is not hard quota-limited. Configure only trusted workers and monitor available disk space.
