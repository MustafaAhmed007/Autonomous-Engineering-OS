# Security Policy and Threat Model

AEO coordinates external coding agents and local tools. Those agents may read, write, execute programs, access networks, or use credentials available to the operating-system account. AEO is a privileged automation controller.

## Current controls
- Worker execution disabled by default.
- Worker must be explicitly enabled in local config.
- Interactive approval is required for each run.
- Non-interactive sessions cannot approve execution.
- Commands use argument arrays with shell=False.
- Working directory is the AEO workspace.
- Timeouts and bounded stdout/stderr are enforced.
- Local state is excluded from Git by default.

## Important limitations
The current implementation does not provide a process/container/VM sandbox, network egress restrictions, filesystem ACL isolation, credential brokering, guaranteed secret redaction, or protection against a malicious worker running with the user's permissions. Do not use this foundation for untrusted repositories or unattended production operations.

For higher-risk work, use a disposable VM or dedicated low-privilege OS account, fresh Git worktree/clone, minimal credentials, restricted network access, and snapshots/rollback. Keep the primary workstation and personal browser profile outside the worker trust boundary.

## Public repository hygiene
Never commit API keys, tokens, passwords, private keys, browser cookies, session state, authenticated browser profiles, customer data, private source code, or raw logs that may contain secrets.

## Reporting a vulnerability
Do not publish exploit details or secrets in a public issue. Contact the repository owner through a private GitHub security advisory or another private channel.
