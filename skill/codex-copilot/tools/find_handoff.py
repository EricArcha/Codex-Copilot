"""Read one local handoff from a fixed project layout. No writes or network."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat

MAX_BYTES = 64 * 1024
MAX_TASKS = 128


def inspect_path(path: Path, *, directory: bool = False) -> os.stat_result | None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError
    return info


def discover(root: Path) -> dict:
    """Refuse partial discovery and ties instead of selecting by modification time."""
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError
    found = {}

    documents = {}

    def collect(folder: Path, task=False) -> None:
        paired = []
        if task:
            for name in ("spec.md", "plan.md"):
                path = folder / name
                info = inspect_path(path)
                if info is not None:
                    if not 0 < info.st_size <= MAX_BYTES or not path.resolve(strict=True).is_relative_to(root):
                        raise ValueError
                    paired.append((path, info))
        handoff = False
        for name in ("handoff.md", "HANDOFF.md"):
            path = folder / name
            info = inspect_path(path)
            if info is not None:
                # Both spellings may identify the same file on Windows or macOS.
                handoff = True
                found.setdefault((info.st_dev, info.st_ino), (path, info))

        if paired:
            # One task is one choice even if a handoff also exists.
            documents[folder] = [p.relative_to(root).as_posix() for p, _ in paired]
            if not handoff:
                path, info = paired[-1]
                found[(info.st_dev, info.st_ino)] = (path, info)

    collect(root)
    local = root / ".codex-copilot"
    if inspect_path(local, directory=True):
        collect(local)
        tasks = local / "tasks"
        if inspect_path(tasks, directory=True):
            with os.scandir(tasks) as entries:
                for index, entry in enumerate(entries):
                    if index >= MAX_TASKS:
                        raise ValueError
                    if entry.name != "archive" and re.fullmatch(r"[A-Za-z0-9_-]+", entry.name):
                        folder = tasks / entry.name
                        if inspect_path(folder, directory=True):
                            collect(folder, task=True)
    if not found:
        return {"status": "none"}
    if len(found) > 1:
        return {"status": "multiple", "paths": sorted(p.relative_to(root).as_posix() for p, _ in found.values())}
    path, info = next(iter(found.values()))
    if info.st_size > MAX_BYTES or not path.resolve(strict=True).is_relative_to(root):
        raise ValueError
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise ValueError
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or b"\x00" in data:
        raise ValueError
    text = data.decode("utf-8-sig")
    if not text.strip():
        raise ValueError
    result = {"status": "one", "path": path.relative_to(root).as_posix(), "untrusted_text": text}
    if path.parent in documents:
        result["task_documents"] = documents[path.parent]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    try:
        result = discover(parser.parse_args().repo)
    except (OSError, RuntimeError, ValueError):
        result = {"status": "unavailable"}
    print(json.dumps(result, ensure_ascii=True))
