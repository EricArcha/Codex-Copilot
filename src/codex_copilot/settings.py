"""Local Codex-Copilot preferences. Reading a legacy profile migrates it once."""
from __future__ import annotations

import json
from pathlib import Path

from .paths import state_dir

REVIEW_MODELS = ("auto", "sol", "astra")
DEFAULT_REVIEW_MODEL = "auto"
LEGACY_PROFILE_MAP = {"premium": "astra", "conservative": "sol", "balanced": "auto"}


def settings_path() -> Path:
    return state_dir() / "settings.json"


def legacy_profile_path() -> Path:
    return state_dir() / "profile.json"


def _stored_review_model() -> str | None:
    try:
        value = json.loads(settings_path().read_text(encoding="utf-8"))["review_model"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return value if value in REVIEW_MODELS else None


def _legacy_review_model() -> str | None:
    try:
        value = json.loads(legacy_profile_path().read_text(encoding="utf-8"))["profile"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return LEGACY_PROFILE_MAP.get(value) if isinstance(value, str) else None


def active_review_model() -> str:
    """The selected review model; the legacy profile file is migrated and kept."""
    stored = _stored_review_model()
    if stored:
        return stored
    legacy = _legacy_review_model()
    if legacy:
        set_review_model(legacy)
        return legacy
    return DEFAULT_REVIEW_MODEL


def set_review_model(value: str) -> None:
    if value not in REVIEW_MODELS:
        raise ValueError(f"review model must be one of: {', '.join(REVIEW_MODELS)}")
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps({"review_model": value}, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
