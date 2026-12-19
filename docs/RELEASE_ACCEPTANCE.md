# AEO Supervised MVP — Final Acceptance Procedure

Last updated: 2026-12-19  
Target branch: `feat/m1-reliable-task-store`  
Current user-tested branch head: `7d348a8341f0793b7705bda48def498f3fa7e74f`

This document is the remaining target-machine acceptance procedure. It deliberately separates tests that can run in CI from checks that require the user's Windows host, local CLI authentication or a human release decision.

## 1. What is already evidenced

- Windows 11 local acceptance at `7d348a8`: editable install, compileall, 113 pytest tests, Ruff lint and Ruff format passed (user-provided terminal output).
- In the latest acceptance attempt, `aeo doctor` from the repository root failed because the root was not initialized as an AEO workspace. A separate disposable workspace initialized successfully and passed doctor/status; its audit check verified an empty chain (`events=0`), which does not replace a non-empty audit event test. A prior one-event audit smoke is recorded in historical milestone evidence.
- GitHub Actions run [50520509413](https://github.com/MustafaAhmed007/Autonomous-Engineering-OS/actions/runs/50520509413) passed all eight Windows/Ubuntu × Python 3.11–3.14 jobs on code commit `76e34ab3d6d8629ae61d39b455c4cae3963356ec`; 113 tests/job, Ruff lint, formatting and compilation.
- The user's pull advanced the documentation branch to `7d348a8`. The 113-test Windows run validates the current Python source and tests; PR CI run `50521852728` passed 8/8 jobs on the current PR head.
- Playwright/Chromium read-only Windows smoke was previously reported successful.
- Automated tests cover Git-backed worktree execution, independent verification, bounded repair, cancellation requests, output-handle behavior, and audit integrity.

## 2. Pull and verify the final documentation head

Run from the repository checkout in Windows PowerShell 5.1:

```powershell
Set-Location "C:\AI-Engineering\Autonomous-Engineering-OS"
git status --short
git fetch origin
git pull --ff-only origin feat/m1-reliable-task-store
git rev-parse HEAD
git status --short
```

Expected commit is the latest branch head shown on GitHub after the documentation reconciliation commits. Do not proceed if the working tree contains user changes; preserve and review them first. Do not use reset, clean, force-pull or destructive cleanup.

## 3. Windows process/worktree acceptance

The reported 113-test Windows run at `7d348a8` includes cancellation, worktree, Git-backed end-to-end and orchestration test modules. PR CI run `50521852728` also passed 8/8 jobs on this branch head. Re-run the targeted suite if any source or test files change; otherwise this is a reproducibility command, not an unrecorded blocker. These tests use temporary disposable Git repositories and test workers; they do not call Antigravity, Claude, Codex, external websites or production systems.

```powershell
python -m pytest tests/test_cancellation.py tests/test_worktrees.py tests/test_end_to_end.py tests/test_orchestration.py -q
```

Then run the complete quality gate:

```powershell
python -m compileall -q src tests
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

Acceptance requires zero exit codes. Capture the terminal output and test summary in a local evidence folder under `.aeo\acceptance\`; do not commit raw logs automatically.

These tests validate the implementation on the target OS. They do not prove process-tree containment, sandboxing or safe execution of untrusted code.

## 4. Review the local machine inventory

The Windows acceptance run generated:

```text
.aeo\acceptance-20261219-233202\environment.json
```

Review it locally. Confirm it contains only the intended system/dependency facts. Before sharing or archiving a summary, remove usernames, serial numbers, machine IDs, private full paths, IP addresses if not needed, tokens, credential state details and other identifiers. Do not commit the raw machine inventory to this public repository.

M0 can be marked accepted only after this field-level review and a sanitized summary are recorded.

## 5. Provider authentication boundary

- Antigravity and Codex harmless smoke tests are already user-reported.
- Claude Code adapter tests and auth-status probing are implemented.
- Claude's live plan smoke is **deferred for this MVP** because the local CLI did not confirm an authenticated session. Do not paste API keys, OAuth tokens, credential files or raw auth output into GitHub or this chat.
- Claude live smoke is not a blocker for the worker-neutral MVP because the Antigravity and Codex adapters are available; it must remain explicitly deferred in release notes.

## 6. Security boundary and permitted operating mode

The accepted scope is supervised use on trusted projects only. Do not use this release for:
- untrusted repositories, prompts, dependencies or generated code under the normal user account;
- unattended or background execution;
- production credentials, customer data, production migrations or deployments;
- any workflow requiring guaranteed process-tree termination or OS-level filesystem/network isolation.

Use a disposable VM or dedicated low-privilege account, minimal credentials, restricted network and tested snapshots before any separate higher-risk evaluation. Git worktrees are not a sandbox.

Native Windows desktop automation and automatic prerequisite branch integration are deferred from this MVP. The owner must review and explicitly integrate prerequisite branches.

## 7. Release decision

The maintainer may call this a **supervised MVP release candidate** only after:
1. GitHub Actions run 50521852728 is green on the current PR head;
2. the user-generated machine inventory is reviewed and summarized without sensitive identifiers;
3. the evidence pack is reviewed and retained without exposing raw identifiers or credentials;
4. the documented security limitations are accepted by the owner.

PR #1 must remain draft/unmerged until the repository owner explicitly authorizes merge. Deployment, unattended execution and any production operation require separate approval.
