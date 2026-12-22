"""Account-scoped review preferences. Leave unowned legacy values untouched."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import tempfile

from .paths import state_dir

REVIEW_MODELS = ("auto", "sol", "astra")
DEFAULT_REVIEW_MODEL = "auto"


def settings_path() -> Path:
    return state_dir() / "settings.json"


def _read(path: Path) -> dict:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return {}
    if not stat.S_ISREG(mode):
        raise ValueError("settings file is not a regular file")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("review_models_by_account", {}), dict):
        raise ValueError("unrecognized review model settings")
    return data


def active_review_model(scope: str | None) -> str:
    if scope:
        try:
            value = _read(settings_path()).get("review_models_by_account", {}).get(scope)
            if value in REVIEW_MODELS:
                return value
        except (OSError, ValueError):
            pass
    return DEFAULT_REVIEW_MODEL


def set_review_model(value: str, scope: str) -> None:
    if not scope or value not in REVIEW_MODELS:
        raise ValueError("a verified account and valid review model are required")
    import fcntl

    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Lock the stable parent across read/modify/replace, not the replaced inode.
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        data = _read(path)
        models = data.setdefault("review_models_by_account", {})
        if value == DEFAULT_REVIEW_MODEL:
            if scope not in models:
                return
            del models[scope]
        else:
            models[scope] = value
        _write_settings(path, data)
    finally:
        os.close(directory)


def _write_settings(path: Path, data: dict) -> None:
    fd, name = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
            stream.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
