# Security Policy and Threat Model

AEO coordinates external coding agents and local tools. Those agents may read, write, execute programs, access networks, or use credentials available to the operating-system account. AEO is a privileged automation controller. Managed Git worktrees separate source trees but workers and verifiers still run as the same OS user. The orchestrated execution path validates the registered task worktree and refuses to fall back to the control workspace.

## Current controls
- Worker execution disabled by default.
- Worker must be explicitly enabled in local config.
- Interactive approval is required for each run.
- Non-interactive sessions cannot approve execution.
- Commands use argument arrays with shell=False.
- Control-plane state stays in the AEO workspace; task workers and verifiers use the registered task worktree when invoked through the managed execution path.
- Timeouts and bounded stdout/stderr are enforced.
- Local state is excluded from Git by default.

## Important limitations
The current implementation does not provide a process/container/VM sandbox, network egress restrictions, filesystem ACL isolation, credential brokering, guaranteed secret redaction, or protection against a malicious worker running with the user's permissions. Do not use this foundation for untrusted repositories or unattended production operations.

For higher-risk work, use a disposable VM or dedicated low-privilege OS account, fresh Git worktree/clone, minimal credentials, restricted network access, and snapshots/rollback. Keep the primary workstation and personal browser profile outside the worker trust boundary.

## Public repository hygiene
Never commit API keys, tokens, passwords, private keys, browser cookies, session state, authenticated browser profiles, customer data, private source code, or raw logs that may contain secrets.

## Reporting a vulnerability
Do not publish exploit details or secrets in a public issue. Contact the repository owner through a private GitHub security advisory or another private channel.


## Independent verification commands

The verifier runs only commands explicitly configured under `.aeo/config.json` → `verification.commands`. Each command is an argument array (not a shell string), has a bounded timeout, and requires an interactive `VERIFY` confirmation through the CLI. Every check must exit zero before the task can be marked completed. Failure or timeout records a local report and leaves the task awaiting verification.

This is not a sandbox: verification commands run with the current user's operating-system permissions and can modify files or access the network. Configure only trusted checks (for example, project test/lint commands), use a disposable worktree, and inspect report output before sharing because it may contain secrets.


## Git worktree boundary

AEO's task worktrees provide source-tree separation, not a security boundary. Workers and verifier commands still run as the current OS user. Creation refuses a dirty repository; removal refuses dirty worktrees and does not use force. Review untracked files and branch contents before any cleanup. Use a disposable VM or low-privilege account for untrusted code.


## Local audit log

AEO's `.aeo/audit.jsonl` stores bounded metadata events with a SHA-256 hash chain. The verifier detects changed, reordered or removed entries when the chain is checked against its current contents. It does not provide remote anchoring, signatures, immutable storage or protection against an actor who can rewrite the complete log and recompute hashes. Treat it as local tamper evidence, not a security boundary. Event payloads must not contain prompts, tokens, credentials or raw worker output.


## Bounded execution and repair

`aeo task execute` requires an interactive `EXECUTE` confirmation that displays the maximum attempts and elapsed-time budget. That approval covers only the disclosed task/worker sequence. Worker execution must still be enabled and the selected worker enabled in local configuration. The orchestrator passes the remaining time to each worker and verification command, stops at the attempt/time budget, and supplies repair feedback derived from failed check names, statuses and return codes—not raw command output.

This is bounded orchestration, not autonomous permission escalation. Every worker and verifier still runs with the current user's OS permissions. A subprocess timeout does not guarantee descendant-process termination; process-tree containment is not claimed. Use disposable worktrees/VMs and trusted verification commands. Browser and desktop automation remain disabled/not implemented in this phase.


## Worker cancellation boundary

Cancellation requests are bound to the active task/run ID. The AEO process holding the direct child process handle performs termination; the separate CLI does not kill an arbitrary PID. The owner allows five seconds for graceful exit before killing the direct child. This does not contain or reliably terminate child descendants, detached processes or external effects. Treat cancellation as best-effort; inspect processes, repository changes and external systems before retrying.


## Browser inspection boundary

The optional `aeo browser inspect` command requires interactive `BROWSER` approval and launches headless Chromium in a new, non-persistent context. It does not load the user's profile, store browser state, expose click/form/download actions, or intentionally reuse credentials. URL checks allow HTTP/HTTPS only and reject embedded credentials, localhost and non-public IP resolutions; each routed request is checked again. DNS can change between validation and the browser's own connection, so this is not an SSRF-proof boundary or a network sandbox. Navigation can trigger server-side effects even for GET requests. Inspect only trusted public URLs. Browser support is not a secure isolation mechanism.


## Release review references

The scoped static review and its conditional supervised-MVP decision are recorded in [SECURITY_REVIEW.md](SECURITY_REVIEW.md). The remaining Windows acceptance procedure and release decision criteria are in [RELEASE_ACCEPTANCE.md](RELEASE_ACCEPTANCE.md). Neither document claims OS-level isolation or a penetration test.
