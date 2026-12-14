"""Durable, privacy-safe authorization for one Desktop orchestration run.

This is execution state, not optional measurement or a model billing ledger.
Only opaque identifiers, policy enums and numeric counters belong here.
"""
from __future__ import annotations

import json
import math
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from dataclasses import replace
from typing import Any, Iterator

from .model_policy import DATA_MODEL, ROLE_CONFIGURATION, WRITER_ROLES
from .paths import state_dir
from .quota import QuotaSnapshot, cached_quota
from .routing import Profile, QuotaBand, TaskLevel, band_for_windows
from .role_policy import RoleDenied, _allow_role, desktop_role_allowed, final_role, validate_role

APPLICATION_ID = 0x43435045
SCHEMA = 1
RECOVERY_ROW = 2  # Older clients refuse this payload without changing the database schema.
STAGES = ("offline", "smoke", "pilot", "batch")
CATEGORIES = {"research", "generation", "validation", "repair", "scoring", "probe", "review", "subagent"}
PHASES = {"exploration", "planning", "implementation", "final_review", "evaluation"}
WORKFLOW_LEVELS = {"light": {"L0", "L1"}, "standard": {"L2"}, "heavy": {"L2", "L3"}}
REWORK_CALLS = {"terra": (3, 5), "parent": (2, 3)}
BAND_ORDER = {"green": 0, "yellow": 1, "unknown": 2, "red": 3, "critical": 4}
OUTCOMES = {"success", "failure", "cancelled", "unknown"}


class ExecutionDenied(ValueError):
    """A safe fixed diagnostic; never include raw SQLite or child output."""


def opaque_id(value: str) -> str:
    try:
        canonical = str(uuid.UUID(value))
    except (ValueError, AttributeError, TypeError):
        raise ExecutionDenied("Identifier must be a canonical opaque UUID") from None
    if canonical != value:
        raise ExecutionDenied("Identifier must be a canonical opaque UUID")
    return canonical


def _desktop_parent() -> str:
    return opaque_id(os.environ.get("CODEX_THREAD_ID"))


def _check_parent(data: dict[str, Any]) -> None:
    if data.get("workflow") and data["parent_session_id"] != _desktop_parent():
        raise ExecutionDenied("This run is bound to its original Desktop thread")


def _integer(value: int, minimum: int = 0) -> bool:
    return type(value) is int and minimum <= value <= 1_000_000


def _number(value: float, maximum: float = 100) -> bool:
    return type(value) in (float, int) and math.isfinite(value) and 0 <= value <= maximum


@contextmanager
def _database(*, create: bool = False, read_only: bool = False) -> Iterator[sqlite3.Connection]:
    path = state_dir() / "execution.sqlite3"
    connection = None
    created = False
    try:
        if path.is_symlink():
            raise ExecutionDenied("Execution state is an unexpected symlink")
        if create:
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(fd)
                created = True
        if not path.is_file():
            raise ExecutionDenied("Execution state unavailable; explicitly begin or recover the run")
        mode = "ro" if read_only else "rw"
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=" + mode, uri=True, timeout=5)
        if not read_only:
            connection.execute("BEGIN IMMEDIATE")
        app_id = connection.execute("PRAGMA application_id").fetchone()[0]
        if created:
            connection.execute(f"PRAGMA application_id={APPLICATION_ID}")
            connection.execute(f"PRAGMA user_version={SCHEMA}")
            connection.execute("CREATE TABLE runs (run_id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        elif app_id != APPLICATION_ID or connection.execute("PRAGMA user_version").fetchone()[0] != SCHEMA:
            raise ExecutionDenied("Unrecognized execution state; preserve it and recover explicitly")
        if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ExecutionDenied("Execution state failed integrity checks")
        yield connection
        connection.commit()
    except ExecutionDenied:
        # Observed restrictive bands and blockers must survive a denied call.
        if connection is not None:
            connection.commit()
        raise
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        if connection is not None:
            connection.rollback()
        raise ExecutionDenied("Execution state unavailable or invalid; no call authorized") from None
    finally:
        if connection is not None:
            connection.close()


def _load(db: sqlite3.Connection, run_id: str) -> dict[str, Any]:
    row = db.execute("SELECT payload FROM runs WHERE run_id=?", (opaque_id(run_id),)).fetchone()
    if not row:
        raise ExecutionDenied("Run not found; explicitly begin or recover it")
    data = json.loads(row[0])
    if (not isinstance(data, dict) or type(data.get("schema")) is not int or
            data["schema"] not in (SCHEMA, RECOVERY_ROW) or data.get("run_id") != run_id):
        raise ExecutionDenied("Invalid run state; no call authorized")
    if (not _integer(data["consumed"]) or not _integer(data["legacy_consumed"]) or
            data["consumed"] != data["legacy_consumed"] + len(data["calls"]) or
            data["child_consumed"] != data["legacy_consumed"] + sum(c["kind"] == "subagent" for c in data["calls"]) or
            data["effective_band"] not in {None, *BAND_ORDER} or data.get("route_band") not in {None, *BAND_ORDER} or
            data["status"] not in {"active", "paused", "failed", "completed"}):
        raise ExecutionDenied("Invalid run counters or policy state; no call authorized")
    policy = data["policy"]
    if not isinstance(policy, dict):
        raise ExecutionDenied("Invalid execution policy")
    flexible = policy.get("pre_review_recovery")
    light = policy.get("light_review_rework")
    if data["schema"] == RECOVERY_ROW:
        if (not ((flexible is True and light is None and data["workflow"] == "heavy"
                  and data["task_level"] in {"L2", "L3"}) or
                 (light is True and flexible is None and data["workflow"] == "light" and data["task_level"] == "L1"))
                or (policy["normal_calls"], policy["worst_calls"], policy["call_limit"]) != (
                    (3, 6, 6) if flexible else (2, 4, 4))
                or policy.get("review_rework") != "terra" or policy.get("engineering_rework")
                or policy["reserve_calls"] != 1 or data["legacy_consumed"] or not data["independent_review"]
                or not data.get("quota_scope") or data.get("quota_shape") not in ([300], [300, 10080])
                or data.get("pre_review_used") not in (None, "repair_engineering", "recover_no_candidate")
                or data["consumed"] > policy["call_limit"] or data["consumed"] != data["child_consumed"]
                or data["task_level"] != policy["initial_task_level"] or data["profile"] != policy["initial_profile"]
                or data["workflow"] != policy["initial_workflow"]):
            raise ExecutionDenied("Invalid recovery policy")
    elif flexible is not None or light is not None:
        raise ExecutionDenied("Recovery requires a new policy record")
    return data


def _save(db: sqlite3.Connection, data: dict[str, Any]) -> None:
    db.execute("UPDATE runs SET payload=? WHERE run_id=?", (json.dumps(data, sort_keys=True), data["run_id"]))


def begin(*, run_id: str, normal_calls: int | None = None, worst_calls: int | None = None,
          call_limit: int | None = None, reserve_calls: int = 0, comparison: bool = False,
          quota_limit_pp: float | None = None, quota_reserve_pp: float = 0,
          resume_consumed: int | None = None, smoke_calls: int = 3,
          pilot_calls: int = 3, batch_calls: int = 3,
          task_level: str | None = None, profile: str | None = None,
          workflow: str | None = None, self_review: bool = False,
          review_rework: str | None = None, engineering_rework: bool = False,
          pre_review_recovery: bool = False, light_review_rework: bool = False) -> dict[str, Any]:
    run_id = opaque_id(run_id)
    if task_level not in {None, "L0", "L1", "L2", "L3"} or profile not in {None, "balanced", "conservative", "premium"}:
        raise ExecutionDenied("Invalid initial task level or profile")
    planned = all(v is not None for v in (normal_calls, worst_calls, call_limit))
    if any(v is not None for v in (normal_calls, worst_calls, call_limit)) and not planned:
        raise ExecutionDenied("Budget requires normal calls, worst calls and a total call limit")
    if not all(_integer(v, 1) for v in (smoke_calls, pilot_calls, batch_calls)):
        raise ExecutionDenied("Stage call limits must be positive integers")
    if not _integer(reserve_calls) or type(comparison) is not bool:
        raise ExecutionDenied("Invalid budget reserve or comparison flag")
    if planned and (not all(_integer(v) for v in (normal_calls, worst_calls, call_limit)) or
                    not 0 < normal_calls <= worst_calls or not reserve_calls <= call_limit or call_limit < 1):
        raise ExecutionDenied("Invalid call budget")
    if not planned and reserve_calls:
        raise ExecutionDenied("Offline-only runs cannot reserve model calls")
    if workflow is not None and (task_level not in WORKFLOW_LEVELS.get(workflow, ()) or not profile or
                                 comparison or not planned or reserve_calls < 1 or
                                 (workflow == "heavy" and (call_limit < 2 or call_limit <= reserve_calls))):
        raise ExecutionDenied("Desktop workflow needs a matching level, profile and closing reserve")
    if type(self_review) is not bool or (self_review and (workflow, task_level) != ("light", "L1")):
        raise ExecutionDenied("Only a light L1 may declare self-review")
    if type(engineering_rework) is not bool or (engineering_rework and not review_rework):
        raise ExecutionDenied("Engineering rework requires a new heavy run with an approved original writer")
    if type(pre_review_recovery) is not bool or type(light_review_rework) is not bool:
        raise ExecutionDenied("Recovery options must be boolean")
    if pre_review_recovery and (engineering_rework or review_rework != "terra"):
        raise ExecutionDenied("Choose only one pre-review option for the heavy Terra writer")
    if light_review_rework and (workflow != "light" or task_level != "L1" or self_review or review_rework
                                or (normal_calls, worst_calls, call_limit, reserve_calls) != (2, 4, 4, 1)):
        raise ExecutionDenied("Light rework requires a new L1 Terra and independent review budget of 2/4/4/1")
    budgets = {"terra": (3, 6), "parent": (2, 3)} if engineering_rework or pre_review_recovery else REWORK_CALLS
    if review_rework is not None and (workflow != "heavy" or review_rework not in REWORK_CALLS or
            (normal_calls, worst_calls) != budgets[review_rework] or call_limit != worst_calls or reserve_calls != 1):
        raise ExecutionDenied("Heavy review rework needs the selected writer's full call budget and one closing slot")
    parent_session_id = _desktop_parent() if workflow else None
    if quota_limit_pp is not None and (not _number(quota_limit_pp) or quota_limit_pp <= 0):
        raise ExecutionDenied("Invalid observed quota limit")
    if not _number(quota_reserve_pp) or (quota_limit_pp is None and quota_reserve_pp) or (
            quota_limit_pp is not None and quota_reserve_pp >= quota_limit_pp):
        raise ExecutionDenied("Invalid observed quota reserve")
    if resume_consumed is not None and not _integer(resume_consumed):
        raise ExecutionDenied("Invalid confirmed recovery count")
    policy = dict(normal_calls=normal_calls, worst_calls=worst_calls, call_limit=call_limit or 0,
                  reserve_calls=reserve_calls, comparison=comparison, quota_limit_pp=quota_limit_pp,
                  quota_reserve_pp=quota_reserve_pp, resume_consumed=resume_consumed,
                  smoke_calls=smoke_calls, pilot_calls=pilot_calls, batch_calls=batch_calls,
                  initial_task_level=task_level, initial_profile=profile)
    if workflow is not None:
        policy.update(initial_workflow=workflow, initial_self_review=self_review)
    if review_rework is not None:
        policy["review_rework"] = review_rework
    if engineering_rework:
        policy["engineering_rework"] = True
    if pre_review_recovery:
        policy["pre_review_recovery"] = True
    if light_review_rework:
        policy.update(light_review_rework=True, review_rework="terra")
    recovery = pre_review_recovery or light_review_rework
    with _database(create=True) as db:
        row = db.execute("SELECT payload FROM runs WHERE run_id=?", (run_id,)).fetchone()
        if row:
            data = _load(db, run_id)
            _check_parent(data)
            expected = dict(data["policy"], resume_consumed=resume_consumed)
            resuming = data["status"] == "paused" and resume_consumed is not None
            if data["policy"] != policy and (expected != policy or not resuming):
                raise ExecutionDenied("Run already exists with a different budget; it cannot be reset")
            if resuming:
                if resume_consumed != data["consumed"]:
                    raise ExecutionDenied("Recovery count must equal the durable consumed count")
                data["status"] = "active"
                _save(db, data)
            return _summary(data)
        if recovery and resume_consumed is not None:
            raise ExecutionDenied("Cannot import previous consumption into a new recovery route")
        # Retained logs are relevant only when importing a legacy run. Failure
        # to inspect them must never be silently treated as zero consumption.
        from .metrics import records_for_run
        try:
            legacy = [e for e in records_for_run(run_id) if e.get("event") == "subagent_dispatched"]
        except (OSError, ValueError, AttributeError, TypeError):
            raise ExecutionDenied("Legacy evidence unavailable; no new run authorized") from None
        minimum = max([len(legacy), *(e.get("subagent_ordinal", 0) for e in legacy)])
        if legacy and resume_consumed is None:
            raise ExecutionDenied("Legacy run requires an explicit confirmed consumed count")
        if resume_consumed is not None and resume_consumed < minimum:
            raise ExecutionDenied("Confirmed recovery count is below retained legacy evidence")
        consumed = resume_consumed or 0
        if consumed and review_rework is not None:
            raise ExecutionDenied("Enable heavy review rework only on a new run with no previous consumption")
        if consumed and (not planned or consumed > call_limit):
            raise ExecutionDenied("Recovery requires a budget covering already consumed calls")
        baseline = None
        snapshot = cached_quota(ttl=60) if recovery or quota_limit_pp is not None else None
        shape = snapshot.verified_shape() if recovery and snapshot else ()
        if recovery and (not shape or snapshot.source != "cache" or snapshot.band != "green"):
            raise ExecutionDenied("New recovery routes require a recent verified Green Start observation")
        if quota_limit_pp is not None:
            if snapshot is None or snapshot.blocked or snapshot.primary is None or snapshot.primary.resets_at is None:
                raise ExecutionDenied("Observed allowance guard requires the recent trusted Start quota snapshot")
            baseline = dict(used=snapshot.primary.used_percent, resets_at=snapshot.primary.resets_at)
        effective = max([e.get("effective_quota_band", e.get("quota_band", "unknown")) for e in legacy],
                        key=lambda b: BAND_ORDER.get(b, 2), default=None)
        data = dict(schema=RECOVERY_ROW if recovery else SCHEMA, run_id=run_id, policy=policy, status="active", calls=[], grants=[],
                    consumed=consumed, legacy_consumed=consumed, child_consumed=consumed,
                    current_band=None, effective_band=effective, quota_source=None, quota_baseline=baseline,
                    red_windows=None,
                    quota_delta_pp=0 if baseline else None, quota_guard_blocked=False, stage="offline", passed=[],
                    evidence=[], blocker=None, blocker_count=0, paused=False,
                    batch_start=0, engineering="pending", effect="pending" if comparison else "not_required", review="pending",
                    task_level=legacy[0].get("task_level") if legacy else task_level,
                    profile=legacy[0].get("profile", "balanced") if legacy else profile,
                    requires_heavy_l3=not legacy)
        if workflow is not None:
            if legacy:
                raise ExecutionDenied("Finish the legacy workflow before enabling new Desktop gates")
            data.update(workflow=workflow, independent_review=not self_review, plan_evidence=None,
                        primary_writer=False, writing_started=False, plan_after=0, review_after=0,
                        parent_session_id=parent_session_id)
        if recovery:
            data.update(quota_scope=snapshot.scope, quota_shape=list(shape))
        db.execute("INSERT INTO runs VALUES (?,?)", (run_id, json.dumps(data, sort_keys=True)))
        return _summary(data)


def _next_action(data: dict[str, Any]) -> str:
    """Next structural step only. Fresh authorization is still required for dispatch."""
    if data["status"] != "active":
        return data["status"]
    if not data["calls"]:
        return "planning" if data["workflow"] == "heavy" else "implementation"
    last = data["calls"][-1]
    if last["outcome"] in {None, "unknown"}:
        return "resolve_receipt"
    if not _bound_success(last):
        if (last.get("no_candidate") and last["outcome"] == "failure" and last["session_id"]
                and data["policy"].get("pre_review_recovery") and not data.get("pre_review_used")):
            return "recover_no_candidate"
        return "checkpoint"
    if last["phase"] == "planning":
        return "implementation" if data["plan_evidence"] else "accept_plan"
    if last["phase"] == "implementation":
        if data["engineering"] == "pending":
            return "verify_engineering"
        if data["engineering"] == "failed":
            if (data["policy"].get("pre_review_recovery") and not data.get("pre_review_used")
                    and not data.get("rework_review_ordinal")):
                return "repair_engineering"
            return "checkpoint"
        return "recheck" if data.get("rework_review_ordinal") else "final_review"
    if data["review"] == "pending":
        return "verify_review"
    if data["review"] == "passed":
        return "complete"
    return "checkpoint" if data.get("rework_review_ordinal") else "repair_findings"


def _recovery_status(data: dict[str, Any]) -> dict[str, Any]:
    if data["schema"] != RECOVERY_ROW:
        return {}
    action = _next_action(data)
    reason = data.get("access_hold")
    if action in {"planning", "implementation", "recover_no_candidate", "repair_engineering",
                  "repair_findings", "final_review", "recheck"} and _route_band(data) not in (None, "green"):
        if not (action == "final_review" and data["workflow"] == "light" and _route_band(data) == "yellow"):
            reason = reason or "green_required"
    if not reason and action in {"planning", "implementation", "recover_no_candidate", "repair_engineering",
                                 "repair_findings", "final_review", "recheck"}:
        reason = "live_revalidation_required"
    return dict(next_action=action, eligibility=reason or action,
                remaining_calls=data["policy"]["call_limit"] - data["consumed"],
                candidate_id=data.get("candidate_id"), pre_review_used=data.get("pre_review_used"))


def _summary(data: dict[str, Any]) -> dict[str, Any]:
    return _recovery_status(data) | {k: data[k] for k in ("schema", "run_id", "policy", "status", "consumed", "child_consumed",
            "legacy_consumed", "current_band", "effective_band", "quota_source", "quota_delta_pp",
            "quota_guard_blocked", "stage", "passed", "blocker", "blocker_count", "paused",
            "engineering", "effect", "review", "task_level", "profile")} | {
        "publication_eligible": data["status"] == "completed" and data["engineering"] == "passed"
        and data["effect"] in {"passed", "not_required"} and _review_satisfied(data),
        "configuration_label": "declared", "calls": data["calls"], "grants": data["grants"]} | {
        key: data[key] for key in ("workflow", "independent_review", "plan_evidence", "writing_started",
                                   "requires_heavy_l3", "access_hold", "rework_review_ordinal", "engineering_rework_used", "red_windows",
                                   "red_observed_at", "route_windows", "route_observed_at", "route_holds") if key in data} | (
        {"route_band": _route_band(data)} if data.get("workflow") else {})


def status(run_id: str) -> dict[str, Any]:
    with _database(read_only=True) as db:
        return _summary(_load(db, run_id))


def _review_satisfied(data: dict[str, Any]) -> bool:
    if data.get("workflow") and not data["independent_review"]:
        return data["review"] == "self_passed"
    return data["review"] == "passed"


def _active_desktop(db: sqlite3.Connection, run_id: str) -> dict[str, Any]:
    data = _load(db, run_id)
    if not data.get("workflow") or data["status"] != "active":
        raise ExecutionDenied("An active Desktop workflow is required")
    _check_parent(data)
    return data


def _latest_phase(data: dict[str, Any], phase: str) -> dict[str, Any] | None:
    return next((call for call in reversed(data["calls"]) if call["phase"] == phase), None)


def _bound_success(call: dict[str, Any] | None) -> bool:
    return bool(call and call["outcome"] == "success" and call["session_id"])


def _writer_unresolved(data: dict[str, Any]) -> bool:
    return any(call["phase"] == "implementation" and call["outcome"] in {None, "unknown"} for call in data["calls"])


def accept_plan(run_id: str, evidence_id: str) -> dict[str, Any]:
    evidence_id = opaque_id(evidence_id)
    with _database() as db:
        data = _active_desktop(db, run_id)
        planner = _latest_phase(data, "planning")
        if (data["workflow"] != "heavy" or not _bound_success(planner) or planner["level"] != data["task_level"] or
                planner["ordinal"] <= data["plan_after"] or
                _writer_unresolved(data) or evidence_id in data["evidence"]):
            raise ExecutionDenied("Plan acceptance requires new evidence from a completed independent planning session")
        data["plan_evidence"] = evidence_id
        data["evidence"].append(evidence_id)
        data.update(engineering="pending", review="pending", review_after=data["consumed"], plan_after=planner["ordinal"])
        _save(db, data)
        return _summary(data)


def reclassify(run_id: str, level: str | None = None, workflow: str | None = None) -> dict[str, Any]:
    with _database() as db:
        data = _active_desktop(db, run_id)
        if data["schema"] == RECOVERY_ROW:
            raise ExecutionDenied("Checkpoint a changed scope without modifying the approved recovery policy")
        level = level or data["task_level"]
        workflow = workflow or data["workflow"]
        changed = (level, workflow) != (data["task_level"], data["workflow"])
        if level not in WORKFLOW_LEVELS.get(workflow, ()) or (data["workflow"] == "heavy" and workflow != "heavy") or (
                data["writing_started"] and level < data["task_level"]):
            raise ExecutionDenied("Cannot lower the approved Desktop workflow after writing")
        if _writer_unresolved(data):
            raise ExecutionDenied("Release the active writer before reclassifying")
        if data["policy"].get("review_rework") and _latest_phase(data, "final_review"):
            raise ExecutionDenied("Checkpoint any scope change after review in a heavy rework run")
        data.update(task_level=level, workflow=workflow, independent_review=True, engineering="pending",
                    review="pending", review_after=data["consumed"])
        if changed or workflow == "heavy":
            data.update(plan_evidence=None, plan_after=data["consumed"])
        _save(db, data)
        return _summary(data)


def _review_capacity(data: dict[str, Any], astra_unavailable: bool, *, after_calls: int = 0) -> None:
    if not data["independent_review"]:
        return
    _check_allowance(data, final=True)
    band = QuotaBand(_route_band(data))
    role = final_role(TaskLevel(data["task_level"]), Profile(data["profile"]), astra_unavailable)
    limit = data["policy"]["call_limit"]
    yellow_pair = (after_calls == 1 and band is QuotaBand.YELLOW and data["workflow"] == "light" and
                   data["task_level"] == "L1" and data["child_consumed"] == 0)
    if data["consumed"] + after_calls >= limit or not (
            yellow_pair or desktop_role_allowed(data, band, role, "final_review", astra_unavailable,
                                                after_calls=after_calls)):
        raise ExecutionDenied("The required independent review cannot be reserved")
    reviewer = _latest_phase(data, "final_review")
    if reviewer and (reviewer["role"] != role or reviewer["level"] != data["task_level"] or
                     not reviewer["session_id"] or reviewer["outcome"] in {None, "unknown"}):
        raise ExecutionDenied("The existing reviewer cannot continue for the current scope")
    if reviewer and data["policy"].get("review_rework") and (
            not _bound_success(reviewer) or (reviewer["model"], reviewer["effort"]) != ROLE_CONFIGURATION[role]):
        raise ExecutionDenied("Rework requires the completed reviewer with its original model and effort")


def _check_allowance(data: dict[str, Any], *, final: bool) -> None:
    policy = data["policy"]
    if policy["quota_limit_pp"] is not None:
        threshold = policy["quota_limit_pp"] - (0 if final else policy["quota_reserve_pp"])
        if data["quota_guard_blocked"] or data["quota_delta_pp"] >= threshold:
            raise ExecutionDenied("Observed allowance guard reached or window is no longer comparable")


def _check_write(data: dict[str, Any], astra_unavailable: bool, *, child: bool = False,
                 followup: dict[str, Any] | None = None) -> int | None:
    if _writer_unresolved(data) or (child and data["primary_writer"]):
        raise ExecutionDenied("The current writer must finish before another writer starts")
    band = _route_band(data)
    if band == "critical" or (data["workflow"] != "light" and band == "red"):
        raise ExecutionDenied("Quota route pauses this workflow before writing")
    if data["workflow"] == "heavy" and not data["plan_evidence"]:
        raise ExecutionDenied("Accept the completed independent Plan + Spec before writing")
    if (not child and band == "yellow" and data["workflow"] == "light" and
            data["task_level"] == "L1" and data["independent_review"]):
        raise ExecutionDenied("Yellow L1 with required review must use the Terra and reviewer pair")
    _check_allowance(data, final=False)
    _review_capacity(data, astra_unavailable, after_calls=int(child))
    writer = data["policy"].get("review_rework")
    if not writer:
        return None
    if child != (writer == "terra"):
        raise ExecutionDenied("This heavy run must keep its original Terra or parent writer route")
    reviewer = _latest_phase(data, "final_review")
    if reviewer is None:
        if data["schema"] == RECOVERY_ROW and data["writing_started"]:
            if followup is None or followup is not _latest_phase(data, "implementation"):
                raise ExecutionDenied("Continue the original implementation request")
            if _next_action(data) not in {"recover_no_candidate", "repair_engineering"}:
                raise ExecutionDenied("No pre-review recovery is available")
        if data["policy"].get("engineering_rework") and data["writing_started"]:
            if not child and data["engineering"] == "pending":
                return None  # Repeat an interrupted parent authorization.
            if data["engineering"] != "failed" or data.get("engineering_rework_used"):
                raise ExecutionDenied("One engineering repair requires failed checks before the first review")
            if child and (not _bound_success(followup) or followup is not _latest_phase(data, "implementation")):
                raise ExecutionDenied("Engineering repair must continue the original completed Terra session")
            if not child and not data["primary_writer"]:
                raise ExecutionDenied("Engineering repair must keep the original parent")
        return None
    ordinal = reviewer["ordinal"]
    started = data.get("rework_review_ordinal")
    if not child and started == ordinal and (data["engineering"], data["review"]) == ("pending", "pending"):
        return ordinal  # Repeat the same parent authorization after an interruption.
    if started is not None or (data["engineering"], data["review"]) != ("passed", "failed"):
        raise ExecutionDenied("Rework requires first-review findings on an engineering-verified candidate and can start only once")
    if child:
        implementation = _latest_phase(data, "implementation")
        if (not _bound_success(implementation) or not _bound_success(followup) or
                followup["session_id"] != implementation["session_id"]):
            raise ExecutionDenied("Rework must continue the original completed Terra session")
    elif not data["primary_writer"]:
        raise ExecutionDenied("Rework must use the original Desktop parent writer")
    return ordinal


def _start_write(data: dict[str, Any], review_after: int, rework_review: int | None) -> None:
    if data["policy"].get("engineering_rework") and rework_review is None and data["engineering"] == "failed":
        data["engineering_rework_used"] = True
    data.update(writing_started=True, engineering="pending", review="pending", review_after=review_after)
    if rework_review is not None:
        data["rework_review_ordinal"] = rework_review


def authorize_write(run_id: str, snapshot: QuotaSnapshot, *, astra_unavailable: bool = False) -> dict[str, Any]:
    with _database() as db:
        data = _active_desktop(db, run_id)
        _observe_access(db, data, snapshot)
        rework_review = _check_write(data, astra_unavailable)
        _start_write(data, data["consumed"], rework_review)
        data["primary_writer"] = True
        _save(db, data)
        return _summary(data)


def verify_desktop(run_id: str, *, engineering: str | None = None, review: str | None = None,
                   evidence_id: str | None = None) -> dict[str, Any]:
    if engineering not in {None, "passed", "failed"} or review not in {None, "passed", "failed", "self_passed"}:
        raise ExecutionDenied("Invalid Desktop verification result")
    with _database() as db:
        data = _active_desktop(db, run_id)
        if _writer_unresolved(data):
            raise ExecutionDenied("Finish the active write before verification")
        reviewer = _latest_phase(data, "final_review")
        writer = data["policy"].get("review_rework")
        if data["schema"] == RECOVERY_ROW:
            action = _next_action(data)
            if engineering is not None and review is None and action == "verify_engineering":
                if engineering == "passed":
                    candidate = opaque_id(evidence_id)
                    if candidate in data["evidence"]:
                        raise ExecutionDenied("Freeze a fresh candidate before review")
                    data["candidate_id"] = candidate
                    data["evidence"].append(candidate)
                elif evidence_id is not None:
                    raise ExecutionDenied("Do not freeze a failed candidate")
            elif review is not None and engineering is None and action == "verify_review":
                if opaque_id(evidence_id) != data.get("candidate_id") or reviewer.get("candidate_id") != evidence_id:
                    raise ExecutionDenied("The verdict must reference the same frozen candidate")
            else:
                raise ExecutionDenied("Unexpected recovery verification or unresolved receipt")
        elif evidence_id is not None:
            raise ExecutionDenied("Candidate evidence requires an opted-in recovery route")
        if writer and (engineering == "passed" or (engineering == "failed" and data["policy"].get("engineering_rework"))):
            implementation = _latest_phase(data, "implementation")
            if (data["workflow"] == "heavy" and not data["plan_evidence"]) or (
                writer == "terra" and (not _bound_success(implementation) or implementation["ordinal"] < data["review_after"])
            ) or (writer == "parent" and not data["primary_writer"]):
                raise ExecutionDenied("Engineering verification requires the authorized writer's completed work")
        if writer and review in {"passed", "failed"}:
            if (not data["independent_review"] or not _bound_success(reviewer) or reviewer["ordinal"] <= data["review_after"] or
                    data["engineering"] != "passed" or engineering == "failed"):
                raise ExecutionDenied("A review verdict requires a completed bound reviewer on the engineering-verified candidate")
            if data["review"] not in {"pending", review}:
                raise ExecutionDenied("A recorded review verdict cannot be replaced")
        elif review == "passed" and (not data["independent_review"] or not _bound_success(reviewer) or
                                   reviewer["ordinal"] <= data["review_after"]):
            raise ExecutionDenied("Independent review requires a completed bound reviewer session")
        if review == "self_passed" and data["independent_review"]:
            raise ExecutionDenied("This workflow requires independent review")
        if engineering is not None:
            data["engineering"] = engineering
        if review is not None:
            data["review"] = review
        _save(db, data)
        return _summary(data)


def grant(*, run_id: str, grant_id: str, phase: str, category: str, count: int = 1,
          expires_in: int = 600, user_authorized: bool = False) -> dict[str, Any]:
    opaque_id(grant_id)
    if not user_authorized:
        raise ExecutionDenied("A grant requires an explicit user authorization declaration")
    if phase not in PHASES or category not in CATEGORIES or not _integer(count, 1) or not (
            type(expires_in) is int and 1 <= expires_in <= 86400):
        raise ExecutionDenied("Invalid bounded grant")
    with _database() as db:
        data = _load(db, run_id)
        _check_parent(data)
        if data["status"] != "active":
            raise ExecutionDenied("Run is closed")
        prior = next((g for g in data["grants"] if g["grant_id"] == grant_id), None)
        identity = dict(phase=phase, category=category, count=count, expires_in=expires_in, stage=data["stage"])
        if prior:
            if any(prior[k] != v for k, v in identity.items()):
                raise ExecutionDenied("Grant ID conflicts with existing authorization")
            return prior
        entry = dict(grant_id=grant_id, **identity, remaining=count, expires_at=time.time() + expires_in,
                     authorization="user_declared")
        data["grants"].append(entry)
        _save(db, data)
        return entry


def checkpoint(*, run_id: str, stage: str, outcome: str, evidence_id: str | None = None,
               paired: bool = False, scored: bool = False, blocker: str | None = None,
               engineering: str | None = None, effect: str | None = None,
               review: str | None = None) -> dict[str, Any]:
    if stage not in STAGES or outcome not in {"success", "blocked"}:
        raise ExecutionDenied("Invalid checkpoint")
    if evidence_id is not None:
        opaque_id(evidence_id)
    if blocker not in {None, "protocol", "interface", "quality", "runtime", "budget"}:
        raise ExecutionDenied("Invalid blocker category")
    if any(v not in {None, "pending", "passed", "failed"} for v in (engineering, review)) or (
            effect not in {None, "pending", "passed", "failed", "not_required"}):
        raise ExecutionDenied("Invalid acceptance status")
    with _database() as db:
        data = _load(db, run_id)
        _check_parent(data)
        if data["status"] != "active":
            raise ExecutionDenied("Run is closed")
        if data.get("workflow") and any(value is not None for value in (engineering, effect, review)):
            raise ExecutionDenied("Record Desktop engineering and review through run verify")
        index = STAGES.index(stage)
        recovering = data["paused"] and stage == "offline" and outcome == "success"
        if not recovering and stage != data["stage"]:
            raise ExecutionDenied("Checkpoint must match the current stage")
        if any(s not in data["passed"] for s in STAGES[:index]):
            raise ExecutionDenied("Previous stage has no accepted evidence")
        if outcome == "success":
            if evidence_id is None or evidence_id in data["evidence"]:
                raise ExecutionDenied("Successful checkpoint requires a new opaque evidence reference")
            stage_calls = [c for c in data["calls"] if c["stage"] == stage and c["kind"] == "model"]
            if stage == "batch":
                stage_calls = stage_calls[data["batch_start"]:]
            if data["paused"] and not recovering:
                raise ExecutionDenied("Paused stage requires new offline diagnosis evidence before success")
            if stage != "offline":
                if not stage_calls or not any(c["outcome"] == "success" for c in stage_calls) or any(c["outcome"] in {None, "unknown"} for c in stage_calls):
                    raise ExecutionDenied("Real stage requires new successful calls and no unresolved model turns")
                if data["policy"]["comparison"]:
                    if not scored or not any(c["category"] == "scoring" and c["outcome"] == "success" for c in stage_calls):
                        raise ExecutionDenied("Comparison stage requires an executed independent scoring call and evidence")
                    if stage in {"pilot", "batch"} and not paired:
                        raise ExecutionDenied("Comparison expansion requires paired results and independent scoring")
            if data["policy"]["comparison"] and effect == "not_required":
                raise ExecutionDenied("Comparison effect acceptance is required")
            if effect == "passed" and data["policy"]["comparison"] and (stage not in {"pilot", "batch"} or not (paired and scored)):
                raise ExecutionDenied("Effect acceptance requires formal paired scoring")
            data["evidence"].append(evidence_id)
            if stage not in data["passed"]:
                data["passed"].append(stage)
            data.update(stage=data["stage"] if recovering else STAGES[min(index + 1, len(STAGES) - 1)],
                        blocker=None, blocker_count=0, paused=False)
            if stage == "batch":
                data["batch_start"] = sum(c["kind"] == "model" and c["stage"] == "batch" for c in data["calls"])
            for key, value in (("engineering", engineering), ("effect", effect), ("review", review)):
                if value is not None:
                    data[key] = value
        else:
            if blocker is None:
                raise ExecutionDenied("Blocked checkpoint requires a coarse blocker category")
            data["blocker_count"] = data["blocker_count"] + 1 if data["blocker"] == blocker else 1
            data["blocker"] = blocker
            data["paused"] = data["paused"] or data["blocker_count"] >= 2
        _save(db, data)
        return _summary(data)


def close(*, run_id: str, outcome: str) -> dict[str, Any]:
    if outcome not in {"completed", "paused", "failed"}:
        raise ExecutionDenied("Invalid run close outcome")
    with _database() as db:
        data = _load(db, run_id)
        _check_parent(data)
        if data["status"] != "active":
            if data["status"] != outcome:
                raise ExecutionDenied("Run already closed with a different outcome")
            return _summary(data)
        if outcome == "completed" and (data["engineering"] != "passed" or data["effect"] not in {"passed", "not_required"}
                                       or not _review_satisfied(data) or any(c["outcome"] in {None, "unknown"} for c in data["calls"])):
            raise ExecutionDenied("Engineering, effect, review or call completion evidence is incomplete")
        data["status"] = outcome
        _save(db, data)
        return _summary(data)


def _route_band(data: dict[str, Any]) -> str | None:
    return data.get("route_band") or data["effective_band"]


def _window_bands(snapshot: QuotaSnapshot, windows: dict[str, int]) -> dict[str, str]:
    # Isolate each window using the same thresholds as the quota reader.
    if snapshot.secondary is None or snapshot.spend_control_reached:
        return {name: snapshot.band for name in windows}
    bands = {"primary": band_for_windows(snapshot.primary.remaining_percent, 100).value,
             "secondary": band_for_windows(100, snapshot.secondary.remaining_percent).value}
    if max(bands.values(), key=BAND_ORDER.__getitem__) != snapshot.band:
        return {name: snapshot.band for name in windows}
    return bands


def _observe_route(data: dict[str, Any], snapshot: QuotaSnapshot, current: str) -> None:
    """Only live rollover evidence can loosen a Desktop route. Keep the historical maximum."""
    previous = _route_band(data) or current
    stricter = max(previous, current, key=BAND_ORDER.__getitem__)
    windows = _live_windows(snapshot)
    old = data.get("route_windows")
    durations = {name: getattr(snapshot, name).duration_mins for name in (windows or {})}
    if not windows or current == "unknown" or (old and (
            durations != data["route_durations"] or snapshot.fetched_at < data["route_observed_at"] or
            any(windows[k] < old[k] or (windows[k] > old[k] > snapshot.fetched_at) for k in old))):
        # An unavailable read blocks this attempt. Keep proven window evidence
        # for a later live retry, without letting the failed read lift a hold.
        if stricter != previous and current != "unknown":
            data.pop("route_holds", None)
        if "route_band" in data:
            data["route_band"] = stricter
        return
    if not old and (stricter == "green" or stricter != current):
        return

    holds = data.get("route_holds", {})
    remaining = {}
    if old:
        for name, band in holds.items():
            if not (old[name] <= snapshot.fetched_at and windows[name] > old[name]
                    and snapshot.fetched_at > data["route_observed_at"]):
                remaining[name] = band
    for name, band in _window_bands(snapshot, windows).items():
        if band != "green":
            remaining[name] = max(remaining.get(name, band), band, key=BAND_ORDER.__getitem__)
    # An unproven restriction (legacy, unknown, cache-only) cannot be
    # attributed to an arbitrary earlier window.
    if holds and (max(holds.values(), key=BAND_ORDER.__getitem__) == previous or
                  (previous == "unknown" and all(old[k] <= snapshot.fetched_at for k in holds))):
        stricter = max([current, *remaining.values()], key=BAND_ORDER.__getitem__)
    data["route_band"] = stricter
    data.update(route_windows=windows, route_holds=remaining, route_durations=durations,
                route_observed_at=snapshot.fetched_at)


def _observe_access(db: sqlite3.Connection, data: dict[str, Any], snapshot: QuotaSnapshot) -> None:
    """Check before applying any grant, shared writer rule or legacy recovery."""
    scope = snapshot.scope
    holds = data.get("access_hold")
    if data.get("quota_scope") and scope != data["quota_scope"]:
        raise ExecutionDenied("Account continuity is unverified. Keep the original run and candidate")
    if scope and not holds and not data.get("quota_scope") and snapshot.source in {"app-server", "cache", "cache-fallback"}:
        data["quota_scope"] = scope
    if data["schema"] == RECOVERY_ROW and not snapshot.blocked and (
            not _live_windows(snapshot) or list(snapshot.verified_shape()) != data["quota_shape"]):
        raise ExecutionDenied("Recovery requires live permission in the original comparable windows")
    if snapshot.blocked:
        if snapshot.primary and not data.get("access_shape"):
            data["access_shape"] = [w.duration_mins for w in (snapshot.primary, snapshot.secondary) if w]
        if not holds or snapshot.restriction == "spend_control":
            data["access_hold"] = snapshot.restriction or "permission_unavailable"
        data["access_observed"] = max(snapshot.fetched_at, data.get("access_observed", 0))
    elif holds:
        if (snapshot.permission != "allowed" or snapshot.fetched_at <= data["access_observed"]
                or not _live_windows(snapshot) or not snapshot.verified_shape() or data.get("quota_scope") != scope
                or (data.get("access_shape") and data["access_shape"] != list(snapshot.verified_shape()))
                or (holds == "spend_control" and not snapshot.spend_confirmed)):
            raise ExecutionDenied("Ordinary usage needs fresh permission in the original account")
        data.pop("access_hold")
        data.pop("access_observed")
        data.pop("access_shape", None)
    # An account restriction is not evidence that every usage window is exhausted.
    # Preserve actual window limits separately while the explicit permission hold is active.
    if snapshot.blocked:
        actual = band_for_windows(snapshot.primary.remaining_percent if snapshot.primary else None,
                                  snapshot.secondary.remaining_percent if snapshot.secondary else None)
        previous = _route_band(data)
        if snapshot.primary and _live_windows(snapshot):
            _observe(data, replace(snapshot, band=actual.value, spend_control_reached=False))
            if data.get("workflow") and not data.get("route_band"):
                data["route_band"] = previous or actual.value
        data.update(current_band=snapshot.band, quota_source=snapshot.source,
                    effective_band=max(snapshot.band, data["effective_band"] or snapshot.band, key=BAND_ORDER.__getitem__))
    else:
        _observe(data, snapshot)
    _save(db, data)
    if snapshot.blocked:
        raise ExecutionDenied("Ordinary usage is restricted or unverified")


def _observe(data: dict[str, Any], snapshot: QuotaSnapshot) -> None:
    current = snapshot.band if snapshot.band in BAND_ORDER else "unknown"
    if data.get("workflow"):
        _observe_route(data, snapshot, current)
    if current in {"red", "critical"} and snapshot.source == "app-server":
        windows = _live_windows(snapshot)
        if windows and snapshot.fetched_at > data.get("red_observed_at", 0):
            data["red_windows"] = windows
            data["red_observed_at"] = snapshot.fetched_at
    data.update(current_band=current, quota_source=snapshot.source)
    data["effective_band"] = max([current, data["effective_band"] or current], key=BAND_ORDER.__getitem__)
    if data["policy"]["quota_limit_pp"] is None:
        return
    primary = snapshot.primary
    if snapshot.source not in {"app-server", "cache-fallback", "cache"} or primary is None or primary.resets_at is None:
        data["quota_guard_blocked"] = True
        return
    baseline = data["quota_baseline"]
    if baseline is None:
        data["quota_baseline"] = dict(used=primary.used_percent, resets_at=primary.resets_at)
        data["quota_delta_pp"] = 0
    elif baseline["resets_at"] != primary.resets_at or primary.used_percent < baseline["used"]:
        data["quota_guard_blocked"] = True
    else:
        data["quota_guard_blocked"] = False
        data["quota_delta_pp"] = max(data["quota_delta_pp"] or 0, primary.used_percent - baseline["used"])


def _live_windows(snapshot: QuotaSnapshot) -> dict[str, int] | None:
    now = time.time()
    if (snapshot.source != "app-server" or not math.isfinite(now) or not 1_000_000_000 <= now < 253402300800 or
            type(snapshot.fetched_at) is not int or snapshot.fetched_at < 1_000_000_000 or
            not 0 <= now - snapshot.fetched_at <= 60):
        return None
    windows = {}
    for name in ("primary", "secondary"):
        window = getattr(snapshot, name)
        if window is None:
            if name == "primary":
                return None
            continue
        if window.duration_mins is not None and not _integer(window.duration_mins, 1):
            return None
        if type(window.resets_at) is not int or not now < window.resets_at < 253402300800:
            return None
        windows[name] = window.resets_at
    return windows


def _closing_recovery(data: dict[str, Any], snapshot: QuotaSnapshot) -> bool:
    if (data.get("route_windows") or data.get("workflow") is None or not data.get("independent_review") or
            data["engineering"] != "passed" or data["review"] != "pending" or
            data["effective_band"] not in {"red", "critical"} or
            data["consumed"] != data["policy"]["call_limit"] - 1 or
            data["policy"]["reserve_calls"] < 1 or snapshot.band not in {"green", "yellow"}):
        return False
    windows = _live_windows(snapshot)
    if not windows:
        return False
    if snapshot.fetched_at <= data.get("red_observed_at", 0):
        return False
    previous = data.get("red_windows")
    if previous:
        return (set(previous) == set(windows) and
                all(windows[name] >= reset for name, reset in previous.items()) and
                any(reset <= snapshot.fetched_at and windows[name] > reset
                    for name, reset in previous.items()))
    # Existing schema-1 runs did not retain reset timestamps. Restrict this
    # compatibility path to the already-bound, verified L1 Terra pair.
    if ("red_windows" in data or not (data.get("legacy_red_observed") or
            (data["current_band"] == "red" and data["quota_source"] == "app-server"))):
        return False
    writer = _latest_phase(data, "implementation")
    return (data["workflow"] == "light" and data["task_level"] == "L1" and
            data["consumed"] == data["child_consumed"] == 1 and
            data["policy"]["call_limit"] == 2 and writer is not None and
            writer["role"] == "copilot_terra_worker" and _bound_success(writer) and
            not _latest_phase(data, "final_review"))


def restrictive_window_held(data: dict[str, Any]) -> bool:
    windows = data.get("route_windows") or data.get("red_windows")
    observed = data.get("route_observed_at", data.get("red_observed_at"))
    now = time.time()
    band = _route_band(data)
    return ((band in {"red", "critical"} or (band == "yellow" and data.get("workflow") == "heavy")) and
            type(observed) is int and observed >= 1_000_000_000 and
            math.isfinite(now) and 1_000_000_000 <= observed <= now < 253402300800 and isinstance(windows, dict) and
            "primary" in windows and all(type(reset) is int and now < reset < 253402300800 for reset in windows.values()))


def _recovery_dispatch(data, phase, parent, recovery_evidence_id, candidate_id):
    action = _next_action(data)
    if phase != {"planning": "planning", "implementation": "implementation",
                 "recover_no_candidate": "implementation", "repair_engineering": "implementation",
                 "repair_findings": "implementation", "final_review": "final_review",
                 "recheck": "final_review"}.get(action):
        raise ExecutionDenied("The requested phase does not match the next recovery action")
    if action == "recover_no_candidate":
        if recovery_evidence_id is None or recovery_evidence_id in data["evidence"]:
            raise ExecutionDenied("A new zero-diff, side-effect and resolved-obstacle evidence reference is required")
    elif recovery_evidence_id is not None:
        raise ExecutionDenied("Recovery evidence is only valid for a no-candidate retry")
    if action in {"final_review", "repair_findings", "recheck"}:
        if not candidate_id or candidate_id != data.get("candidate_id"):
            raise ExecutionDenied("The frozen candidate changed or was not identified")
    elif candidate_id is not None:
        raise ExecutionDenied("No candidate may be supplied for this step")
    if action in {"recover_no_candidate", "repair_engineering", "repair_findings", "recheck"}:
        if not parent or parent is not _latest_phase(data, phase):
            raise ExecutionDenied("The original bound session and latest request are required")
    elif parent:
        raise ExecutionDenied("Unexpected continuation before a recovery step")
    return action


def reserve(*, run_id: str, request_id: str, kind: str, category: str, phase: str,
            snapshot: QuotaSnapshot, role: str, model: str, effort: str, level: str, profile: str,
            grant_id: str | None = None, followup_id: str | None = None,
            astra_unavailable: bool = False, read_only: bool = False,
            recovery_evidence_id: str | None = None, candidate_id: str | None = None) -> dict[str, Any]:
    opaque_id(request_id)
    if grant_id is not None:
        opaque_id(grant_id)
    if followup_id is not None:
        opaque_id(followup_id)
    if kind not in {"subagent", "model"} or category not in CATEGORIES or phase not in PHASES:
        raise ExecutionDenied("Invalid call kind, category or phase")
    # Role/config validation happens at the entry point, before any quota override.
    if kind == "subagent":
        if ROLE_CONFIGURATION.get(role) != (model, effort) or category != ("review" if phase == "final_review" else "subagent"):
            raise ExecutionDenied("Subagent configuration or category violates role policy")
        if read_only and role in WRITER_ROLES:
            raise ExecutionDenied("A read-only request cannot reserve a writer")
    elif (role, model, effort, phase) != ("data_model", *DATA_MODEL, "evaluation") or category in {"subagent", "review"}:
        raise ExecutionDenied("Invalid data-plane model configuration")
    with _database() as db:
        data = _load(db, run_id)
        _check_parent(data)
        workflow = data.get("workflow")
        if kind == "subagent" and level == "L3" and data.get("requires_heavy_l3") and workflow != "heavy":
            raise ExecutionDenied("New L3 dispatch requires an explicitly budgeted heavy workflow")
        if workflow and kind == "model":
            raise ExecutionDenied("Use a separate data-plane run for bulk model work")
        identity = dict(kind=kind, category=category, phase=phase, role=role, model=model, effort=effort,
                        level=level, profile=profile, grant_id=grant_id, followup_id=followup_id,
                        astra_unavailable=astra_unavailable, read_only=read_only)
        if data["schema"] == RECOVERY_ROW:
            if grant_id:
                raise ExecutionDenied("A grant cannot change a recovery contract")
            identity.update(recovery_evidence_id=opaque_id(recovery_evidence_id) if recovery_evidence_id is not None else None,
                            candidate_id=opaque_id(candidate_id) if candidate_id is not None else None)
        elif recovery_evidence_id is not None or candidate_id is not None:
            raise ExecutionDenied("This route does not accept recovery evidence")
        prior = next((c for c in data["calls"] if c["request_id"] == request_id), None)
        if prior:
            if any(prior[k] != v for k, v in identity.items()):
                raise ExecutionDenied("Request ID conflicts with an existing reservation")
            return dict(prior, replayed=True)
        if data["status"] != "active":
            raise ExecutionDenied("Run is closed")
        if data["task_level"] not in {None, level} or data["profile"] not in {None, profile}:
            raise ExecutionDenied("Task level and profile are pinned for the run")
        if ("red_windows" not in data and data["current_band"] == "red" and
                data["quota_source"] == "app-server"):
            data["legacy_red_observed"] = True
        recovering_review = (kind == "subagent" and phase == "final_review" and
                             category == "review" and _closing_recovery(data, snapshot))
        _observe_access(db, data, snapshot)
        if kind == "subagent":
            try:
                validate_role(TaskLevel(level), role, phase, Profile(profile), astra_unavailable=astra_unavailable,
                              band=snapshot.band if recovering_review else _route_band(data), workflow=workflow)
            except RoleDenied as exc:
                raise ExecutionDenied(str(exc)) from None
        policy = data["policy"]
        if not policy["call_limit"]:
            raise ExecutionDenied("No model budget: only offline preflight is permitted")
        if data["paused"] and kind == "model":
            raise ExecutionDenied("Repeated blocker: offline diagnosis and new evidence required")
        final = phase == "final_review" and category == "review"
        ceiling = policy["call_limit"] if final else policy["call_limit"] - policy["reserve_calls"]
        if data["consumed"] >= ceiling:
            raise ExecutionDenied("Total call limit or closing reserve reached")
        _check_allowance(data, final=final)
        if kind == "model":
            if snapshot.source not in {"app-server", "cache-fallback", "cache"} or snapshot.band == "unknown":
                raise ExecutionDenied("Bulk model work requires trusted available quota")
            if "offline" not in data["passed"]:
                raise ExecutionDenied("Offline preflight evidence is required before a real model call")
            stage = data["stage"]
            used = sum(c["kind"] == "model" and c["stage"] == stage for c in data["calls"])
            if stage == "batch":
                used -= data["batch_start"]
            if used >= policy[stage + "_calls"]:
                raise ExecutionDenied("Stage call limit reached; checkpoint evidence is required before expansion")
        parent = None
        if followup_id:
            parent = next((c for c in data["calls"] if c["request_id"] == followup_id), None)
            if not parent or parent["outcome"] is None or not parent.get("session_id"):
                raise ExecutionDenied("Follow-up requires a completed bound session")
            if any(c["session_id"] == parent["session_id"] and c["outcome"] in {None, "unknown"} for c in data["calls"]):
                raise ExecutionDenied("Session has an unresolved turn; overlapping follow-ups are forbidden")
            if any(parent[k] != identity[k] for k in ("kind", "role", "model", "effort", "level", "profile", "phase", "category")):
                raise ExecutionDenied("Follow-up cannot change the session role, phase, model or effort")
        # A writing child cannot overlap any unresolved writing child.
        if role in WRITER_ROLES and any(c["role"] in WRITER_ROLES and c["outcome"] in {None, "unknown"} for c in data["calls"]):
            raise ExecutionDenied("An unresolved writing child already owns the writer slot")
        effective = QuotaBand(snapshot.band if recovering_review else _route_band(data))
        fresh_final_review_used = (kind == "subagent" and phase == "final_review" and parent is None and
                                  any(c["kind"] == "subagent" and c["phase"] == "final_review" for c in data["calls"]))
        if kind == "subagent":
            allowed = (desktop_role_allowed(data, effective, role, phase, astra_unavailable) if workflow else
                       _allow_role(TaskLevel(level), effective, role, phase, data["child_consumed"], astra_unavailable, Profile(profile)))
            if workflow not in {"light", "heavy"} and effective is QuotaBand.YELLOW and level in {"L1", "L2"} and read_only:
                allowed = role in {"copilot_scout", "copilot_investigator"} and phase == "exploration" and not data["child_consumed"]
            if fresh_final_review_used:
                allowed = False
        else:
            allowed = effective in {QuotaBand.GREEN, QuotaBand.YELLOW}
        action = None
        if data["schema"] == RECOVERY_ROW:
            action = _recovery_dispatch(data, phase, parent, recovery_evidence_id, candidate_id)
        if workflow:
            if not allowed:
                raise ExecutionDenied("The role, order or quota band does not permit this Desktop call")
            if phase == "planning":
                if _writer_unresolved(data) or (_latest_phase(data, "planning") and not followup_id and
                                                 _latest_phase(data, "planning")["level"] == level):
                    raise ExecutionDenied("Continue the existing planner after its session and writer are resolved")
                _review_capacity(data, astra_unavailable, after_calls=1)
            if phase == "implementation":
                rework_review = _check_write(data, astra_unavailable, child=True, followup=parent)
            if phase == "final_review" and (_writer_unresolved(data) or data["engineering"] != "passed" or
                                             (workflow == "heavy" and not data["plan_evidence"])):
                raise ExecutionDenied("Complete implementation, required planning and engineering verification before review")
            if phase == "final_review" and policy.get("review_rework"):
                reviewer = _latest_phase(data, "final_review")
                if reviewer and (parent is not reviewer or data.get("rework_review_ordinal") != reviewer["ordinal"]):
                    raise ExecutionDenied("Only the original reviewer can recheck after the authorized repair")
        if grant_id:
            authorization = next((g for g in data["grants"] if g["grant_id"] == grant_id), None)
            if not authorization or authorization["phase"] != phase or authorization["category"] != category or authorization["stage"] != data["stage"] or (
                    authorization["remaining"] <= 0 or authorization["expires_at"] <= time.time()):
                raise ExecutionDenied("Grant is missing, expired, exhausted or outside this call scope")
        elif not allowed:
            if fresh_final_review_used:
                raise ExecutionDenied("This run already used its final-review session; recheck with a follow-up of that reviewer session or obtain a bounded user grant")
            raise ExecutionDenied("Route paused or cumulative child cap reached; a bounded user grant is required")
        if grant_id:
            authorization["remaining"] -= 1
        if workflow and phase == "planning":
            data.update(engineering="pending", review="pending", review_after=data["consumed"] + 1, plan_evidence=None)
        if workflow and phase == "implementation":
            if action in {"repair_engineering", "recover_no_candidate"}:
                data["pre_review_used"] = action
                if recovery_evidence_id:
                    data["evidence"].append(recovery_evidence_id)
            if action == "repair_findings":
                data.pop("candidate_id")
            _start_write(data, data["consumed"] + 1, rework_review)
        if workflow and phase == "final_review":
            data["review"] = "pending"
        data.update(task_level=level, profile=profile, consumed=data["consumed"] + 1)
        if kind == "subagent":
            data["child_consumed"] += 1
        entry = dict(request_id=request_id, ordinal=data["consumed"], **identity,
                     child_ordinal=data["child_consumed"] if kind == "subagent" else None,
                     stage=data["stage"], current_band=data["current_band"], effective_band=data["effective_band"],
                     quota_source=snapshot.source, outcome=None, session_id=parent["session_id"] if parent else None,
                     execution_claimed=False, configuration_label="declared")
        if recovering_review or effective.value != data["effective_band"]:
            entry["route_band"] = effective.value
        data["calls"].append(entry)
        _save(db, data)
        return dict(entry, replayed=False)


def claim_model(*, run_id: str, request_id: str) -> bool:
    """Claim spawn once. A crash after claiming stays consumed and is never replayed."""
    with _database() as db:
        data = _load(db, run_id)
        call = next((c for c in data["calls"] if c["request_id"] == opaque_id(request_id)), None)
        if not call or call["kind"] != "model":
            raise ExecutionDenied("No model reservation")
        if call["execution_claimed"] or call["outcome"] is not None:
            return False
        call["execution_claimed"] = True
        call["configuration_label"] = "constructed"
        _save(db, data)
        return True


def complete(*, run_id: str, request_id: str, outcome: str, session_id: str | None = None,
             no_candidate: bool = False) -> dict[str, Any]:
    if outcome not in OUTCOMES:
        raise ExecutionDenied("Invalid call outcome")
    if session_id is not None:
        opaque_id(session_id)
    with _database() as db:
        data = _load(db, run_id)
        _check_parent(data)
        if session_id and data.get("parent_session_id") == session_id:
            raise ExecutionDenied("A child receipt must identify a separate session from the parent")
        call = next((c for c in data["calls"] if c["request_id"] == opaque_id(request_id)), None)
        if not call:
            raise ExecutionDenied("No call reservation found")
        if type(no_candidate) is not bool or (no_candidate and (
                not data["policy"].get("pre_review_recovery") or call["phase"] != "implementation"
                or call["followup_id"] or outcome != "failure" or not session_id)):
            raise ExecutionDenied("No-candidate failure requires a bound initial implementation on the recovery route")
        if call["outcome"] not in {None, "unknown"} and call.get("no_candidate", False) != no_candidate:
            raise ExecutionDenied("Completion conflicts with the original failure receipt")
        resolving_unknown = (data.get("workflow") and call["kind"] == "subagent" and
                             call["outcome"] == "unknown" and outcome != "unknown" and session_id is not None)
        if call["outcome"] is not None and not resolving_unknown:
            if call["outcome"] != outcome or (session_id is not None and session_id != call["session_id"]):
                raise ExecutionDenied("Completion conflicts with the existing receipt")
            return call
        if call["session_id"] and session_id is not None and call["session_id"] != session_id:
            raise ExecutionDenied("Follow-up returned a different session")
        if data["policy"].get("review_rework") and call["followup_id"] and outcome == "success" and not session_id:
            raise ExecutionDenied("Successful rework follow-up must record its actual session ID")
        if session_id and any(c["session_id"] == session_id and c["request_id"] != call["request_id"] for c in data["calls"]) and not call["followup_id"]:
            raise ExecutionDenied("Session is already bound; reserve an explicit follow-up")
        if no_candidate:
            call["no_candidate"] = True
        call.update(outcome=outcome, session_id=session_id or call["session_id"])
        _save(db, data)
        return call


def latest_trace_run_id() -> str | None:
    try:
        with _database(read_only=True) as db:
            for (run_id,) in db.execute("SELECT run_id FROM runs ORDER BY rowid DESC").fetchall():
                data = _load(db, run_id)
                if any(c["kind"] == "subagent" for c in data["calls"]):
                    return run_id
    except ExecutionDenied:
        pass
    return None
