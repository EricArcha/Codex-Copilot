"""Optional project hook for a thread's pending verified Desktop candidate."""
from __future__ import annotations

import re
import shlex
import shutil
from pathlib import Path
from typing import Any

from . import execution


def _review_command(command: str, run_id: str, data: dict[str, Any]) -> bool:
    if not isinstance(command, str) or re.search(r"[\n\r;&|<>`$()]", command):
        return False
    try:
        words = shlex.split(command, posix=True)
    except ValueError:
        return False
    if words and ("/" in words[0] or "\\" in words[0]):
        binary = Path(words[0])
        resolved = shutil.which(binary.name)
        if not binary.is_absolute() or not resolved or binary.resolve() != Path(resolved).resolve():
            return False
    if words and Path(words[0]).name in {"git", "git.exe"}:
        return (len(words) >= 2 and words[1] in {"status", "diff"} and
                (words[1] != "diff" or {"--no-ext-diff", "--no-textconv"}.issubset(words)) and
                all(word in {"--short", "--branch", "--stat", "--cached", "--no-ext-diff", "--no-color"}
                    | {"--no-textconv"}
                    for word in words[2:]))
    if len(words) < 5 or Path(words[0]).name not in {"codex-copilot", "codex-copilot.exe", "codex-copilot.cmd"}:
        return False
    if words.count("--run-id") != 1 or words[words.index("--run-id") + 1:][:1] != [run_id]:
        return False
    from .cli import _parser
    try:
        args = _parser().parse_args(words[1:])
    except SystemExit:
        return False
    if args.command == "run":
        reviewer = execution._latest_phase(data, "final_review")
        reviewed = (execution._bound_success(reviewer) and reviewer["ordinal"] > data["review_after"])
        return (args.action == "status" or (args.action == "begin" and args.resume_consumed is not None) or
                (args.action == "verify" and reviewed and args.engineering is None and args.review in {"passed", "failed"}) or
                (args.action == "close" and args.outcome in {"completed", "paused"}))
    if args.command != "_delegate":
        return False
    if args.action == "complete":
        return True
    return (args.action == "dispatch" and args.phase == "final_review" and
            args.role in {"copilot_reviewer", "copilot_final_reviewer", "copilot_astra_final_reviewer"} and
            not args.override and not args.grant_id)


def evaluate(run_id: str, event: dict[str, Any], *, fallback_command: str | None = None,
             fallback_acceptance: str | None = None, fallback_cwd: str | None = None) -> dict[str, Any]:
    """Apply only to the explicitly configured run and its original thread."""
    if event.get("hook_event_name") != "PreToolUse" or event.get("agent_id"):
        return {}
    with execution._database(read_only=True) as db:
        data = execution._load(db, run_id)
    if (event.get("session_id") != data.get("parent_session_id") or
            data["status"] not in {"active", "paused"} or not data.get("workflow") or
            not data.get("independent_review") or
            data["engineering"] != "passed" or data["review"] != "pending"):
        return {}
    name = event.get("tool_name", "")
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    if name == "Bash" and _review_command(tool_input.get("command", ""), run_id, data):
        return {}
    reviewer = execution._latest_phase(data, "final_review")
    if name in {"Agent", "spawn_agent", "collaboration.spawn_agent"} and reviewer and reviewer["outcome"] is None:
        if not reviewer["followup_id"] and tool_input.get("agent_type") == reviewer["role"]:
            return {}
    if (name in {"collaboration.followup_task", "followup_task", "send_input", "collaboration.send_input"} and reviewer and
            reviewer["outcome"] is None and reviewer["followup_id"] and reviewer["session_id"] and
            (tool_input.get("id") if name.endswith("send_input") else tool_input.get("target")) == reviewer["session_id"]):
        return {}
    if name in {"wait_agent", "collaboration.wait_agent"} and reviewer:
        return {}
    if (name == "Bash" and isinstance(fallback_command, str) and fallback_command.strip() and
            isinstance(fallback_acceptance, str) and fallback_acceptance.strip() and
            isinstance(fallback_cwd, str) and Path(fallback_cwd).is_absolute() and
            isinstance(event.get("cwd"), str) and Path(event["cwd"]).resolve() == Path(fallback_cwd).resolve() and
            all(not tool_input.get(key) or (isinstance(tool_input[key], str) and
                Path(tool_input[key]).resolve() == Path(fallback_cwd).resolve()) for key in ("workdir", "cwd")) and
            not re.search(r"[\n\r;&|<>`$()*?\[\]{}~]", fallback_command) and
            tool_input.get("command") == fallback_command and
            not (reviewer and reviewer["outcome"] in {None, "unknown"}) and
            execution.restrictive_window_held(data)):
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext":
                "Authorized alternate acceptance: " + fallback_acceptance}}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "A verified candidate awaits independent review. Check its original run and complete or checkpoint the review before switching work."}}
