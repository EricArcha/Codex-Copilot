from __future__ import annotations

import argparse
import builtins
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from . import VERSION, delegation, execution, model, model_policy
from .release_identity import check as check_release_identity
from .config_edit import parse_toml
from .config_policy import config_checks, require_dispatch_config
from .delegation import DelegationDenied, complete as complete_delegation, dispatch as dispatch_delegation, trace
from .installer import (
    AGENT_FILES,
    DEFAULT_MODEL_UNAVAILABLE,
    SYMLINK_RISK_WARNING,
    InstallError,
    artifact_matches,
    configure_default_model,
    expected_artifact_targets,
    install,
    load_manifest,
    uninstall,
)
from .metrics import project_hash, record, summarize
from .measurement import begin as begin_measurement, compare as compare_measurements, enabled as measurement_enabled, end as end_measurement, set_enabled as set_measurement_enabled
from .paths import SKILL_NAMES, bin_dir, codex_home, skill_locations, skills_home
from .process import codex_command, codex_resolution, run_codex
from .user_path import normalize
from .profile import active_profile, set_profile
from .quota import QuotaSnapshot, get_quota, unknown_snapshot
from .routing import Profile, QuotaBand, TaskLevel, launch_level, mode_advice, route_for


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codex-copilot", description="Quota-aware Codex orchestration")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)
    resume_hook = sub.add_parser("_resume-hook", help=argparse.SUPPRESS)
    resume_hook.add_argument("--run-id", required=True)
    resume_hook.add_argument("--fallback-command")
    resume_hook.add_argument("--fallback-acceptance")
    resume_hook.add_argument("--fallback-cwd")

    install_parser = sub.add_parser("install", help="Install the skill, agents, CLI, and managed config")
    install_parser.add_argument("--mode", choices=("symlink", "copy"),
                                help="Installation mode (default: copy; model-only opt-in reuses the installed mode)")
    install_parser.add_argument("--dry-run", action="store_true")
    install_parser.add_argument("--yes", action="store_true", help="Confirm the displayed installation plan")
    install_parser.add_argument("--set-default-model", action="store_true",
                                help="After installation, set the recommended model as the default for new chats")
    install_parser.add_argument("--add-to-path", action="store_true", help="Opt in to managed Windows user PATH changes")
    install_parser.add_argument("--implicit-invocation", choices=("on", "off"), help="Allow automatic skill invocation (new copy installs: on; preserves the installed choice)")

    default_parser = sub.add_parser("default-model", help="Preview the Desktop default recommendation or apply a confirmed preview")
    default_parser.add_argument("--json", action="store_true")
    default_parser.add_argument("--apply-plan", metavar="TOKEN", help="Apply exactly the preview that the user confirmed")

    uninstall_parser = sub.add_parser("uninstall", help="Remove managed installation artifacts")
    uninstall_parser.add_argument("--dry-run", action="store_true")

    doctor_parser = sub.add_parser("doctor", help="Check installation and quota integration")
    doctor_parser.add_argument("--json", action="store_true")
    doctor_parser.add_argument("--skip-quota", action="store_true", help="Check installation without starting the quota reader")

    status_parser = sub.add_parser("status", help="Read current ChatGPT rate-limit windows")
    status_parser.add_argument("--json", action="store_true")
    status_parser.add_argument("--refresh", action="store_true")
    status_parser.add_argument("--task-shape", choices=("single", "multi-stage", "iteration", "blocked"),
                               help="Explain the mode choice at an authorized development boundary")
    status_parser.add_argument("--task-level", choices=("L1", "L2", "L3"))
    status_parser.add_argument("--ready", action="store_true",
                               help="Scope, acceptance, environment, writer, stop and review budget confirmed")
    status_parser.add_argument("--desktop-persistent-available", action="store_true",
                               help="Desktop offers this account Persistent (advisory only)")

    launch_parser = sub.add_parser("launch", help="Start Codex after quota-aware model selection")
    launch_parser.add_argument("--level", choices=("routine", "complex", "critical"), default="routine")
    launch_parser.add_argument("--dry-run", action="store_true")
    launch_parser.add_argument("--override-quota", action="store_true")
    launch_parser.add_argument("--profile", choices=tuple(profile.value for profile in Profile))
    launch_parser.add_argument("codex_args", nargs=argparse.REMAINDER)

    metrics_parser = sub.add_parser("metrics", help="Summarize local privacy-preserving route metrics")
    metrics_parser.add_argument("--days", type=int, default=30)
    metrics_parser.add_argument("--json", action="store_true")

    trace_parser = sub.add_parser("trace", help="Show the retained declared subagent trace")
    trace_parser.add_argument("--run")
    trace_parser.add_argument("--json", action="store_true")

    measure_parser = sub.add_parser("measure", help="Opt-in task-level allowance measurement")
    measure_parser.add_argument("action", choices=("on", "off", "status", "begin", "end", "compare"))
    measure_parser.add_argument("--run-id")
    measure_parser.add_argument("--variant", choices=("skill", "baseline"))
    measure_parser.add_argument("--task-level", choices=tuple(level.value for level in TaskLevel))
    measure_parser.add_argument("--task-kind", choices=("bugfix", "feature", "refactor", "maintenance"))
    measure_parser.add_argument("--root-model")
    measure_parser.add_argument("--project")
    measure_parser.add_argument("--outcome", choices=("success", "failure", "paused"))
    measure_parser.add_argument("--if-enabled", action="store_true")
    measure_parser.add_argument("--primary-used", type=float)
    measure_parser.add_argument("--secondary-used", type=float)
    measure_parser.add_argument("--primary-reset", type=int)
    measure_parser.add_argument("--secondary-reset", type=int)
    measure_parser.add_argument("--skill-run")
    measure_parser.add_argument("--baseline-run")
    measure_parser.add_argument("--json", action="store_true")

    profile_parser = sub.add_parser("profile", help="Show or select a Codex-Copilot routing profile")
    profile_parser.add_argument("action", choices=("list", "show", "set"))
    profile_parser.add_argument("profile", nargs="?", choices=tuple(profile.value for profile in Profile))

    run = sub.add_parser("run", help="Manage a durable bounded execution run")
    run.add_argument("action", choices=("begin", "status", "checkpoint", "close", "accept-plan", "authorize-write", "reclassify", "verify"))
    run.add_argument("--run-id", required=True)
    run.add_argument("--task-level", choices=tuple(level.value for level in TaskLevel))
    run.add_argument("--profile", choices=tuple(profile.value for profile in Profile))
    run.add_argument("--workflow", choices=tuple(execution.WORKFLOW_LEVELS))
    run.add_argument("--self-review", action="store_true")
    run.add_argument("--review-rework", choices=tuple(execution.REWORK_CALLS),
                     help="Begin a heavy run with one budgeted repair by the selected original writer")
    run.add_argument("--pre-review-recovery", action="store_true",
                     help="Reserve one shared pre-review recovery on a new heavy Terra 3/6 run")
    run.add_argument("--light-review-rework", action="store_true",
                     help="Reserve a Terra repair and original reviewer recheck on a new L1 2/4 run")
    run.add_argument("--engineering-rework", action="store_true",
                     help="Also budget one repair after failed engineering checks before the first heavy review")
    run.add_argument("--astra-unavailable", action="store_true")
    run.add_argument("--normal-calls", type=int)
    run.add_argument("--worst-calls", type=int)
    run.add_argument("--call-limit", type=int)
    run.add_argument("--reserve-calls", type=int, default=0)
    run.add_argument("--smoke-calls", type=int, default=3)
    run.add_argument("--pilot-calls", type=int, default=3)
    run.add_argument("--batch-calls", type=int, default=3)
    run.add_argument("--comparison", action="store_true")
    run.add_argument("--quota-limit-pp", type=float)
    run.add_argument("--quota-reserve-pp", type=float, default=0)
    run.add_argument("--resume-consumed", type=int)
    run.add_argument("--stage", choices=execution.STAGES)
    run.add_argument("--outcome")
    run.add_argument("--evidence-id")
    run.add_argument("--paired", action="store_true")
    run.add_argument("--scored", action="store_true")
    run.add_argument("--blocker", choices=("protocol", "interface", "quality", "runtime", "budget"))
    for field in ("engineering", "effect"):
        run.add_argument("--" + field, choices=("pending", "passed", "failed", "not_required"))
    run.add_argument("--review", choices=("pending", "passed", "failed", "not_required", "self_passed"))
    run.add_argument("--json", action="store_true")

    grant = sub.add_parser("grant", help="Declare an explicitly user-authorized bounded route exception")
    grant.add_argument("--run-id", required=True)
    grant.add_argument("--grant-id", required=True)
    grant.add_argument("--phase", required=True, choices=sorted(execution.PHASES))
    grant.add_argument("--category", required=True, choices=sorted(execution.CATEGORIES))
    grant.add_argument("--count", type=int, default=1)
    grant.add_argument("--expires-in", type=int, default=600)
    grant.add_argument("--user-authorized", action="store_true")

    model_parser = sub.add_parser("model", help="Execute one bounded data-plane model turn from stdin")
    model_parser.add_argument("action", choices=("exec",))
    for field in ("run-id", "request-id", "category"):
        model_parser.add_argument("--" + field, required=True)
    model_parser.add_argument("--grant-id")
    model_parser.add_argument("--followup-id")
    model_parser.add_argument("--timeout", type=float, default=120)

    call = sub.add_parser("_call", help=argparse.SUPPRESS)
    call.add_argument("action", choices=("reserve", "complete"))
    call.add_argument("--run-id", required=True)
    call.add_argument("--request-id", required=True)
    call.add_argument("--category")
    call.add_argument("--grant-id")
    call.add_argument("--followup-id")
    call.add_argument("--outcome", choices=sorted(execution.OUTCOMES))
    call.add_argument("--session-id")

    identity = sub.add_parser("release-check", help="Check project-local Git author/committer identity")
    identity.add_argument("--json", action="store_true")

    hidden = sub.add_parser("_record", help=argparse.SUPPRESS)
    hidden.add_argument("--event", required=True)
    hidden.add_argument("--run-id")
    hidden.add_argument("--surface", default="skill")
    hidden.add_argument("--project")
    hidden.add_argument("--task-level")
    hidden.add_argument("--quota-band")
    hidden.add_argument("--primary-used-percent", type=float)
    hidden.add_argument("--secondary-used-percent", type=float)
    hidden.add_argument("--primary-delta-observed", type=float)
    hidden.add_argument("--secondary-delta-observed", type=float)
    hidden.add_argument("--root-model")
    hidden.add_argument("--root-effort")
    hidden.add_argument("--subagent-count", type=int)
    hidden.add_argument("--outcome")
    hidden.add_argument("--elapsed-seconds", type=float)
    hidden.add_argument("--error-category")

    delegate = sub.add_parser("_delegate", help=argparse.SUPPRESS)
    delegate.add_argument("action", choices=("dispatch", "complete"))
    delegate.add_argument("--run-id", required=True)
    delegate.add_argument("--task-level", choices=tuple(level.value for level in TaskLevel))
    delegate.add_argument("--request-id")
    delegate.add_argument("--grant-id")
    delegate.add_argument("--followup-id")
    delegate.add_argument("--recovery-evidence-id")
    delegate.add_argument("--candidate-id")
    delegate.add_argument("--no-candidate", action="store_true")
    delegate.add_argument("--session-id")
    delegate.add_argument("--role")
    delegate.add_argument("--phase")
    delegate.add_argument("--ordinal", type=int)
    delegate.add_argument("--outcome")
    delegate.add_argument("--override", action="store_true")
    delegate.add_argument("--astra-unavailable", action="store_true")
    delegate.add_argument("--profile", choices=tuple(profile.value for profile in Profile))
    delegate.add_argument("--read-only", action="store_true")
    return parser


def _print_result(result: dict[str, Any]) -> None:
    for action in result.get("actions", []):
        print(action)
    for warning in result.get("warnings", []):
        print(f"warning: {warning}", file=sys.stderr)
    if result.get("dry_run"):
        print("Dry run: no changes made.")
    elif result.get("changed"):
        print("Done.")


def _config_value(change: dict[str, Any], key: str) -> str:
    if key == "previous_value" and not change["previous_present"]:
        return "<unset>"
    return json.dumps(change[key])


def _print_install_plan(result: dict[str, Any]) -> None:
    print("Installation plan:")
    for action in result.get("actions", []):
        print(f"  {action}")
    changes = result.get("config_changes", [])
    if changes:
        print(f"Managed settings in {result['config_path']}:")
        for change in changes:
            previous = _config_value(change, "previous_value")
            installed = _config_value(change, "installed_value")
            suffix = " (unchanged)" if previous == installed else ""
            print(f"  {change['path']}: {previous} -> {installed}{suffix}")
    print(f"Configuration backup directory: {result['config_backup_dir']}")
    for warning in result.get("warnings", []):
        print(f"warning: {warning}", file=sys.stderr)


def _confirm_install() -> bool:
    if not sys.stdin.isatty():
        print("error: refusing non-interactive installation without --yes", file=sys.stderr)
        return False
    try:
        return builtins.input("Proceed with this installation? [y/N] ").strip().lower() in {"y", "yes"}
    except EOFError:
        return False


def _offer_default_model(*, explicit: bool, interactive: bool) -> int:
    if not explicit and not interactive:
        print("Kept the default model. To use the recommended default, run: codex-copilot install --yes --set-default-model")
        return 0
    try:
        plan = configure_default_model()
        if plan["status"] != "available":
            return _report_default_model(plan, required=explicit)
        question = (f"Switch the default for new chats to this installation's recommendation, "
                    f"{plan['model']} with {plan['effort']} reasoning?")
        print(f"Recommendation for routine development ({plan['profile']} profile, {plan['band']} quota band).")
        if not explicit:
            try:
                accepted = builtins.input(question + " [y/N] ").strip().lower() in {"y", "yes"}
            except (EOFError, KeyboardInterrupt):
                accepted = False
            if not accepted:
                print("Kept the default model.")
                return 0
        result = configure_default_model(expected_plan_token=plan["plan_token"])
    except (InstallError, OSError, ValueError) as exc:
        print(f"error: Could not finish the optional model step: {exc}", file=sys.stderr)
        return 1
    return _report_default_model(result, required=True)


def _report_default_model(result: dict[str, Any], *, required: bool) -> int:
    if result["status"] == "changed":
        print(f"{result['model']} will be the default for new chats after restarting Codex Desktop.")
    elif result["status"] == "current":
        print(f"{result['model']} is already the default for new chats.")
    else:
        message = ("The current route is paused. Kept the default model." if result["status"] == "paused"
                   else DEFAULT_MODEL_UNAVAILABLE)
        print(f"warning: {message}", file=sys.stderr)
        return int(required)
    return 0


def _format_reset(timestamp: int | None) -> str:
    if timestamp is None:
        return "unknown"
    try:
        return datetime.fromtimestamp(timestamp).astimezone().isoformat(timespec="minutes")
    except (OverflowError, OSError, ValueError):
        return "unknown"


def _advice(args: argparse.Namespace, snapshot: QuotaSnapshot) -> dict[str, Any]:
    profile = active_profile()
    verified = bool(snapshot.source == "app-server" and snapshot.verified_shape() and not snapshot.error)
    capability = "not_checked"
    if args.task_shape in {"multi-stage", "iteration"} and args.ready and verified and snapshot.band == "green":
        available = model_policy.catalog()
        if available is None:
            capability = "catalog_unavailable"
        elif (model_policy.ASTRA, "persistent") not in available:
            capability = "persistent_unlisted"
        elif not args.task_level:
            capability = "task_level_unverified"
        else:
            level = TaskLevel(args.task_level)
            roles = [delegation.final_role(level, profile), "copilot_terra_worker"]
            if level != TaskLevel.L1:
                roles.append("copilot_planner")
            try:
                require_dispatch_config()
                specs = [delegation.dispatch_spec(role, profile) for role in roles]
                capability = ("listed" if all((spec.model, spec.effort) in available for spec in specs)
                              else "required_role_unlisted")
            except (OSError, ValueError):
                capability = "installed_policy_unverified"
    restriction = (snapshot.restriction or snapshot.permission) if snapshot.blocked else None
    if not restriction and args.task_level == "L3" and snapshot.band != "green":
        restriction = "heavy_requires_green"
    if not restriction and args.task_level == "L2" and snapshot.band == "red":
        restriction = "complex_route_paused"
    mode, reason = mode_advice(band=snapshot.band, restriction=restriction, verified=verified,
                               shape=args.task_shape, ready=args.ready, capability=capability,
                               desktop_available=args.desktop_persistent_available)
    return dict(mode=mode, reason=reason, profile=profile.value, capability=capability,
                desktop_access_reported=args.desktop_persistent_available, current_mode="unverified",
                verified_windows=verified, advisory_only=True)


def _status_text(snapshot: QuotaSnapshot) -> str:
    lines = [f"Quota band: {snapshot.band}"]
    if snapshot.blocked:
        lines.append(f"Ordinary usage paused: {snapshot.restriction or snapshot.permission}")
    lines.append(f"Quota source: {snapshot.source}")
    if snapshot.effective_remaining_percent is not None:
        lines.append(f"Effective remaining: {snapshot.effective_remaining_percent:g}%")
    for label, window in (("Primary", snapshot.primary), ("Secondary", snapshot.secondary)):
        if window:
            lines.append(
                f"{label}: {window.remaining_percent:g}% remaining; resets {_format_reset(window.resets_at)}"
            )
    if snapshot.plan_type:
        lines.append(f"Plan: {snapshot.plan_type}")
    if snapshot.reset_credits_available:
        lines.append(f"Available reset credits: {snapshot.reset_credits_available} (never redeemed automatically)")
    if snapshot.error:
        label = "Quota unavailable" if snapshot.source == "unavailable" else "Quota warning"
        lines.append(f"{label}: {snapshot.error}")
        if snapshot.error_category:
            lines.append(f"Error category: {snapshot.error_category}; retryable: {snapshot.retryable}")
    return "\n".join(lines)


def _version_tuple(text: str) -> tuple[int, ...] | None:
    match = re.search(r"\b(\d+)\.(\d+)\.(\d+)(?:[-+.][\w.-]+)?", text)
    return tuple(map(int, match.groups())) if match else None


def doctor(*, skip_quota: bool = False) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str, severity: str = "ok") -> None:
        checks.append({"name": name, "ok": ok, "detail": detail, "severity": severity})

    add("platform", os.name in {"nt", "posix"}, sys.platform)
    add("python", sys.version_info >= (3, 11), sys.version.split()[0])

    codex = shutil.which("codex")
    resolution = None
    if not codex:
        add("codex", False, "codex executable not found")
    else:
        try:
            resolution = codex_resolution()
            completed = run_codex(["--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
            version_text = (completed.stdout or completed.stderr).strip()
            version = _version_tuple(version_text)
            add("codex", completed.returncode == 0 and bool(version and version >= (0, 147, 0)), version_text)
            login = run_codex(["login", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            logged_in = login.returncode == 0 and "ChatGPT" in (login.stdout or login.stderr)
            add("chatgpt_login", logged_in, "ChatGPT login detected" if logged_in else "ChatGPT login not detected")
        except (OSError, subprocess.SubprocessError) as exc:
            add("codex", False, "Codex executable resolution or runtime check failed; inspect codex_runtime")

    config_path = codex_home() / "config.toml"
    try:
        config = parse_toml(config_path.read_text(encoding="utf-8") if config_path.exists() else "")
        add("config", True, str(config_path))
    except (OSError, ValueError) as exc:
        add("config", False, "Codex configuration is unreadable or invalid")
        config = {}

    try:
        manifest = load_manifest()
    except (OSError, ValueError, InstallError) as exc:
        manifest = None
        add("manifest_read", False, str(exc))
    add("manifest", manifest is not None, str(manifest and manifest.get("version") or "not installed"))
    if manifest:
        mismatches = []
        artifact_checks = []
        for artifact in manifest.get("artifacts", []):
            try:
                matches = artifact_matches(artifact)
            except OSError:
                matches = False
            target = Path(artifact["target"])
            artifact_checks.append({"target": str(target), "kind": artifact["kind"],
                                    "status": "match" if matches else "missing" if not target.exists() else "modified_or_unreadable"})
            if not matches:
                mismatches.append(str(artifact["target"]))
        missing_records = expected_artifact_targets(manifest["mode"]) - {a["target"] for a in manifest["artifacts"]}
        for target in sorted(missing_records):
            mismatches.append(target)
            artifact_checks.append({"target": target, "kind": "required_artifact", "status": "missing_record"})
        add(
            "installation_integrity",
            not mismatches,
            "all recorded links/copies match" if not mismatches else f"mismatch: {', '.join(mismatches)}",
        )
        checks[-1]["artifacts"] = artifact_checks
    skill = skills_home() / "codex-copilot" / "SKILL.md"
    settings = config_checks(config)
    if manifest:
        settings_ok = not any(item["blocking"] for item in settings)
        blocked_keys = [item["key"] for item in settings if item["blocking"]]
        add("managed_config", settings_ok, "required settings match" if settings_ok else
            "required settings differ: " + ", ".join(blocked_keys) +
            "; preview repair from a reviewed source checkout with install --dry-run; "
            "install only when authorized and verify the repair with doctor --skip-quota --json")
    add("skill", skill.exists(), str(skill))
    symlinked_agents = []
    for name in AGENT_FILES:
        target = codex_home() / "agents" / name
        if target.is_symlink():
            symlinked_agents.append(str(target))
            detail = f"{target} (symlink)"
        elif target.exists():
            detail = f"{target} (regular file)"
        else:
            detail = str(target)
        add(name, target.exists(), detail)
    warnings = []
    if symlinked_agents:
        warnings.append(
            f"{SYMLINK_RISK_WARNING}. Detected: {', '.join(symlinked_agents)}"
        )
    executable = bin_dir() / ("codex-copilot.cmd" if os.name == "nt" else "codex-copilot")
    add("launcher", executable.exists(), str(executable))
    if os.name == "nt":
        add("launcher_python_entry", (bin_dir() / "codex-copilot.py").is_file(), str(bin_dir() / "codex-copilot.py"))
    path_entries = {normalize(item) for item in os.environ.get("PATH", "").split(os.pathsep) if item}
    in_path = normalize(str(bin_dir())) in path_entries
    add("path", in_path, f"{bin_dir()} in current process PATH" if in_path else f"{bin_dir()} is absent from current PATH; use the absolute launcher path. This does not diagnose quota access.", severity="ok" if in_path else "warning")
    registrations = {name: [p for p in skill_locations(name) if (p / "SKILL.md").is_file()]
                     for name in SKILL_NAMES}
    duplicates = [name for name, paths in registrations.items() if len(paths) > 1]
    missing_skills = [name for name in SKILL_NAMES if not (skills_home() / name / "SKILL.md").is_file()]
    add("skill_registration", not duplicates and not (manifest and missing_skills),
        "duplicate Skill registrations detected: " + ", ".join(duplicates) if duplicates else
        "Missing managed Skills: " + ", ".join(missing_skills) if manifest and missing_skills else
        "No duplicate Skill registrations")
    checks[-1]["registered"] = [name for name, paths in registrations.items() if paths]
    quota = (unknown_snapshot("Live quota check skipped. Run 'codex-copilot status --refresh --json' separately.")
             if skip_quota else get_quota(refresh=True))
    profile = active_profile()
    add("profile", True, profile.value)
    available = model_policy.catalog() if resolution else None
    roles = {role: {"model": pin[0], "effort": pin[1],
                    "listed": pin in available if available is not None else None}
             for role, pin in model_policy.ROLE_CONFIGURATION.items()}
    for role, entry in roles.items():
        try:
            # Inspect every installed role, including the optional Premium one.
            # This does not change the active profile or authorize dispatch.
            delegation.dispatch_spec(role, Profile.PREMIUM)
        except DelegationDenied:
            entry["installed_match"] = False
        else:
            entry["installed_match"] = True
    drift = [role for role, entry in roles.items() if not entry["installed_match"]]
    add("role_policy", not drift,
        "Installed roles need inspection or upgrade: " + ", ".join(drift) if drift else
        "Installed roles match the current policy. Verify loaded Desktop roles separately",
        severity="warning" if drift else "ok")
    missing = [role for role, entry in roles.items() if not entry["listed"]]
    add("model_catalog", not missing,
        "PATH CLI catalog unavailable. Check codex debug models" if available is None else
        "PATH CLI missing required model or effort for: " + ", ".join(missing) if missing else
        "PATH CLI lists all managed role pins. Verify Desktop roles separately",
        severity="warning" if missing else "ok")
    astra_agent = codex_home() / "agents" / "copilot-astra-final-reviewer.toml"
    add(
        "astra_profile",
        astra_agent.exists(),
        "configuration installed; verify loaded Desktop role and account access separately"
        if astra_agent.exists() else "premium profile unavailable: Astra agent is not installed",
        severity="ok" if astra_agent.exists() else "warning",
    )
    quota_detail = quota.error or _status_text(quota).splitlines()[0]
    if skip_quota:
        add("quota", True, quota_detail)
    elif quota.band == QuotaBand.UNKNOWN.value:
        warnings.append(f"Quota check unavailable: {quota_detail}")
        add("quota", True, quota_detail, severity="warning")
    elif quota.error:
        warnings.append(f"Quota warning: {quota_detail}")
        add("quota", True, quota_detail, severity="warning")
    else:
        add("quota", True, quota_detail)
    if manifest and not skill.exists():
        warnings.append(
            "Codex-Copilot installation residue detected: the Skill is missing, but managed settings may remain. "
            "Run 'codex-copilot uninstall' to remove managed artifacts and restore eligible settings."
        )
    installation_names = {"manifest", "installation_integrity", "managed_config", "skill", "launcher", "launcher_python_entry", "skill_registration", *AGENT_FILES}
    complete = bool(manifest) and manifest.get("status") != "uninstall-residue" and all(c["ok"] for c in checks if c["name"] in installation_names)
    residue = bool(manifest) or any((codex_home() / "agents" / name).exists() for name in AGENT_FILES) or executable.exists() or any(not c["ok"] for c in checks if c["name"] == "manifest_read")
    state = "complete" if complete else "incomplete" if residue else "skill-only"
    runtime_ok = all(c["ok"] for c in checks if c["name"] in {"python", "codex", "chatgpt_login", "config"})
    quota_status = quota.to_dict()["quota_status"]
    return {"ok": all(c["ok"] or c.get("severity") == "warning" for c in checks), "installation_state": state,
            "implicit_invocation": (manifest or {}).get("implicit_invocation", "unknown"),
            "checks": checks, "warnings": warnings, "config_checks": settings,
            "codex_runtime": resolution, "runtime_available": runtime_ok,
            "model_catalog": {"source": "PATH", "available": available is not None, "roles": roles},
            "quota_status": quota_status}


def _human_doctor(result: dict[str, Any]) -> None:
    for check in result["checks"]:
        marker = "WARNING" if check.get("severity") == "warning" else "OK" if check["ok"] else "FAIL"
        print(f"[{marker}] {check['name']}: {check['detail']}")
    for item in result.get("config_checks", []):
        if item["blocking"] or (item["impact"] == "preference" and not item["missing"]):
            print(f"[{item['impact']}] {item['key']}: expected={json.dumps(item['expected'])}, "
                  f"actual={json.dumps(item['actual'])}, missing={item['missing']}, blocking={item['blocking']}")
    for warning in result.get("warnings", []):
        print(f"warning: {warning}", file=sys.stderr)


def _human_trace(result: dict[str, Any]) -> None:
    if not result["found"]:
        print(result["message"])
        return
    print(f"Run: {result['run_id']}")
    print(
        "Policy: "
        f"{result['task_level']}; profile {result.get('profile', 'balanced')}; effective quota band {result['effective_quota_band']}; "
        f"{result['dispatched']} dispatched; {result['compliance']}"
    )
    print("Configuration: declared (not backend billing telemetry)")
    for agent in result["agents"]:
        suffix = "; USER-APPROVED OVERRIDE" if agent["override"] else ""
        print(
            f"#{agent['ordinal']} {agent['role']} | {agent['model']} {agent['effort']} | "
            f"{agent['phase']} | {agent['status']}{suffix}"
        )


def _launch(args: argparse.Namespace) -> int:
    require_dispatch_config()
    snapshot = get_quota(refresh=True)
    if snapshot.blocked:
        print("Launch paused: ordinary usage is restricted or unverified.", file=sys.stderr)
        return 2
    level = launch_level(args.level)
    profile = Profile(args.profile) if args.profile else active_profile()
    if profile is Profile.PREMIUM and not (codex_home() / "agents" / "copilot-astra-final-reviewer.toml").exists():
        print("Premium profile unavailable: install the Astra reviewer or switch to balanced.", file=sys.stderr)
        return 2
    route = route_for(QuotaBand(snapshot.band), level, profile)
    if route.pause and not args.override_quota:
        print(_status_text(snapshot), file=sys.stderr)
        print(f"Launch paused: {route.reason}", file=sys.stderr)
        print("Re-run after reset, or pass --override-quota to make the exception explicit.", file=sys.stderr)
        return 2
    model = route.root_model
    effort = route.root_effort
    if route.pause and args.override_quota and level.value in {"L2", "L3"}:
        model, effort = model_policy.SOL, "medium"
    required = [delegation.DispatchSpec("root", model, effort)]
    if model == model_policy.ASTRA:
        required.append(delegation.dispatch_spec("copilot_astra_final_reviewer", profile))
    delegation.require_catalog(*required)
    if args.profile and not args.dry_run:
        set_profile(profile)
    extra = list(args.codex_args)
    if extra and extra[0] == "--":
        extra = extra[1:]
    command = ["codex", "--model", model, "-c", f'model_reasoning_effort="{effort}"', *extra]
    record(
        {
            "event": "launch",
            "surface": "cli",
            "project_hash": project_hash(os.getcwd()),
            "task_level": level.value,
            "quota_band": snapshot.band,
            "primary_used_percent": snapshot.primary.used_percent if snapshot.primary else None,
            "secondary_used_percent": snapshot.secondary.used_percent if snapshot.secondary else None,
            "root_model": model,
            "root_effort": effort,
            "profile": profile.value,
            "subagent_count": 0,
            "outcome": "planned",
        }
    )
    if args.dry_run:
        print(json.dumps({"command": command, "quota": snapshot.to_dict(), "route": route.to_dict()}, indent=2))
        return 0
    resolved = codex_command(command[1:])
    if os.name == "nt":
        return subprocess.run(resolved).returncode
    os.execvp(resolved[0], resolved)
    return 127


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "default-model":
            result = configure_default_model(expected_plan_token=args.apply_plan)
            if args.json:
                print(json.dumps(result, indent=2))
            elif result["status"] == "available":
                print(f"Recommended for new Desktop chats: {result['model']} with {result['effort']} reasoning.")
                print("Preview only. Use --json to obtain a plan token for an explicitly confirmed change.")
            else:
                return _report_default_model(result, required=args.apply_plan is not None)
            return int(args.apply_plan is not None and result["status"] not in {"changed", "current"})
        if args.command == "install":
            mode = args.mode
            if mode is None and args.set_default_model:
                current = load_manifest()
                mode = current["mode"] if current else None
            mode = mode or "copy"
            preview = install(mode=mode, dry_run=True, add_to_path=args.add_to_path, implicit_invocation=args.implicit_invocation)
            _print_install_plan(preview)
            if args.set_default_model:
                print("Requested after installation: set the recommended model as the new-chat default when available.")
            if args.dry_run:
                print("Dry run: no changes made.")
                return 0
            if not preview.get("needs_confirmation"):
                return _offer_default_model(explicit=True, interactive=False) if args.set_default_model else 0
            if not args.yes and not _confirm_install():
                print("Installation cancelled. No changes made.", file=sys.stderr)
                return 2
            result = install(mode=mode, expected_plan_token=preview["plan_token"], add_to_path=args.add_to_path, implicit_invocation=args.implicit_invocation)
            _print_result({**result, "warnings": [w for w in result["warnings"] if w not in preview["warnings"]]})
            if args.set_default_model or result.get("offer_default_model"):
                return _offer_default_model(explicit=args.set_default_model, interactive=not args.yes and sys.stdin.isatty())
            return 0
        if args.command == "uninstall":
            _print_result(uninstall(dry_run=args.dry_run))
            return 0
        if args.command == "status":
            if not args.task_shape and (args.ready or args.desktop_persistent_available or args.task_level):
                raise ValueError("Select a task shape for mode advice")
            snapshot = get_quota(refresh=args.refresh)
            advice = _advice(args, snapshot) if args.task_shape else None
            if args.json:
                result = dict(snapshot.to_dict(), measurement_enabled=measurement_enabled())
                if advice:
                    result["advice"] = advice
                print(json.dumps(result, indent=2))
            else:
                print(_status_text(snapshot))
                if advice:
                    print(f"Mode advice: {advice['mode']} ({advice['reason']})")
                    print(f"Local preference: {advice['profile']} | Capability: {advice['capability']}")
                    print("Desktop mode unverified. No selection, permission or budget changed.")
                print(f"Measurement: {'on' if measurement_enabled() else 'off'}")
            return 0 if snapshot.band != QuotaBand.UNKNOWN.value else 1
        if args.command == "profile":
            if args.action == "set":
                if not args.profile:
                    raise ValueError("profile set requires conservative, balanced, or premium")
                set_profile(Profile(args.profile))
            if args.action == "list":
                print("conservative\nbalanced\npremium")
            else:
                print(active_profile().value)
            return 0
        if args.command == "doctor":
            result = doctor(skip_quota=args.skip_quota)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                _human_doctor(result)
            return 0 if result["ok"] else 1
        if args.command == "launch":
            return _launch(args)
        if args.command == "metrics":
            result = summarize(args.days)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(f"Records ({args.days} days): {result['records']}")
                print(f"Tasks: {result['tasks']} · complete samples: {result['complete_samples']} · legacy/incomplete: {result['legacy_incomplete']}")
                print(f"Subagent dispatches: {result['subagent_dispatches']}")
                for route, count in sorted(result["routes"].items()):
                    print(f"  {route}: {count}")
                if result["planned_launches"]:
                    print(f"Planned launches: {result['planned_launches']}")
                    for route, count in sorted(result["planned_routes"].items()):
                        print(f"  {route}: {count}")
                print(result["note"])
            return 0
        if args.command == "trace":
            result = trace(args.run)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                _human_trace(result)
            return 0 if result["found"] else 1
        if args.command == "measure":
            if args.action in {"on", "off"}:
                set_measurement_enabled(args.action == "on")
                result = {"measurement_enabled": measurement_enabled()}
            elif args.action == "status":
                result = {"measurement_enabled": measurement_enabled()}
            elif args.action == "begin":
                if not all((args.run_id, args.variant, args.task_level, args.task_kind, args.root_model)):
                    raise ValueError("measure begin requires run ID, variant, task level, task kind, and root model")
                result = begin_measurement(
                    run_id=args.run_id, variant=args.variant, task_level=args.task_level,
                    task_kind=args.task_kind, root_model=args.root_model,
                    project=args.project or os.getcwd(), if_enabled=args.if_enabled,
                    primary_used=args.primary_used, secondary_used=args.secondary_used,
                    primary_reset=args.primary_reset, secondary_reset=args.secondary_reset,
                )
            elif args.action == "end":
                if not args.run_id or not args.outcome:
                    raise ValueError("measure end requires run ID and outcome")
                result = end_measurement(
                    run_id=args.run_id, outcome=args.outcome, variant=args.variant,
                    primary_used=args.primary_used, secondary_used=args.secondary_used,
                    primary_reset=args.primary_reset, secondary_reset=args.secondary_reset,
                )
            else:
                if not args.skill_run or not args.baseline_run:
                    raise ValueError("measure compare requires skill and baseline run IDs")
                result = compare_measurements(args.skill_run, args.baseline_run)
            print(json.dumps(result, indent=2) if args.json else json.dumps(result, ensure_ascii=False))
            return 0
        if args.command == "_record":
            event = {
                "event": args.event,
                "run_id": args.run_id,
                "surface": args.surface,
                "project_hash": project_hash(args.project),
                "task_level": args.task_level,
                "quota_band": args.quota_band,
                "primary_used_percent": args.primary_used_percent,
                "secondary_used_percent": args.secondary_used_percent,
                "primary_delta_observed": args.primary_delta_observed,
                "secondary_delta_observed": args.secondary_delta_observed,
                "root_model": args.root_model,
                "root_effort": args.root_effort,
                "subagent_count": args.subagent_count,
                "outcome": args.outcome,
                "elapsed_seconds": args.elapsed_seconds,
                "error_category": args.error_category,
            }
            record(event)
            return 0
        if args.command == "_resume-hook":
            from .resume_hook import evaluate
            print(json.dumps(evaluate(args.run_id, json.load(sys.stdin),
                                      fallback_command=args.fallback_command,
                                      fallback_acceptance=args.fallback_acceptance,
                                      fallback_cwd=args.fallback_cwd)))
            return 0
        if args.command == "run":
            if args.action != "begin" and (args.review_rework is not None or args.engineering_rework
                                           or args.pre_review_recovery or args.light_review_rework):
                raise execution.ExecutionDenied("Choose recovery options only when beginning a run")
            if args.action == "begin":
                result = execution.begin(run_id=args.run_id, normal_calls=args.normal_calls,
                    worst_calls=args.worst_calls, call_limit=args.call_limit, reserve_calls=args.reserve_calls,
                    comparison=args.comparison, quota_limit_pp=args.quota_limit_pp,
                    quota_reserve_pp=args.quota_reserve_pp, resume_consumed=args.resume_consumed,
                    smoke_calls=args.smoke_calls, pilot_calls=args.pilot_calls, batch_calls=args.batch_calls,
                    task_level=args.task_level, profile=args.profile, workflow=args.workflow,
                    self_review=args.self_review, review_rework=args.review_rework,
                    engineering_rework=args.engineering_rework, pre_review_recovery=args.pre_review_recovery,
                    light_review_rework=args.light_review_rework)
                if args.quota_limit_pp is not None:
                    print("Optional local account allowance observation guard enabled; percentages are not exact task costs.", file=sys.stderr)
            elif args.action == "status":
                result = execution.status(args.run_id)
            elif args.action == "checkpoint":
                result = execution.checkpoint(run_id=args.run_id, stage=args.stage, outcome=args.outcome,
                    evidence_id=args.evidence_id, paired=args.paired, scored=args.scored,
                    blocker=args.blocker, engineering=args.engineering, effect=args.effect, review=args.review)
            elif args.action == "accept-plan":
                result = execution.accept_plan(args.run_id, args.evidence_id)
            elif args.action == "authorize-write":
                result = delegation.authorize_write(args.run_id, astra_unavailable=args.astra_unavailable)
            elif args.action == "reclassify":
                result = execution.reclassify(args.run_id, args.task_level, args.workflow)
            elif args.action == "verify":
                result = execution.verify_desktop(args.run_id, engineering=args.engineering,
                                                  review=args.review, evidence_id=args.evidence_id)
            else:
                result = execution.close(run_id=args.run_id, outcome=args.outcome)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "grant":
            print(json.dumps(execution.grant(run_id=args.run_id, grant_id=args.grant_id,
                phase=args.phase, category=args.category, count=args.count, expires_in=args.expires_in,
                user_authorized=args.user_authorized), indent=2))
            return 0
        if args.command == "model":
            result = model.execute(run_id=args.run_id, request_id=args.request_id, category=args.category,
                prompt=sys.stdin.read(4 * 1024 * 1024 + 1), output=sys.stdout,
                grant_id=args.grant_id, followup_id=args.followup_id, timeout=args.timeout)
            print(json.dumps(result), file=sys.stderr)
            return 0 if result.get("outcome") == "success" else 1
        if args.command == "_call":
            if args.action == "reserve":
                result = model.reserve(run_id=args.run_id, request_id=args.request_id, category=args.category,
                                       grant_id=args.grant_id, followup_id=args.followup_id)
            else:
                result = execution.complete(run_id=args.run_id, request_id=args.request_id,
                                            outcome=args.outcome, session_id=args.session_id)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "release-check":
            result = check_release_identity()
            print(json.dumps(result, indent=2))
            return 0 if result["ready"] else 1
        if args.command == "_delegate":
            if args.no_candidate and args.action != "complete":
                raise DelegationDenied("--no-candidate belongs to a failure receipt")
            if args.action != "dispatch" and (args.recovery_evidence_id is not None or args.candidate_id is not None):
                raise DelegationDenied("Supply candidate or recovery evidence at dispatch")
            if args.action == "dispatch":
                if not args.task_level or not args.role or not args.phase or not args.request_id:
                    raise DelegationDenied("dispatch requires --task-level, --role, --phase and --request-id")
                event = dispatch_delegation(
                    run_id=args.run_id,
                    level=TaskLevel(args.task_level),
                    role=args.role,
                    phase=args.phase,
                    override=args.override,
                    astra_unavailable=args.astra_unavailable,
                    profile=Profile(args.profile) if args.profile else None,
                    read_only=args.read_only, request_id=args.request_id,
                    grant_id=args.grant_id, followup_id=args.followup_id,
                    recovery_evidence_id=args.recovery_evidence_id, candidate_id=args.candidate_id,
                )
            else:
                if args.ordinal is None or not args.outcome:
                    raise DelegationDenied("complete requires --ordinal and --outcome")
                event = complete_delegation(run_id=args.run_id, ordinal=args.ordinal, outcome=args.outcome,
                                            session_id=args.session_id, no_candidate=args.no_candidate)
            print(json.dumps(event, indent=2))
            return 0
    except (InstallError, DelegationDenied, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 1
