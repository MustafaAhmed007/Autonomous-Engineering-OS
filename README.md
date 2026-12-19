# AEO — Autonomous Engineering OS

**A local-first engineering control plane for planning, orchestrating, verifying, and delivering software with AI coding agents.**

AEO is being developed to turn a software request into a controlled, traceable engineering workflow. It combines durable project state, explicit approvals, coding-agent adapters, managed task workspaces, independent verification, bounded repair, and evidence-backed delivery.

> **Development status:** AEO is an actively evolving supervised MVP and platform build. It is **not production-ready**, is **not a secure sandbox**, and is **not yet the complete 20-module platform**. The capabilities below distinguish implemented behavior from planned expansion. A roadmap item is not an available feature.

[Repository](https://github.com/MustafaAhmed007/Autonomous-Engineering-OS) · [Development PR](https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/pull/2) · [Tracker](TRACKER.md) · [Milestone ledger](MILESTONE_LEDGER.md)

---

## 1. Why AEO exists

AI coding agents can generate code quickly, but speed alone does not provide reliable software delivery. Engineering work still needs clear requirements, controlled execution, reproducible checks, independent review, safe recovery, and evidence that the result meets its acceptance criteria.

AEO is designed to provide that control plane.

**An agent's statement that work is complete is not proof. Completion must be supported by configured verification and review evidence.**

AEO aims to make engineering work:
- **Observable:** tasks, runs, decisions, reports, and audit events are inspectable.
- **Bounded:** execution has explicit approvals, timeouts, and retry limits.
- **Verifiable:** configured checks run independently of the worker.
- **Recoverable:** interrupted work is surfaced for human review rather than silently retried.
- **Traceable:** requests and requirements can be linked to implementation and test evidence.
- **Human-governed:** sensitive, destructive, paid, and production actions remain behind explicit gates.

## 2. Current implementation

The current repository contains a supervised MVP foundation. The table describes the implementation state recorded in project documentation; it is not a claim that every capability has been independently re-tested on this branch.

| Capability | Current state | Important boundary |
|---|---|---|
| Workspace and task state | Implemented | Local durable state; workspace initialization must be deliberate |
| Specification intake and planning | Implemented foundation | Structured JSON specifications, criteria references, dependency validation and task enqueue |
| Task scheduling | Implemented foundation | Dependency readiness is tracked; prerequisite worktree changes are not automatically integrated |
| Worker adapters | Antigravity, Claude Code and Codex adapter implementations | Provider-specific live acceptance differs; see tracker and milestone evidence |
| Human approvals | Implemented | Execution and verification require explicit interactive approval and configuration |
| Worker execution | Implemented foundation | Runs in a managed Git worktree under the current OS user's permissions |
| Independent verification | Implemented | Configured argument-array commands; passing checks are required for task completion |
| Bounded repair | Implemented foundation | Repair attempts and elapsed time are bounded; inspect reports and changes |
| Recovery and cancellation | Implemented with limitations | Recovery requires human review; cancellation is cooperative and does not guarantee descendant-process termination |
| Audit events | Implemented foundation | Metadata-only, hash-chained local events; tamper-evident, not tamper-proof |
| Browser inspection | Optional, limited implementation | Headless read-only inspection; not a general browser automation or safe web-browsing sandbox |
| OS-level sandboxing | Not implemented | Use a disposable VM or dedicated low-privilege environment for untrusted code |
| Native desktop automation | Not implemented | Deferred |
| Full AEO Ω 20-module platform | In progress / planned | Not complete; see roadmap and tracker |

### Provider notes

- **Google Antigravity:** adapter exists; live capability and authentication must be checked on the target machine before use.
- **Codex CLI:** adapter exists; live capability and authentication must be checked on the target machine before use.
- **Claude Code:** adapter exists; provider-specific live acceptance has previously been deferred because authentication was not confirmed.

An adapter being present does not prove that a provider is installed, authenticated, available, or accepted on a particular machine. AEO must not bypass its own approval gates because a provider offers a sandbox or permission mode.

## 3. Product direction: AEO Ω

The broader target is a local-first web dashboard plus CLI, backed by shared application services and persistent project state.

The planned 20-module scope is:

1. Project Intake
2. Client Interview
3. Requirements and Specification
4. Architecture and ADRs
5. Technology Selection
6. Project Planning
7. Repository Management
8. Agent Orchestration
9. Agent Provider Adapters
10. Command Execution Management
11. Environment and Sandbox Management
12. Software Construction
13. Independent Code Review
14. Quality Assurance
15. Debugging and Repair
16. Integration Hub
17. Security and Permissions
18. Monitoring and Intelligence
19. Release and Deployment
20. Delivery and Evolution

The intended workflow is:

```text
Brief and source material
        |
        v
Intake and client interview
        |
        v
Requirements, acceptance criteria and decisions
        |
        v
Architecture, technology choices and project plan
        |
        v
Approved tasks and bounded agent execution
        |
        v
Independent review, tests and bounded repair
        |
        v
Release gates, packaging and evidence-backed delivery
```

The full module definitions, dependencies, acceptance requirements, and implementation sequence are documented in the roadmap, implementation plan, and tracker.

## 4. Architecture principles

AEO is being built around these principles:

- **Local-first control plane:** project state and engineering evidence remain in the user's workspace.
- **Shared application logic:** CLI and dashboard should call the same domain and application services.
- **Replaceable providers:** coding-agent integrations are adapters, not the source of policy or truth.
- **Separate model routing from coding-agent execution:** model/API routing must not be confused with the lifecycle of an external coding agent.
- **Explicit state transitions:** workers cannot independently mark work as verified or delivered.
- **Evidence traceability:** request → requirement → task → change → review/test → delivery evidence.
- **Idempotency and recovery:** repeated intake/enqueue operations should not create uncontrolled duplicates; interrupted work must be reviewable.
- **Least privilege:** no production credentials or broad host permissions should be exposed to untrusted work.
- **Bounded automation research:** experiments require a hypothesis, baseline, isolated candidate, fixed evaluation, resource budget, and regression/security gates. No self-granted permissions or automatic production promotion.

### Current high-level execution model

```text
AEO CLI / future dashboard
          |
   Shared application services
          |
  Project and task state store
          |
 Approval and policy checks
          |
   Provider adapter
          |
  Managed task Git worktree
          |
 Independent verification
          |
 Bounded repair / human review
          |
 Reports, audit events and artifacts
```

The current MVP's managed Git worktree is a source-control boundary, **not an operating-system security boundary**.

## 5. Requirements

Current baseline requirements:

- Windows 11, Linux, or macOS; Windows is the initial target.
- Python 3.11 or newer.
- Git.
- A supported coding-agent CLI only when invoking an external worker.
- Internet access only when installing dependencies, contacting a provider, or performing a task that explicitly requires it.

The core package is designed to have no mandatory third-party runtime dependencies. Development tooling is provided through the dev extra; Playwright is optional.

## 6. Quick start

### Windows PowerShell

```powershell
git clone https://github.com/MustafaAhmed007/Autonomous-Engineering-OS.git
Set-Location Autonomous-Engineering-OS

py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

If PowerShell blocks environment activation, use the virtual environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

### Initialize a workspace

Run these commands from the root of the project repository that AEO is intended to manage:

```powershell
aeo init
aeo doctor
aeo status
```

**Important:** initialize only in the intended workspace. Initialization refuses to overwrite existing AEO state, but it still creates control files in the selected directory. Do not experiment in a directory containing unrelated or irreplaceable data. Back up important work first.

## 7. Basic workflow

### 7.1 Prepare a specification

Create a JSON specification with these fields:
- id
- title
- objective
- constraints
- acceptance_criteria
- tasks

Tasks may include depends_on and acceptance-criterion references.

### 7.2 Add and plan the specification

```powershell
aeo spec add .\specification.json
aeo spec list
aeo spec show <specification-id>
aeo spec plan <specification-id>
aeo spec enqueue <specification-id>
aeo task ready
```

Specifications are stored under .aeo\specifications\. Enqueue creates pending task records; it does not execute workers or modify source files. Repeated enqueue is designed to be idempotent. Invalid, duplicate, or cyclic dependencies are rejected.

### 7.3 Execute only after reviewing the safety configuration

Worker execution is disabled by default in a new workspace. Review .aeo\config.json, the worker CLI's documentation, the task scope, and the task worktree before enabling a worker.

```powershell
aeo task execute <task-id> --worker antigravity
```

Execution requires the workspace execution flag, an enabled worker, preflight checks, and the interactive confirmation requested by the CLI. Do not enable execution for untrusted code on your normal user account.

### 7.4 Configure independent verification

Configure trusted verification commands in .aeo\config.json under verification.commands. Commands are argument arrays rather than shell command strings.

Example:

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

Verification requires its own approval when invoked directly. All configured checks must pass before automated task completion. Failures and timeouts produce reports under .aeo/reports/. Reports can contain command output; inspect and redact secrets before sharing them.

Verification commands run with the current user's operating-system permissions.

## 8. Recovery, cancellation, worktrees and audit

Useful commands:

```powershell
aeo recover
aeo task cancel <task-id>
aeo worktree list
aeo audit list --limit 50
aeo audit verify
```

- Recovery marks eligible inactive runs as interrupted. It does not silently retry or complete them.
- Retrying requires a review rationale and confirmation, followed by a separate execution approval.
- Cancellation is cooperative and stops only the worker's direct child process. Descendants, detached processes, and external side effects may continue.
- Worktree removal requires approval and refuses dirty worktrees. The associated branch is preserved.
- Audit hash chaining can reveal certain modifications but is not tamper-proof against an actor who can rewrite the complete local history.

A task worktree starts from the control repository's current HEAD. A completed dependency does not automatically transfer its branch changes into another task's worktree. Review and explicitly integrate prerequisite changes before creating dependent work that requires them.

## 9. Optional browser inspection

Install the optional browser extra and Chromium runtime:

```powershell
python -m pip install -e ".[browser,dev]"
python -m playwright install chromium
aeo browser inspect https://example.com
```

The command requires explicit confirmation and uses a fresh headless context rather than the personal browser profile. It is intentionally limited; it is not a general browser agent. DNS rebinding and GET-triggered external side effects remain possible. Inspect only trusted public URLs.

## 10. Security model — read before enabling workers

**AEO is not currently a secure sandbox.** Workers and verification commands execute with the permissions of the operating-system user running AEO.

### Safeguards in the current MVP

- Worker execution disabled by default.
- Explicit interactive approvals for execution and verification.
- Shell-free subprocess invocation using argument arrays.
- Configurable timeouts and bounded captured output.
- Atomic state writes and cross-process locking.
- Human-reviewed recovery; no automatic retry after interruption.
- Independent verification before automated completion.
- Managed per-task Git worktrees.
- Metadata-only, hash-chained local audit events.

### Known limitations and residual risks

- No proven OS-level process, filesystem, credential, or network isolation.
- Descendant-process termination is not guaranteed.
- Temporary worker-output storage does not yet provide a hard OS-enforced quota.
- PID liveness checks can be affected by process races and PID reuse.
- Local audit chaining is tamper-evident, not tamper-proof.
- Browser inspection does not fully prevent DNS rebinding or GET-triggered side effects.
- No automatic dependency-branch handoff, native desktop automation, or unattended production execution.

**Safe operating practice:** for untrusted repositories or generated code, use a disposable VM or dedicated low-privilege account with minimal credentials and restricted network access. Never expose production secrets or valuable working directories to an untrusted worker.

Read the security documentation, security review, and release acceptance criteria before expanding execution permissions.

## 11. Development and validation

Install development dependencies:

```powershell
python -m pip install -e ".[dev]"
```

Run the local checks:

```powershell
python -m compileall -q src tests
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

The CI configuration targets Windows and Ubuntu across Python 3.11–3.14. A green historical CI run is evidence for the exact commit tested, not proof that later commits or every local provider environment pass.

### Evidence and status discipline

The milestone ledger records dated implementation and acceptance evidence. The tracker records current module status and blockers. User-reported local results are identified as such; they are not represented as independently reproduced results.

Before calling a release ready, require:
1. CI passing on the exact release candidate commit.
2. Target Windows acceptance on that same code state.
3. Provider-specific live smoke tests for every provider enabled for release.
4. Security review and OS-isolation evidence appropriate to the threat model.
5. Backup/restore and rollback exercises.
6. A complete end-to-end project delivery with traceable evidence.

## 12. Repository map

```text
src/aeo/                 Core package, CLI, state and orchestration
src/aeo/workers/         Coding-agent provider adapters and contracts
tests/                   Unit, integration and Git-backed tests
docs/                    Architecture, security, implementation and release docs
.github/workflows/       Continuous integration workflows
TRACKER.md               Current operational status and blockers
MILESTONE_LEDGER.md      Chronological milestone and evidence history
ROADMAP.md               Product scope and planned implementation sequence
```

## 13. Contributing and responsible disclosure

Contribution guidance is in CONTRIBUTING.md. Before proposing a change:
- Check the tracker for existing work and known constraints.
- Keep changes focused and avoid duplicating existing modules or state stores.
- Include tests for success, failure, boundary, and security-relevant behavior.
- Document permission changes, rollback behavior, and residual risks.
- Never commit API keys, credentials, private customer data, or unredacted logs.

Do not report a security issue in a public issue if doing so would expose an exploitable vulnerability or sensitive information. Use a private disclosure channel with the repository owner.

## 14. Project status and roadmap

AEO is under active development. The 20-module platform is the target architecture, not a statement of current completion. Module status must be backed by implementation and acceptance evidence.

- [Current tracker](TRACKER.md)
- [Milestone and evidence ledger](MILESTONE_LEDGER.md)
- [Roadmap](ROADMAP.md)
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md)
- [Security documentation](docs/SECURITY.md)
- [Release acceptance](docs/RELEASE_ACCEPTANCE.md)

---

## 15. Copyright and permissions

**Proprietary — All Rights Reserved.**

Copyright © 2026 Mustafa Ahmed, to the extent of rights owned by the repository owner. All rights reserved.

No license is granted to use, copy, modify, adapt, distribute, sublicense, publish, or create derivative works from the project except where a separate written permission or applicable law allows it. Contributions and third-party components may be subject to separate ownership and license terms. See LICENSE.

This repository may be publicly viewable on GitHub. Public visibility is not a grant of permission to reuse the software. GitHub's platform terms may still permit viewing and forking within GitHub; changing the repository to private is necessary if you also want to restrict public access to the source. Existing copies, forks, and permissions granted under earlier licenses cannot be assumed to disappear when the repository's license changes.

For commercial, enterprise, evaluation, or other licensing inquiries, contact the repository owner through the GitHub repository.

---

*Documentation describes the intended and currently recorded behavior. Always inspect the code, configuration, security documentation, and acceptance evidence for the exact commit you use.*
