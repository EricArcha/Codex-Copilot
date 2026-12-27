from __future__ import annotations

import argparse
import builtins
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from . import VERSION, model_policy
from .config_edit import parse_toml
from .config_policy import config_checks
from .installer import (
    AGENT_FILES,
    SYMLINK_RISK_WARNING,
    InstallError,
    artifact_matches,
    expected_artifact_targets,
    install,
    launcher_ready,
    load_manifest,
    uninstall,
)
from .paths import SKILL_NAMES, bin_dir, codex_home, skill_locations, skills_home
from .process import codex_resolution, run_codex
from .user_path import normalize
from .quota import QuotaSnapshot, get_quota, unknown_snapshot
from .routing import QuotaBand, band_label, plan_class, review_roles
from .settings import REVIEW_MODELS, active_review_model, set_review_model


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codex-copilot", description="Quota-aware Codex orchestration")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    install_parser = sub.add_parser("install", help="Install the skill, agents, CLI, and managed config")
    install_parser.add_argument("--mode", choices=("symlink", "copy"),
                                help="Installation mode (default: copy)")
    install_parser.add_argument("--dry-run", action="store_true")
    install_parser.add_argument("--yes", action="store_true", help="Confirm the displayed installation plan")
    install_parser.add_argument("--add-to-path", action="store_true", help="Opt in to managed Windows user PATH changes")
    install_parser.add_argument("--implicit-invocation", choices=("on", "off"), help="Allow automatic skill invocation (new copy installs: on; preserves the installed choice)")

    uninstall_parser = sub.add_parser("uninstall", help="Remove managed installation artifacts")
    uninstall_parser.add_argument("--dry-run", action="store_true")

    doctor_parser = sub.add_parser("doctor", help="Check installation and quota integration")
    doctor_parser.add_argument("--json", action="store_true")
    doctor_parser.add_argument("--share", action="store_true", help="Output a minimal, shareable diagnostic")
    doctor_parser.add_argument("--skip-quota", action="store_true", help="Check installation without starting the quota reader")

    status_parser = sub.add_parser("status", help="Read current ChatGPT rate-limit windows")
    status_parser.add_argument("--json", action="store_true")
    status_parser.add_argument("--refresh", action="store_true")

    set_parser = sub.add_parser("set", help="Set Codex-Copilot preferences")
    set_sub = set_parser.add_subparsers(dest="setting", required=True)
    review_parser = set_sub.add_parser("review-model", help="Show or select the review model: auto, sol, or astra")
    review_parser.add_argument("value", nargs="?", choices=REVIEW_MODELS)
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


def _format_reset(timestamp: int | None) -> str:
    if timestamp is None:
        return "unknown"
    try:
        return datetime.fromtimestamp(timestamp).astimezone().isoformat(timespec="minutes")
    except (OverflowError, OSError, ValueError):
        return "unknown"


_BAND_WORDS = {"enough": "够", "tight": "紧", "stop": "停", "unknown": "未知"}


def _status_text(snapshot: QuotaSnapshot) -> str:
    label = band_label(snapshot.band)
    lines = [f"Quota band: {snapshot.band} ({_BAND_WORDS.get(label, '未知')})"]
    if snapshot.blocked:
        lines.append(f"Ordinary usage paused: {snapshot.restriction or snapshot.permission}")
    elif label == "stop":
        lines.append("Low allowance: check task consent under Skill §2 (critical needs separate approval).")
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
    add("launcher", launcher_ready(executable), str(executable))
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
    available = model_policy.catalog() if resolution else None
    roles = {role: {"model": pin[0], "effort": pin[1],
                    "listed": pin in available if available is not None else None}
             for role, pin in model_policy.ROLE_CONFIGURATION.items()}
    missing = [role for role, entry in roles.items() if not entry["listed"]]
    add("model_catalog", not missing,
        "PATH CLI catalog unavailable. Check codex debug models" if available is None else
        "PATH CLI missing required model or effort for: " + ", ".join(missing) if missing else
        "PATH CLI lists all managed role pins. Verify Desktop roles separately",
        severity="warning" if missing else "ok")
    review_model = active_review_model(quota.scope)
    classification = plan_class(quota.plan_type)
    astra_agents = ("copilot-astra-reviewer.toml", "copilot-astra-final-reviewer.toml")
    astra_missing = [name for name in astra_agents if not (codex_home() / "agents" / name).exists()]
    astra_needed = review_model == "astra" or (review_model == "auto" and classification == "full_astra")
    if not astra_needed:
        review_detail = f"review model {review_model}; plan class {classification}; Astra agents are not selected"
    elif astra_missing:
        review_detail = (f"review model {review_model}; plan class {classification}; "
                         f"missing Astra agents: {', '.join(astra_missing)}")
    else:
        review_detail = f"review model {review_model}; plan class {classification}; Astra agents installed"
    add("review_model", not (astra_needed and astra_missing), review_detail,
        severity="warning" if astra_needed and astra_missing else "ok")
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
    info = manifest or {}
    revision = info.get("source_revision")
    source_state = info.get("source_state", "unknown")
    if source_state not in ("unknown", "modified", "clean"):
        source_state = "unknown"
    intact = bool(manifest and not mismatches and info.get("version") == VERSION)
    verified_copy = bool(intact and info.get("mode") == "copy" and source_state == "clean"
                         and isinstance(revision, str) and re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", revision))
    return {"runtime_version": VERSION, "installed_version": info.get("version"),
            "source_revision": revision if verified_copy else None,
            "source_state": source_state if intact else "unknown", "source_verified": verified_copy,
            "ok": all(c["ok"] or c.get("severity") == "warning" for c in checks), "installation_state": state,
            "implicit_invocation": (manifest or {}).get("implicit_invocation", "unknown"),
            "checks": checks, "warnings": warnings, "config_checks": settings,
            "codex_runtime": resolution, "runtime_available": runtime_ok,
            "model_catalog": {"source": "PATH", "available": available is not None, "roles": roles},
            "quota_status": quota_status}


# Only fixed check names and statuses may leave the machine in share mode.
_SHARE_CHECKS = frozenset({"platform", "python", "codex", "config", "manifest",
                           "installation_integrity", "managed_config", "skill",
                           "launcher", "path", "skill_registration", "model_catalog",
                           "review_model"})


def _share_doctor(result: dict[str, Any]) -> dict[str, Any]:
    state = result.get("installation_state")
    return {"ok": result.get("ok") is True,
            "installation_state": state if state in {"complete", "incomplete", "skill-only"} else "unknown",
            "checks": {c["name"]: ("WARNING" if c.get("severity") == "warning" else
                                    "OK" if c.get("ok") is True else "FAIL")
                       for c in result.get("checks", [])
                       if isinstance(c, dict) and c.get("name") in _SHARE_CHECKS}}


def _human_doctor(result: dict[str, Any]) -> None:
    print(f"Runtime {result['runtime_version']}, installed {result['installed_version'] or 'unknown'}, "
          f"source {result['source_revision'] or result['source_state']}")
    for check in result["checks"]:
        marker = "WARNING" if check.get("severity") == "warning" else "OK" if check["ok"] else "FAIL"
        print(f"[{marker}] {check['name']}: {check['detail']}")
    for item in result.get("config_checks", []):
        if item["blocking"] or (item["impact"] == "preference" and not item["missing"]):
            print(f"[{item['impact']}] {item['key']}: expected={json.dumps(item['expected'])}, "
                  f"actual={json.dumps(item['actual'])}, missing={item['missing']}, blocking={item['blocking']}")
    for warning in result.get("warnings", []):
        print(f"warning: {warning}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "install":
            mode = args.mode or "copy"
            preview = install(mode=mode, dry_run=True, add_to_path=args.add_to_path, implicit_invocation=args.implicit_invocation)
            _print_install_plan(preview)
            if args.dry_run:
                print("Dry run: no changes made.")
                return 0
            if not preview.get("needs_confirmation"):
                return 0
            if not args.yes and not _confirm_install():
                print("Installation cancelled. No changes made.", file=sys.stderr)
                return 2
            result = install(mode=mode, expected_plan_token=preview["plan_token"], add_to_path=args.add_to_path, implicit_invocation=args.implicit_invocation)
            _print_result({**result, "warnings": [w for w in result["warnings"] if w not in preview["warnings"]]})
            return 0
        if args.command == "uninstall":
            _print_result(uninstall(dry_run=args.dry_run))
            return 0
        if args.command == "status":
            snapshot = get_quota(refresh=args.refresh)
            if args.json:
                review_model = active_review_model(snapshot.scope)
                payload = dict(snapshot.to_dict(), band_label=band_label(snapshot.band),
                               plan_class=plan_class(snapshot.plan_type), review_model=review_model,
                               review_roles=review_roles(snapshot.plan_type, review_model))
                print(json.dumps(payload, indent=2))
            else:
                print(_status_text(snapshot))
            capacity_read = (snapshot.source == "app-server" and snapshot.primary is not None
                             and snapshot.permission in {"unknown", "invalid"}
                             and snapshot.restriction in {None, "permission_unavailable"})
            return 0 if capacity_read or snapshot.band != QuotaBand.UNKNOWN.value else 1
        if args.command == "set":
            snapshot = get_quota(refresh=True)
            if not snapshot.scope or not snapshot.comparable or snapshot.observation is None:
                raise ValueError("Cannot confirm the active account. Check sign-in and retry.")
            if args.value is None:
                print(active_review_model(snapshot.scope))
            else:
                set_review_model(args.value, snapshot.scope)
                print(args.value)
            return 0
        if args.command == "doctor":
            if args.share:
                try:
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        result = doctor(skip_quota=args.skip_quota)
                    shared = _share_doctor(result)
                    if args.json:
                        print(json.dumps(shared, indent=2))
                    else:
                        print(f"Installation: {shared['installation_state']}; overall: {'OK' if shared['ok'] else 'FAIL'}")
                        for name, status in shared["checks"].items():
                            print(f"[{status}] {name}")
                    return 0 if result["ok"] else 1
                except KeyboardInterrupt:
                    print("Diagnostic interrupted.", file=sys.stderr)
                    return 130
                except Exception:
                    print("Diagnostic failed.", file=sys.stderr)
                    return 1
            result = doctor(skip_quota=args.skip_quota)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                _human_doctor(result)
            return 0 if result["ok"] else 1
    except (InstallError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 1
