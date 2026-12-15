"""Local Codex-Copilot preferences. Reading a legacy profile migrates it once."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import sys
import tempfile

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
        path = settings_path()
        if not stat.S_ISREG(path.lstat().st_mode):
            return None
        value = json.loads(path.read_text(encoding="utf-8"))["review_model"]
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
    path = settings_path()
    try:
        path.lstat()
    except FileNotFoundError:
        if legacy:
            try:
                _write_settings(path, {"review_model": legacy}, create_only=True)
            except FileExistsError:
                return _stored_review_model() or legacy
            except OSError:
                print("warning: could not migrate review model settings", file=sys.stderr)
    except OSError:
        print("warning: cannot inspect review model settings", file=sys.stderr)
    else:
        print("warning: preserved unrecognized review model settings", file=sys.stderr)
    return legacy or DEFAULT_REVIEW_MODEL


def set_review_model(value: str) -> None:
    if value not in REVIEW_MODELS:
        raise ValueError(f"review model must be one of: {', '.join(REVIEW_MODELS)}")
    path = settings_path()
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        data = {}
    else:
        if not stat.S_ISREG(mode):
            raise ValueError("settings file is not a regular file")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeError) as exc:
            raise ValueError("settings file is not a JSON object") from exc
        if not isinstance(data, dict):
            raise ValueError("settings file is not a JSON object")
    data["review_model"] = value
    _write_settings(path, data)


def _write_settings(path: Path, data: dict, *, create_only: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
            stream.write("\n")
        if create_only:
            os.link(temporary, path)
        else:
            temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
