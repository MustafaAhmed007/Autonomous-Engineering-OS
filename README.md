# Autonomous Engineering OS (AEO)

A modular, safety-first engineering control plane for planning, executing, verifying, and recording software-delivery work across interchangeable AI coding workers.

> **Status: foundation under active development.** This repository is not yet a production-ready autonomous agent. Capabilities are introduced behind explicit acceptance tests and safety gates.

## Goals

- Keep orchestration independent from any one model or coding agent.
- Start with Google Antigravity CLI as the first worker integration.
- Add Claude Code, Codex CLI, and other workers through adapters rather than hard-coded dependencies.
- Prefer deterministic tools (tests, linters, Git, browser automation) over screenshot-driven interaction when possible.
- Make every task traceable from requirement to evidence.
- Default to human approval for agent execution and all consequential operations.
- Run locally on Windows first, with portability considered in the architecture.

## Current foundation

The initial release establishes a Python standard-library control plane with:

- Workspace initialization and health checks.
- A durable JSON task ledger.
- Configurable worker command adapters, including an Antigravity CLI adapter (1.5.9 contract supplied by the target user).
- Explicit execution enablement and interactive approval.
- Timeouts, bounded output, and structured run records.
- Unit tests and CI.

The Antigravity adapter defaults to print mode, JSON output and plan mode. Edit-capable modes must be explicitly selected in local worker configuration; AEO execution enablement and per-run approval remain separate gates. The adapter never adds Antigravity's permission-bypass option. The optional Antigravity sandbox flag is not treated as proof of secure isolation.

The initial release does **not** claim to provide a secure OS sandbox. A coding worker may have the permissions of the account running it. Use a disposable project clone, a dedicated Windows account or VM, and least-privilege credentials for untrusted tasks.

## Requirements

- Python 3.11 or newer.
- Git.
- A supported coding worker CLI for actual agent execution (optional for the foundation).

## Quick start

From the repository root:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
aeo init
aeo doctor
aeo status
```

Without installing the package:

```powershell
python -m aeo init
python -m aeo doctor
python -m aeo status
```

## Safety model

- Worker execution is disabled by default.
- Enabling execution requires an explicit local configuration change.
- Each run requires an interactive approval; unattended approval is not implemented in this foundation.
- Commands are launched with argument arrays (never through a shell).
- Worker working directories are restricted to the initialized workspace.
- Timeouts and output limits are enforced.
- Do not store API keys, browser profiles, cookies, tokens, or private project data in this public repository.

These controls reduce accidental execution risk; they do not replace OS-level sandboxing.

## Project status

See [ROADMAP.md](ROADMAP.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/SECURITY.md](docs/SECURITY.md), and [MILESTONE_LEDGER.md](MILESTONE_LEDGER.md).

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Contributions

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md) before submitting changes.
