"""Read local task and handoff records from a fixed project layout. No writes."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat

MAX_BYTES = 64 * 1024
MAX_TASKS = 128
ID = re.compile(r"[A-Za-z0-9_-]+\Z")
POINTER = re.compile(r"Codex Copilot: ([A-Za-z0-9_-]+)\n\Z")
EMPTY = "Codex Copilot:\n"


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


def read_record(path: Path, root: Path, *, strip_bom=True, allow_blank=False) -> str:
    info = inspect_path(path)
    if info is None or not path.resolve(strict=True).is_relative_to(root):
        raise ValueError
    return read_checked(path, info, strip_bom=strip_bom, allow_blank=allow_blank)


def read_checked(path, info, *, parent=None, strip_bom=True, allow_blank=False):
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_BYTES:
        raise ValueError("invalid record")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags, dir_fd=parent), "rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise ValueError
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or b"\x00" in data:
        raise ValueError
    text = data.decode("utf-8-sig" if strip_bom else "utf-8")
    if not allow_blank and not text.strip():
        raise ValueError
    return text


def closed(text: str) -> bool:
    header = re.split(r"(?m)^#{2,}\s", text, maxsplit=1)[0]
    lines = header.splitlines()
    statuses = [line for line in lines if line.startswith("Status:")]
    closures = [line for line in lines if line.startswith("Closed:")]
    if len(statuses) > 1 or len(closures) > 1:
        return False
    if statuses == ["Status: ACCEPTED"]:
        return not closures
    return closures in (["Closed: cancelled"], ["Closed: superseded"])


def discover(root: Path) -> dict:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError
    local = root / ".codex-copilot"
    plans, legacy, closed_paths = {}, {}, []
    pointer, stale = None, False

    def add_legacy(folder: Path, documents=None):
        for name in ("handoff.md", "HANDOFF.md"):
            path = folder / name
            info = inspect_path(path)
            if info is not None:
                legacy.setdefault((info.st_dev, info.st_ino), (path, documents, None))

    if inspect_path(local, directory=True):
        handoff = local / "handoff.md"
        handoff_info = inspect_path(handoff)
        text = read_record(handoff, root, strip_bom=False, allow_blank=True) if handoff_info else ""
        match = POINTER.fullmatch(text)
        if handoff_info and not text.strip():
            stale = True
        elif match:
            pointer = match.group(1)
        elif text.lstrip("\ufeff").startswith("Codex Copilot:"):
            stale = text != EMPTY
        else:
            add_legacy(local)
        tasks = local / "tasks"
        if inspect_path(tasks, directory=True):
            with os.scandir(tasks) as entries:
                for index, entry in enumerate(entries):
                    if index >= MAX_TASKS:
                        raise ValueError
                    if entry.name.casefold() == "archive" or not ID.fullmatch(entry.name):
                        continue
                    folder = tasks / entry.name
                    if not inspect_path(folder, directory=True):
                        continue
                    spec, plan = folder / "spec.md", folder / "plan.md"
                    docs = []
                    if inspect_path(spec) is not None:
                        read_record(spec, root)
                        docs.append(spec.relative_to(root).as_posix())
                    if inspect_path(plan) is not None:
                        text = read_record(plan, root)
                        docs.append(plan.relative_to(root).as_posix())
                        if closed(text):
                            closed_paths.append(docs[-1])
                        else:
                            plans[entry.name] = (plan, docs, text)
                    else:
                        before = len(legacy)
                        add_legacy(folder, docs or None)
                        if docs and len(legacy) == before:
                            legacy[spec] = (spec, docs, None)
    else:
        add_legacy(root)
    if pointer is not None and pointer not in plans:
        stale = True
    choices = [plans[pointer]] if pointer in plans else list((plans or legacy).values())
    if not choices:
        result = {"status": "none"}
    elif len(choices) > 1:
        paths = sorted(path.relative_to(root).as_posix() for path, _, _ in choices)
        result = {"status": "multiple", "paths": paths}
    else:
        path, docs, text = choices[0]
        result = {"status": "one", "path": path.relative_to(root).as_posix(),
                  "untrusted_text": text or read_record(path, root)}
        if docs:
            result["task_documents"] = docs
    if stale:
        result["stale"] = True
    if closed_paths:
        result["closed_paths"] = sorted(closed_paths)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    try:
        result = discover(parser.parse_args().repo)
    except (OSError, RuntimeError, ValueError):
        result = {"status": "unavailable"}
    print(json.dumps(result, ensure_ascii=True))
