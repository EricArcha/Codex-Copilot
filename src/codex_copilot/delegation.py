from __future__ import annotations

import tomllib
import uuid
from dataclasses import dataclass, replace
from typing import Any

from .metrics import record, records_for_run
from .paths import codex_home
from .profile import active_profile
from .quota import get_quota, unknown_snapshot
from .routing import Profile, QuotaBand, TaskLevel
from .config_policy import require_dispatch_config
from . import execution, model_policy, role_policy
from .role_policy import _allow_role, desktop_role_allowed, final_role


_ROLE_CONFIGURATION = model_policy.ROLE_CONFIGURATION
_KNOWN_ROLES = _ROLE_CONFIGURATION.keys()
_WRITER_ROLES = model_policy.WRITER_ROLES
_PHASES = {"exploration", "planning", "implementation", "final_review"}


@dataclass(frozen=True)
class DispatchSpec:
    role: str
    model: str
    effort: str


class DelegationDenied(execution.ExecutionDenied):
    pass


def _agent_path(role: str):
    return codex_home() / "agents" / f"{role.replace('_', '-')}.toml"


def dispatch_spec(role: str, profile: Profile) -> DispatchSpec:
    if role not in _KNOWN_ROLES:
        raise DelegationDenied(f"Unknown Copilot role: {role}")
    if role == "copilot_astra_final_reviewer" and profile is not Profile.PREMIUM:
        raise DelegationDenied("Astra final review requires the premium profile")
    path = _agent_path(role)
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
        model = raw["model"]
        effort = raw["model_reasoning_effort"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise DelegationDenied(f"Missing or invalid installed agent configuration for {role}") from exc
    if not isinstance(model, str) or not isinstance(effort, str):
        raise DelegationDenied(f"Missing or invalid installed agent configuration for {role}")
    if (model, effort) != _ROLE_CONFIGURATION[role] or raw.get("name") != role:
        raise DelegationDenied(f"Installed agent configuration violates Copilot policy for {role}")
    sandbox = "workspace-write" if role in _WRITER_ROLES else "read-only"
    if raw.get("sandbox_mode") != sandbox:
        raise DelegationDenied(f"Installed agent sandbox violates Copilot policy for {role}")
    from .installer import InstallError, artifact_matches, load_manifest
    try:
        manifest = load_manifest()
        if manifest:
            item = next((a for a in manifest["artifacts"] if a["target"] == str(path)), None)
            if not item or not artifact_matches(item):
                raise DelegationDenied(f"Installed agent artifact is missing or modified for {role}")
    except (OSError, InstallError):
        raise DelegationDenied(f"Cannot verify installed agent artifact for {role}") from None
    return DispatchSpec(role=role, model=model, effort=effort)


def require_catalog(*specs: DispatchSpec) -> None:
    available = model_policy.catalog()
    if available is None:
        raise DelegationDenied("Cannot verify the PATH CLI model catalog. Check codex debug models and Desktop access")
    for spec in specs:
        if (spec.model, spec.effort) not in available:
            raise DelegationDenied(f"PATH CLI lacks {spec.model} {spec.effort} for {spec.role}. Check Desktop and PATH separately")


def _dispatched(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [item for item in records if item.get("event") == "subagent_dispatched"]


def validate_role(level: TaskLevel, role: str, phase: str, profile: Profile,
                  *, astra_unavailable: bool = False, band: str | None = None,
                  workflow: str | None = None) -> None:
    try:
        role_policy.validate_role(level, role, phase, profile, astra_unavailable=astra_unavailable,
                                  band=band, workflow=workflow)
    except role_policy.RoleDenied as exc:
        raise DelegationDenied(str(exc)) from None


def _record_best_effort(event: dict[str, Any]) -> None:
    try:
        # The current eligibility decision belongs to the ledger and CLI.
        # Keep the existing metrics schema and its historical band.
        record({k: v for k, v in event.items() if k != "route_quota_band"})
    except (OSError, ValueError):
        pass


def dispatch(
    *, run_id: str, level: TaskLevel, role: str, phase: str, override: bool = False,
    astra_unavailable: bool = False, profile: Profile | None = None, read_only: bool = False,
    request_id: str | None = None, grant_id: str | None = None, followup_id: str | None = None,
    recovery_evidence_id: str | None = None, candidate_id: str | None = None,
) -> dict[str, Any]:
    if override:
        raise DelegationDenied("Bare --override is no longer accepted; use a scoped, expiring grant")
    try:
        execution.opaque_id(run_id)
    except execution.ExecutionDenied as exc:
        raise DelegationDenied(str(exc)) from None
    if phase not in _PHASES:
        raise DelegationDenied("Unknown delegation phase")
    if read_only and role in _WRITER_ROLES:
        raise DelegationDenied("A read-only request cannot reserve a writer")
    try:
        require_dispatch_config()
    except ValueError as exc:
        raise DelegationDenied(str(exc)) from None
    selected_profile = profile or active_profile()
    spec = dispatch_spec(role, selected_profile)
    # Structural checks precede acquisition; the unknown-route fallback is checked below.
    state = execution.status(run_id)
    workflow = state.get("workflow")
    if level is TaskLevel.L3 and state.get("requires_heavy_l3") and workflow != "heavy":
        raise DelegationDenied("New L3 dispatch requires an explicitly budgeted heavy workflow")
    validate_role(level, role, phase, selected_profile, astra_unavailable=astra_unavailable,
                  band="unknown", workflow=workflow)
    required = [spec]
    if workflow and state["independent_review"] and phase in {"planning", "implementation"}:
        required.append(dispatch_spec(final_role(level, selected_profile, astra_unavailable), selected_profile))
        if phase == "planning" and state["policy"].get("review_rework") == "terra":
            required.append(dispatch_spec("copilot_terra_worker", selected_profile))
    prior = next((c for c in state["calls"] if c["request_id"] == request_id), None)
    if prior:
        snapshot = replace(unknown_snapshot("Request replay"), band=prior["current_band"], source=prior["quota_source"])
    else:
        final = phase == "final_review"
        ceiling = state["policy"]["call_limit"] - (0 if final else state["policy"]["reserve_calls"])
        if state["consumed"] >= ceiling:
            raise DelegationDenied("Total call limit or closing reserve reached")
        if state.get("workflow") and execution.restrictive_window_held(state):
            raise DelegationDenied("The last restrictive window has not reset; keep the candidate and retry after its next reset")
        require_catalog(*required)
        snapshot = get_quota(refresh=True)
    try:
        call = execution.reserve(
            run_id=run_id, request_id=request_id or str(uuid.uuid4()), kind="subagent",
            category="review" if phase == "final_review" else "subagent", phase=phase,
            snapshot=snapshot, role=spec.role, model=spec.model, effort=spec.effort,
            level=level.value, profile=selected_profile.value, grant_id=grant_id,
            recovery_evidence_id=recovery_evidence_id, candidate_id=candidate_id,
            followup_id=followup_id, astra_unavailable=astra_unavailable, read_only=read_only,
        )
    except execution.ExecutionDenied as exc:
        raise DelegationDenied(str(exc)) from None
    event = _dispatch_event(run_id, call)
    event["replayed"] = call["replayed"]
    event["outcome"] = call["outcome"] or "dispatched"
    if not call["replayed"]:
        _record_best_effort({k: v for k, v in event.items() if k != "replayed"})
    if call["followup_id"] and state["policy"].get("review_rework"):
        event["session_id"] = call["session_id"]
    return event


def authorize_write(run_id: str, *, astra_unavailable: bool = False) -> dict[str, Any]:
    state = execution.status(run_id)
    if not state.get("workflow"):
        raise DelegationDenied("Write authorization requires a Desktop workflow")
    light_self_review = state["workflow"] == "light" and not state["independent_review"]
    if execution.restrictive_window_held(state) and (not light_self_review or state["route_band"] == "critical"):
        raise DelegationDenied("The last restrictive window has not reset; retry after its next reset")
    if state["independent_review"]:
        require_dispatch_config()
        profile = Profile(state["profile"])
        require_catalog(dispatch_spec(final_role(TaskLevel(state["task_level"]), profile, astra_unavailable), profile))
    snapshot = get_quota(refresh=True) if state["policy"].get("review_rework") or state.get("route_holds") else get_quota()
    return execution.authorize_write(run_id, snapshot, astra_unavailable=astra_unavailable)


def _dispatch_event(run_id: str, call: dict[str, Any]) -> dict[str, Any]:
    event = dict(event="subagent_dispatched", run_id=run_id, surface="skill",
                task_level=call["level"], quota_band=call["current_band"],
                quota_source=call["quota_source"], effective_quota_band=call["effective_band"],
                profile=call["profile"], subagent_role=call["role"], subagent_ordinal=call["child_ordinal"],
                subagent_model=call["model"], subagent_effort=call["effort"], subagent_phase=call["phase"],
                override=bool(call["grant_id"]), request_id=call["request_id"], grant_id=call["grant_id"],
                configuration_label="declared", outcome="dispatched")
    if "route_band" in call:
        event["route_quota_band"] = call["route_band"]
    return event


def complete(*, run_id: str, ordinal: int, outcome: str, session_id: str | None = None,
             no_candidate: bool = False) -> dict[str, Any]:
    try:
        state = execution.status(run_id)
        call = next((c for c in state["calls"] if c["kind"] == "subagent" and c["child_ordinal"] == ordinal), None)
        if call is None:
            raise execution.ExecutionDenied("No durable subagent reservation found")
        already = call["outcome"] is not None and call["outcome"] == outcome
        finished = execution.complete(run_id=run_id, request_id=call["request_id"], outcome=outcome,
                                      session_id=session_id, no_candidate=no_candidate)
    except execution.ExecutionDenied as exc:
        raise DelegationDenied(str(exc)) from None
    event = _dispatch_event(run_id, finished)
    event.update(event="subagent_completed", outcome=outcome)
    if not already:
        _record_best_effort(event)
    return event


def trace(run_id: str | None = None) -> dict[str, Any]:
    from .metrics import latest_trace_run_id

    selected = run_id or execution.latest_trace_run_id() or latest_trace_run_id()
    if not selected:
        return {"found": False, "message": "No subagent trace found."}
    events = records_for_run(selected)
    state = None
    try:
        state = execution.status(selected)
    except execution.ExecutionDenied:
        pass
    if state is not None:
        events = [e for e in events if state["legacy_consumed"] and
                  type(e.get("subagent_ordinal")) is int and
                  0 < e["subagent_ordinal"] <= state["legacy_consumed"] and
                  e.get("event") in {"subagent_dispatched", "subagent_completed"}]
        for call in state["calls"]:
            if call["kind"] != "subagent":
                continue
            event = _dispatch_event(selected, call)
            events.append(event)
            if call["outcome"] is not None:
                events.append(dict(event, event="subagent_completed", outcome=call["outcome"]))
    dispatched = _dispatched(events)
    if not dispatched:
        return {"found": False, "run_id": selected, "message": "No subagent trace found for this run."}
    completed = {
        item.get("subagent_ordinal"): item for item in events if item.get("event") == "subagent_completed"
    }
    agents = []
    for item in dispatched:
        finished = completed.get(item.get("subagent_ordinal"))
        agents.append(
            {
                "ordinal": item.get("subagent_ordinal"),
                "role": item.get("subagent_role"),
                "model": item.get("subagent_model"),
                "effort": item.get("subagent_effort"),
                "phase": item.get("subagent_phase"),
                "quota_source": item.get("quota_source"),
                "status": finished.get("outcome") if finished else "dispatched",
                "override": bool(item.get("override")),
            }
        )
    return {
        "found": True,
        "run_id": selected,
        "task_level": dispatched[0].get("task_level"),
        "effective_quota_band": dispatched[-1].get("effective_quota_band"),
        "profile": dispatched[0].get("profile", "balanced"),
        "dispatched": len(agents),
        "compliance": "OVERRIDDEN BY USER" if any(agent["override"] for agent in agents) else "COMPLIANT",
        "configuration_label": "declared",
        "legacy": state is None or bool(state["legacy_consumed"]),
        "agents": agents,
    }
