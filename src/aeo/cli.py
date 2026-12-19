"""Command-line interface for AEO."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from aeo import __version__
from aeo.audit import list_audit_events, verify_audit_log
from aeo.browser import inspect_url
from aeo.core import (
    AEOError,
    add_task,
    doctor,
    get_task,
    init_workspace,
    load_tasks,
    recover_interrupted_runs,
    request_task_cancel,
    resolve_interrupted_task,
    run_task,
    verify_task,
)
from aeo.orchestration import execute_task
from aeo.planning import RetryPolicy
from aeo.scheduler import build_schedule
from aeo.specifications import (
    build_plan,
    list_specifications,
    load_specification,
    materialize_specification_tasks,
    save_specification,
)
from aeo.verification import run_verification
from aeo.worktrees import (
    create_task_worktree,
    ensure_task_worktree,
    get_task_worktree,
    list_task_worktrees,
    remove_task_worktree,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aeo",
        description="Safety-first engineering control plane.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--workspace",
        help="Workspace directory (default: current directory).",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Initialize a new AEO workspace.")
    commands.add_parser("doctor", help="Check prerequisites and configured workers.")
    commands.add_parser("status", help="Show task ledger summary.")
    commands.add_parser(
        "recover", help="Mark inactive worker runs interrupted; never retries them."
    )
    audit_parser = commands.add_parser("audit", help="Inspect the append-only workspace audit log.")
    audit_commands = audit_parser.add_subparsers(dest="audit_command", required=True)
    audit_list = audit_commands.add_parser("list", help="Show recent audit events.")
    audit_list.add_argument("--limit", type=int, default=100)
    audit_commands.add_parser("verify", help="Verify audit sequence and hash chain.")

    task_parser = commands.add_parser("task", help="Manage engineering tasks.")
    task_commands = task_parser.add_subparsers(dest="task_command", required=True)
    add_parser = task_commands.add_parser("add", help="Add a task.")
    add_parser.add_argument("--title", required=True)
    add_parser.add_argument("--prompt", required=True)
    task_commands.add_parser("list", help="List tasks.")
    cancel_parser = task_commands.add_parser(
        "cancel", help="Request cancellation of an active worker."
    )
    cancel_parser.add_argument("task_id")
    task_commands.add_parser(
        "ready", help="Show runnable and dependency-blocked tasks; does not execute."
    )
    check_parser = task_commands.add_parser(
        "check", help="Run configured independent verification checks."
    )
    check_parser.add_argument("task_id")

    run_parser = task_commands.add_parser("run", help="Run a task with an enabled worker.")
    run_parser.add_argument("task_id")
    run_parser.add_argument("--worker", default="antigravity")

    execute_parser = task_commands.add_parser(
        "execute", help="Run, independently verify and boundedly repair a task."
    )
    execute_parser.add_argument("task_id")
    execute_parser.add_argument("--worker", default="antigravity")
    execute_parser.add_argument("--max-attempts", type=int, default=1)
    execute_parser.add_argument("--max-elapsed-seconds", type=int, default=1800)

    retry_parser = task_commands.add_parser(
        "retry", help="Resolve an interrupted task for a reviewed retry."
    )
    retry_parser.add_argument("task_id")
    retry_parser.add_argument("--rationale", required=True)

    verify_parser = task_commands.add_parser("verify", help="Complete a task with evidence.")
    verify_parser.add_argument("task_id")
    verify_parser.add_argument("--evidence", required=True)

    worktree_parser = commands.add_parser("worktree", help="Manage isolated Git task worktrees.")
    worktree_commands = worktree_parser.add_subparsers(dest="worktree_command", required=True)
    worktree_create = worktree_commands.add_parser("create", help="Create a clean task worktree.")
    worktree_create.add_argument("task_id")
    worktree_commands.add_parser("list", help="List Git worktrees.")
    worktree_remove = worktree_commands.add_parser(
        "remove", help="Remove a clean managed task worktree."
    )
    worktree_remove.add_argument("task_id")

    browser_parser = commands.add_parser("browser", help="Inspect public pages with Playwright.")
    browser_commands = browser_parser.add_subparsers(dest="browser_command", required=True)
    browser_inspect = browser_commands.add_parser(
        "inspect", help="Open a public URL in an ephemeral read-only context."
    )
    browser_inspect.add_argument("url")
    browser_inspect.add_argument("--timeout-ms", type=int, default=15000)

    spec_parser = commands.add_parser("spec", help="Manage validated engineering specifications.")
    spec_commands = spec_parser.add_subparsers(dest="spec_command", required=True)
    spec_add = spec_commands.add_parser("add", help="Validate and store a JSON specification.")
    spec_add.add_argument("file", type=Path, help="Path to a specification JSON file.")
    spec_commands.add_parser("list", help="List stored specifications.")
    spec_show = spec_commands.add_parser("show", help="Display a stored specification.")
    spec_show.add_argument("spec_id")
    spec_plan = spec_commands.add_parser(
        "plan", help="Print dependency-ordered plan; does not execute."
    )
    spec_plan.add_argument("spec_id")
    spec_enqueue = spec_commands.add_parser(
        "enqueue", help="Create pending task-ledger entries; does not execute."
    )
    spec_enqueue.add_argument("spec_id")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    workspace = Path(args.workspace or Path.cwd()).resolve()

    try:
        if args.command == "init":
            state = init_workspace(workspace)
            print(f"Initialized AEO workspace: {state}")
            print("Worker execution is disabled. Review .aeo/config.json before enabling.")
            return 0

        if args.command == "doctor":
            results = doctor(workspace)
            for item in results:
                print(f"[{item['status'].upper():8}] {item['name']}: {item['detail']}")
            return 1 if any(item["status"] == "fail" for item in results) else 0

        if args.command == "audit":
            if args.audit_command == "list":
                print(json.dumps(list_audit_events(workspace, args.limit), indent=2))
                return 0
            result = verify_audit_log(workspace)
            print(json.dumps(result, indent=2))
            return 0 if result["valid"] else 1

        if args.command == "recover":
            recovered = recover_interrupted_runs(workspace)
            print(json.dumps({"recovered": recovered, "count": len(recovered)}, indent=2))
            return 0

        if args.command == "status":
            tasks = load_tasks(workspace)
            counts: dict[str, int] = {}
            for task in tasks:
                status = task.get("status", "unknown")
                counts[status] = counts.get(status, 0) + 1
            summary = {
                "workspace": str(workspace),
                "total": len(tasks),
                "by_status": counts,
            }
            print(json.dumps(summary, indent=2))
            return 0

        if args.command == "worktree":
            if args.worktree_command == "list":
                print(json.dumps(list_task_worktrees(workspace), indent=2))
                return 0
            if not sys.stdin.isatty():
                raise AEOError("Interactive terminal required; worktree mutation is blocked.")
            if args.worktree_command == "create":
                get_task(workspace, args.task_id)
                print("A new Git branch and isolated working directory will be created.")
                if input("Type WORKTREE to approve creation: ").strip() != "WORKTREE":
                    print("Worktree creation cancelled.")
                    return 2
                result = create_task_worktree(workspace, args.task_id, approved=True)
                print(json.dumps(result, indent=2))
                return 0
            if args.worktree_command == "remove":
                print("Only a clean managed worktree will be removed; its Git branch is preserved.")
                if input("Type REMOVE to approve removal: ").strip() != "REMOVE":
                    print("Worktree removal cancelled.")
                    return 2
                result = remove_task_worktree(workspace, args.task_id, approved=True)
                print(json.dumps(result, indent=2))
                return 0

        if args.command == "browser":
            if not sys.stdin.isatty():
                raise AEOError("Interactive terminal required; browser navigation is blocked.")
            print(
                "A fresh headless context will visit this URL. "
                "GET requests may have external effects."
            )
            if input("Type BROWSER to approve navigation: ").strip() != "BROWSER":
                print("Browser navigation cancelled.")
                return 2
            result = inspect_url(args.url, approved=True, timeout_ms=args.timeout_ms)
            print(json.dumps(result, indent=2))
            return 0

        if args.command == "spec":
            if args.spec_command == "add":
                try:
                    payload = json.loads(args.file.read_text(encoding="utf-8-sig"))
                except json.JSONDecodeError as exc:
                    raise AEOError(f"Specification file is not valid JSON: {exc}") from exc
                except OSError as exc:
                    raise AEOError(f"Cannot read specification file {args.file}: {exc}") from exc
                spec = save_specification(workspace, payload)
                print(
                    json.dumps(
                        {"id": spec.id, "title": spec.title, "tasks": len(spec.tasks)},
                        indent=2,
                    )
                )
                return 0
            if args.spec_command == "list":
                print(json.dumps(list_specifications(workspace), indent=2))
                return 0
            if args.spec_command == "show":
                spec = load_specification(workspace, args.spec_id)
                print(
                    json.dumps(
                        {
                            "id": spec.id,
                            "title": spec.title,
                            "objective": spec.objective,
                            "constraints": list(spec.constraints),
                            "acceptance_criteria": [
                                {
                                    "id": item.id,
                                    "description": item.description,
                                    "verification": item.verification,
                                }
                                for item in spec.acceptance_criteria
                            ],
                            "tasks": [
                                {
                                    "id": item.id,
                                    "title": item.title,
                                    "description": item.description,
                                    "depends_on": list(item.depends_on),
                                    "acceptance_criteria": list(item.acceptance_criteria),
                                }
                                for item in spec.tasks
                            ],
                        },
                        indent=2,
                    )
                )
                return 0
            if args.spec_command == "plan":
                print(json.dumps(build_plan(workspace, args.spec_id), indent=2))
                return 0
            if args.spec_command == "enqueue":
                result = materialize_specification_tasks(workspace, args.spec_id)
                print(json.dumps(result, indent=2))
                return 0

        if args.command == "task":
            if args.task_command == "add":
                task = add_task(workspace, args.title, args.prompt)
                print(json.dumps(task, indent=2))
                return 0
            if args.task_command == "list":
                print(json.dumps(load_tasks(workspace), indent=2))
                return 0
            if args.task_command == "cancel":
                if not sys.stdin.isatty():
                    raise AEOError(
                        "Interactive terminal required; cancellation request is blocked."
                    )
                print("The AEO run owner stops its direct worker process; descendants may remain.")
                if input("Type CANCEL to request cancellation: ").strip() != "CANCEL":
                    print("Cancellation request aborted.")
                    return 2
                result = request_task_cancel(workspace, args.task_id)
                print(json.dumps(result, indent=2))
                return 0
            if args.task_command == "ready":
                print(json.dumps(build_schedule(load_tasks(workspace)), indent=2))
                return 0
            if args.task_command == "check":
                if not sys.stdin.isatty():
                    raise AEOError("Interactive terminal required; verification is blocked.")
                print("Configured verification commands run with your current OS permissions.")
                if input("Type VERIFY to approve these checks: ").strip() != "VERIFY":
                    print("Verification cancelled.")
                    return 2
                execution_root = get_task_worktree(workspace, args.task_id)
                report = run_verification(
                    workspace,
                    args.task_id,
                    approved=True,
                    execution_root=execution_root,
                )
                print(json.dumps(report, indent=2))
                return 0 if report["status"] == "passed" else 1
            if args.task_command == "retry":
                if not sys.stdin.isatty():
                    raise AEOError(
                        "Interactive terminal required; interrupted-task retry is blocked."
                    )
                print(
                    "The previous worker may have partially changed files or left child processes."
                )
                confirmation = input(
                    "Type RETRY to record your decision and re-queue this task: "
                ).strip()
                if confirmation != "RETRY":
                    print("Retry cancelled.")
                    return 2
                task = resolve_interrupted_task(workspace, args.task_id, args.rationale)
                print(f"Task {task['id']} returned to pending after recorded human review.")
                return 0
            if args.task_command == "verify":
                task = verify_task(workspace, args.task_id, args.evidence)
                print(f"Task {task['id']} marked completed with supplied evidence.")
                return 0
            if args.task_command == "execute":
                policy = RetryPolicy(
                    max_attempts=args.max_attempts,
                    max_elapsed_seconds=args.max_elapsed_seconds,
                )
                task = get_task(workspace, args.task_id)
                print(
                    f"Task: {task['title']} | Worker: {args.worker} | "
                    f"Maximum attempts: {policy.max_attempts} | "
                    f"Time budget: {policy.max_elapsed_seconds}s"
                )
                print(
                    "This runs an external coding agent and configured verification commands "
                    "with your current OS permissions inside a per-task Git worktree. "
                    "One approval covers worktree creation/reuse and the disclosed bounded "
                    "sequence; changes are retained for review."
                )
                if not sys.stdin.isatty():
                    raise AEOError("Interactive terminal required; bounded execution is blocked.")
                if input("Type EXECUTE to approve this bounded sequence: ").strip() != "EXECUTE":
                    print("Execution cancelled.")
                    return 2
                result = execute_task(
                    workspace,
                    args.task_id,
                    args.worker,
                    policy=policy,
                    approved=True,
                )
                print(json.dumps(result, indent=2))
                return 0 if result["status"] == "completed" else 1

            if args.task_command == "run":
                task = get_task(workspace, args.task_id)
                print(f"Task: {task['title']} | Worker: {args.worker}")
                print(
                    "This starts an external coding agent with the current user's OS permissions "
                    "inside a per-task Git worktree. Changes are retained for review."
                )
                if not sys.stdin.isatty():
                    raise AEOError(
                        "Interactive terminal required; non-interactive execution is blocked."
                    )
                if input("Type RUN to approve this execution: ").strip() != "RUN":
                    print("Execution cancelled.")
                    return 2
                execution_root = ensure_task_worktree(
                    workspace, args.task_id, args.worker, approved=True
                )
                result = run_task(
                    workspace,
                    args.task_id,
                    args.worker,
                    approved=True,
                    execution_root=execution_root,
                )
                print(json.dumps(result, indent=2))
                return 0 if result["status"] == "awaiting_verification" else 1

    except AEOError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    parser.error("Unsupported command.")
    return 2
