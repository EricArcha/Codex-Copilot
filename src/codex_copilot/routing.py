from __future__ import annotations

from enum import Enum


class QuotaBand(str, Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


# Each usage window is classified by its own duration. A five-hour window gains
# more room per percentage point than a weekly window.
PRIMARY_WINDOW_MINUTES = 300
SECONDARY_WINDOW_MINUTES = 10080
WINDOW_THRESHOLDS = {PRIMARY_WINDOW_MINUTES: (50, 30), SECONDARY_WINDOW_MINUTES: (35, 20)}
DEFAULT_WINDOW_MINUTES = PRIMARY_WINDOW_MINUTES

# The user-facing outcome. Red keeps its own runtime behavior but reads as stop.
BAND_LABELS = {
    "green": "enough",
    "yellow": "tight",
    "red": "stop",
    "critical": "stop",
    "unknown": "unknown",
}


# Plan classes decide which review roles a plan may use. A Pro plan (including
# variants such as Pro Lite) gets the full-Astra path; every other plan uses Sol.
FULL_ASTRA = "full_astra"
STANDARD = "standard"
# Values from openai/codex app-server-protocol PlanType (checked 2026-12-15).
FULL_ASTRA_PLAN_TYPES = {"pro", "prolite", "promax"}
ASTRA_REVIEW_ROLES = {"review": "copilot_astra_reviewer", "final_review": "copilot_astra_final_reviewer"}
SOL_REVIEW_ROLES = {"review": "copilot_reviewer", "final_review": "copilot_reviewer"}


def plan_class(plan_type: str | None) -> str:
    """Classify a plan by its reported type; underscores and dashes are ignored."""
    normalized = (plan_type if isinstance(plan_type, str) else "").lower().replace("_", "").replace("-", "")
    return FULL_ASTRA if normalized in FULL_ASTRA_PLAN_TYPES else STANDARD


def review_roles(plan_type: str | None, review_model: str) -> dict[str, str]:
    """Pick the review role pair for the selected review model and plan class."""
    use_astra = review_model == "astra" or (review_model == "auto" and plan_class(plan_type) == FULL_ASTRA)
    return dict(ASTRA_REVIEW_ROLES if use_astra else SOL_REVIEW_ROLES)


def _window_thresholds(duration_mins: int | None) -> tuple[int, int]:
    """The green and yellow lines for one window; an unknown duration counts as five hours."""
    return WINDOW_THRESHOLDS.get(duration_mins, WINDOW_THRESHOLDS[DEFAULT_WINDOW_MINUTES])


def band_label(band: str) -> str:
    """The single user-facing outcome for a band: enough, tight or stop."""
    return BAND_LABELS.get(band, "unknown")


def band_for_windows(
    primary_remaining: float | None,
    secondary_remaining: float | None,
    *,
    reached: bool = False,
    spend_control_reached: bool = False,
    primary_minutes: int | None = PRIMARY_WINDOW_MINUTES,
    secondary_minutes: int | None = SECONDARY_WINDOW_MINUTES,
) -> QuotaBand:
    """Classify collaboration capacity; each window keeps its own duration's thresholds.

    ``primary_minutes`` and ``secondary_minutes`` default to the usual five-hour and
    weekly windows. Pass ``None`` when a duration is unknown; it is then read as a
    five-hour window.
    """
    if reached or spend_control_reached:
        return QuotaBand.CRITICAL
    if primary_remaining is None:
        return QuotaBand.UNKNOWN
    primary_green, primary_yellow = _window_thresholds(primary_minutes)
    # Under 10 is stop, and a window under its yellow line is red. Red keeps its
    # existing runtime behavior; only the thresholds are per window.
    if primary_remaining < 10:
        return QuotaBand.CRITICAL
    if secondary_remaining is None:
        # Some plans expose only one applicable usage window, weekly or five-hour.
        if primary_remaining >= primary_green:
            return QuotaBand.GREEN
        return QuotaBand.YELLOW if primary_remaining >= primary_yellow else QuotaBand.RED
    secondary_green, secondary_yellow = _window_thresholds(secondary_minutes)
    if secondary_remaining < 10:
        return QuotaBand.CRITICAL
    if primary_remaining < primary_yellow or secondary_remaining < secondary_yellow:
        return QuotaBand.RED
    # Green is the standard two-read-only-child budget. Yellow is guarded and
    # reserves its single slot for review.
    if primary_remaining >= primary_green and secondary_remaining >= secondary_green:
        return QuotaBand.GREEN
    return QuotaBand.YELLOW
