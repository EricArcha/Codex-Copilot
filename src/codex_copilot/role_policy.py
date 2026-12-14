"""Pure Copilot role decisions for dispatch preflight and transactional revalidation."""
from __future__ import annotations

from typing import Any

from .model_policy import ROLE_CONFIGURATION, WRITER_ROLES as _WRITER_ROLES
from .routing import Profile, QuotaBand, TaskLevel

_KNOWN_ROLES = ROLE_CONFIGURATION.keys()


class RoleDenied(ValueError):
    """A structural policy violation, never overridable by a grant."""


def _valid_role_phase(level: TaskLevel, role: str, phase: str) -> bool:
    if role in {"copilot_scout", "copilot_investigator"}:
        return phase == "exploration"
    if role == "copilot_worker":
        return level is not TaskLevel.L3 and phase == "implementation"
    if role == "copilot_terra_worker":
        return level is TaskLevel.L1 and phase == "implementation"
    return phase == "final_review"


def _allow_role(
    level: TaskLevel, band: QuotaBand, role: str, phase: str, count: int, astra_unavailable: bool, profile: Profile
) -> bool:
    if not _valid_role_phase(level, role, phase):
        return False
    if level is TaskLevel.L0 or band in {QuotaBand.RED, QuotaBand.CRITICAL}:
        return False
    if level is TaskLevel.L3:
        if band is QuotaBand.GREEN:
            if role in {"copilot_scout", "copilot_investigator"}:
                return count == 0
            if role == "copilot_final_reviewer" and profile is not Profile.PREMIUM:
                return count <= 1
            if role == "copilot_astra_final_reviewer" and profile is Profile.PREMIUM:
                return count <= 1
            return role == "copilot_reviewer" and astra_unavailable and profile is Profile.PREMIUM and count <= 1
        if band is QuotaBand.YELLOW:
            return count == 0 and (
                (role == "copilot_final_reviewer" and profile is not Profile.PREMIUM)
                or (role == "copilot_astra_final_reviewer" and profile is Profile.PREMIUM)
                or (role == "copilot_reviewer" and astra_unavailable and profile is Profile.PREMIUM)
            )
        if band is QuotaBand.UNKNOWN:
            return count == 0 and role == "copilot_reviewer"
        return False
    # L1/L2 reserve the final slot for the standard independent reviewer.
    if band is QuotaBand.GREEN:
        if role == "copilot_reviewer":
            return count < 2
        return role in {"copilot_scout", "copilot_investigator", *_WRITER_ROLES} and count == 0
    return count == 0 and role == "copilot_reviewer"


def validate_role(level: TaskLevel, role: str, phase: str, profile: Profile,
                  *, astra_unavailable: bool = False, band: str | None = None,
                  workflow: str | None = None) -> None:
    if role == "copilot_planner" or (role == "copilot_terra_worker" and level in {TaskLevel.L2, TaskLevel.L3}):
        expected = "planning" if role == "copilot_planner" else "implementation"
        if workflow == "heavy" and level in {TaskLevel.L2, TaskLevel.L3} and phase == expected:
            return
        raise RoleDenied("This role and phase require a heavy run")
    if workflow == "light" and level is TaskLevel.L0 and role == "copilot_reviewer" and phase == "final_review":
        return
    if role not in _KNOWN_ROLES or level is TaskLevel.L0 or not _valid_role_phase(level, role, phase):
        raise RoleDenied("Role and phase violate the task policy; grants cannot override this")
    if level is not TaskLevel.L3 and role in {"copilot_final_reviewer", "copilot_astra_final_reviewer"}:
        raise RoleDenied("Reserved final-review roles require L3")
    if role == "copilot_final_reviewer" and profile is Profile.PREMIUM:
        raise RoleDenied("Premium L3 uses its dedicated final reviewer")
    if level is TaskLevel.L3 and role == "copilot_reviewer" and not (
            band == "unknown" or (profile is Profile.PREMIUM and astra_unavailable)):
        raise RoleDenied("L3 standard reviewer is only an unknown-route or premium fallback")


def final_role(level: TaskLevel, profile: Profile, astra_unavailable: bool = False) -> str:
    if level is not TaskLevel.L3 or (profile is Profile.PREMIUM and astra_unavailable):
        return "copilot_reviewer"
    return "copilot_astra_final_reviewer" if profile is Profile.PREMIUM else "copilot_final_reviewer"


def desktop_role_allowed(data: dict[str, Any], band: QuotaBand, role: str, phase: str,
                         astra_unavailable: bool, *, after_calls: int = 0) -> bool:
    level, profile = TaskLevel(data["task_level"]), Profile(data["profile"])
    count, workflow = data["child_consumed"], data["workflow"]
    if workflow == "heavy":
        if band is not QuotaBand.GREEN:
            return False
        rework = data["policy"].get("review_rework")
        if phase == "planning":
            return role == "copilot_planner" and count < (1 if rework else 2)
        if phase == "implementation":
            if role != "copilot_terra_worker" or rework == "parent":
                return False
            if count == 1:
                return True
            if rework != "terra":
                return False
            if data["policy"].get("pre_review_recovery"):
                return (count == 2 and not data.get("pre_review_used")) or (
                    data["review"] == "failed" and not data.get("rework_review_ordinal"))
            # The optional pre-review fix shifts the first verdict by one call.
            if data["policy"].get("engineering_rework") and count == 2:
                return data["engineering"] == "failed" and not data.get("engineering_rework_used")
            return count == 3 + int(bool(data.get("engineering_rework_used")))
        cap = data["policy"]["worst_calls"] if rework else 3
        return (phase == "final_review" and role == final_role(level, profile, astra_unavailable)
                and count + after_calls < cap)
    if workflow == "light":
        if data["policy"].get("light_review_rework") and band is QuotaBand.GREEN:
            if phase == "implementation":
                return role == "copilot_terra_worker" and (count == 0 or (
                    count == 2 and data["review"] == "failed" and not data.get("rework_review_ordinal")))
            return phase == "final_review" and role == "copilot_reviewer" and count + after_calls < 4
        if data["policy"].get("light_review_rework") and (count != 1 or band is not QuotaBand.YELLOW):
            return False
        if phase == "implementation":
            return level is TaskLevel.L1 and role == "copilot_terra_worker" and count == 0 and band in {QuotaBand.GREEN, QuotaBand.YELLOW}
        if phase == "final_review" and role == "copilot_reviewer" and data["independent_review"]:
            if band is QuotaBand.GREEN:
                return count < 2
            if band is QuotaBand.YELLOW:
                if level is TaskLevel.L0:
                    return count == 0
                return count == 1 and any(call["role"] == "copilot_terra_worker" and
                                          call["outcome"] == "success" and call["session_id"] for call in data["calls"])
            return band is QuotaBand.UNKNOWN and count == 0
        return False
    return _allow_role(level, band, role, phase, count, astra_unavailable, profile)
