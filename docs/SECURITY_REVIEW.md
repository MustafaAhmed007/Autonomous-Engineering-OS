# AEO MVP Security Review

Review date: 2026-12-19  
Reviewed branch: `feat/m1-reliable-task-store`  
Reviewed code baseline: `76e34ab3d6d8629ae61d39b455c4cae3963356ec`  
Review type: source/documentation review; not a penetration test, sandbox validation or external audit.

## Executive decision

**Conditional acceptance for a supervised, trusted-project local MVP only. Not approved for untrusted code, unattended execution, shared multi-user service use or production deployment.**

The code has meaningful workflow controls: execution disabled by default, interactive approvals, shell-free argv invocation, task worktrees, independent verification, bounded retries/timeouts, conservative recovery and metadata audit events. Those controls reduce accidental misuse but do not establish an operating-system security boundary.

No attempt was made to test malicious payloads against a live workstation, access credentials, probe network egress or validate VM/container containment. Those claims would require a separate isolated security test.

## Reviewed areas and findings

| Area | Observed control | Finding / disposition |
|---|---|---|
| Approval and execution policy | Worker execution defaults off; CLI requires interactive confirmation; core checks execution-enabled and worker-enabled state | Suitable workflow gate for supervised use. A local user with filesystem/config access can change policy; this is not an authorization boundary against that user. |
| Process invocation | Worker and verifier commands are argument arrays with `shell=False`; output and time are bounded | Positive control. Child processes inherit the user's OS permissions. No process-tree containment or Job Object/cgroup boundary is implemented. |
| Worktree separation | Registered per-task Git worktree; worker and verifier use the same worktree; orchestrated path rejects fallback to control checkout | Reduces accidental edits to the control checkout. Does not isolate filesystem, credentials, network, registry or other processes. |
| Cancellation | Active run ID-bound request; process owning the direct-child handle performs terminate/wait/kill | Best-effort direct-child cancellation only. Descendants, detached processes and external effects may continue. |
| Recovery | Inactive run records become interrupted and require a human-reviewed retry | Conservative; no automatic retry. PID liveness can be affected by PID reuse/races, so ambiguous states must remain human-reviewed. |
| Output capture | File-backed output avoids inherited-pipe EOF hangs; only a bounded tail is persisted | Temporary spool disk usage has no hard quota. Treat the workspace and available disk as exposed to trusted worker behavior. |
| Verification | Explicitly configured argv commands, shell disabled, bounded timeouts, separate VERIFY approval and pass-only completion | Stronger than trusting worker self-report. Verification commands run with the user's permissions and can themselves modify files or access the network. |
| Audit | Metadata-only JSONL, sequence numbers, previous-hash chain and SHA-256 validation | Tamper-evident against partial edits/reordering. Not tamper-proof: a local actor able to rewrite the full file can recompute the chain. No remote anchoring or signatures. |
| Browser inspection | Fresh ephemeral headless context, no personal profile, downloads disabled, HTTP/HTTPS checks, local/private destination rejection and per-request routing checks | Reduced browser exposure. DNS rebinding/TOCTOU and GET-triggered side effects remain possible. Not an SSRF-proof network boundary. |
| Provider adapters | No permission-bypass flags added by adapters; provider auth probes avoid reporting credentials | Provider-specific CLI behavior and sandbox semantics remain outside AEO's control. A provider sandbox flag does not contain all AEO processes. |
| Dependency branch handoff | Dependency state gate; branches start from control HEAD | No automatic commit/cherry-pick/merge. Owner must explicitly integrate prerequisite code. This is a correctness limitation, not a security control. |

## Release-scope risk classification

### High risk outside the accepted MVP scope

1. Running untrusted repositories, dependencies, prompts or generated code under the user's normal account.
2. Unattended execution or long-lived background agents.
3. Workflows requiring strong process-tree, filesystem, network or credential isolation.
4. Production credentials, customer data, production migrations, deployment or irreversible external actions.

These uses are explicitly prohibited by the current product scope. Use a disposable VM or a dedicated low-privilege account, minimal credentials, restricted network access and a tested snapshot/rollback process before considering a separate security design.

### Residual risks within supervised trusted-project use

- Direct-child-only cancellation and PID identity limitations.
- Temporary worker output spool without a hard disk quota.
- Locally mutable audit chain.
- Browser DNS rebinding and GET side effects.
- Human error when enabling workers or configuring verification commands.
- Manual dependency branch integration.

These are documented and require operator awareness. Do not describe them as fixed.

## Required operational controls

Before any worker execution:
1. Use a disposable clone or worktree and inspect the Git diff before integrating changes.
2. Keep execution disabled except for the specific supervised run.
3. Enable only the intended worker; use the least permissive provider mode available.
4. Configure only trusted verification commands.
5. Use no production credentials, personal browser profiles or customer data.
6. Set bounded attempts and elapsed time; inspect processes after cancellation or timeout.
7. Inspect output reports for secrets before sharing.
8. Verify audit integrity and retain evidence outside the worker's writable area when tamper resistance matters.

## Review conclusion

The reviewed design is coherent for a **local, supervised MVP operating on trusted projects**. This review does not approve AEO as a secure sandbox or autonomous production engineer. The repository's cancellation, worktree and orchestration test suites passed in the user's Windows 113-test run. This validates the tested code paths, not process-tree containment or a live provider's complete process lifecycle. A supervised real-provider smoke is recommended before routine use.
