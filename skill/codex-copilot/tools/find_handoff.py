"""Read local task and handoff records from a fixed project layout. No writes."""
from __future__ import annotations

import argparse
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess

MAX_BYTES = 64 * 1024
MAX_TASKS = 128
ID = re.compile(r"[A-Za-z0-9_-]+\Z")
POINTER = re.compile(r"Codex Copilot: ([A-Za-z0-9_-]+)\n\Z")
EMPTY = "Codex Copilot:\n"
REMOTE = "Codex Copilot worktree: "


def worktree(root, target):
    root = Path(root).resolve(strict=True)
    target = Path(target).resolve(strict=True)
    def git(folder, *args):
        return subprocess.run(["git", "-C", str(folder), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    try:
        def path(folder, option):
            value = Path(os.fsdecode(git(folder, "rev-parse", option).rstrip(b"\n")))
            return (folder / value).resolve(strict=True)
        top = path(root, "--show-toplevel")
        entries = git(root, "worktree", "list", "--porcelain", "-z").split(b"\0")
        registered = [Path(os.fsdecode(e[9:])).resolve(strict=True) for e in entries
                      if e.startswith(b"worktree ") and Path(os.fsdecode(e[9:])).exists()]
        if (top != root or target not in registered or target == root
                or path(target, "--show-toplevel") != target
                or path(target, "--git-common-dir") != path(root, "--git-common-dir")):
            raise ValueError("not a linked worktree")
        return target
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("cannot verify worktree") from exc


def remote_selection(text):
    if not text.startswith(REMOTE):
        return None
    try:
        value = json.loads(text[len(REMOTE):])
        if (not isinstance(value, list) or len(value) != 2 or
                not all(isinstance(item, str) for item in value) or
                not Path(value[0]).is_absolute() or not ID.fullmatch(value[1])):
            raise ValueError
        return value
    except (ValueError, RecursionError):
        return None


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


def closure_error(lines):
    """Return the first missing closure condition, or None for a closed task."""
    fields = {}
    section = fence = ""
    steps = 0
    unfinished = False
    for line in lines:
        if fence:
            closing = line.rstrip().lstrip(" ")
            if not line.startswith("    ") and closing.startswith(fence) and not closing.strip(fence[0]):
                fence = ""
            continue
        mark = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if mark:
            fence = mark[1]
        elif re.match(r"^##\s", line):
            section = line.strip()
        elif not section:
            if re.match(r"^#{3,}\s", line):
                section = line
                continue
            key, sep, value = line.partition(":")
            name = key.strip()
            if re.match(r"^\s*Acceptance(?:\s*[^\w\s]|\s+v\d|\s*$)", line, re.I):
                name = "Acceptance"
            if name in ("Status", "Closed", "Acceptance", "Level", "Review", "Goal",
                        "Engineering", "Candidate", "Reviewed"):
                fields[name] = value[1:] if (name not in fields and key == name and sep
                                             and value.startswith(" ")) else None
        elif section == "## Steps" and line.startswith("- ["):
            steps += 1
            unfinished |= not line.startswith("- [x] ") or not line[6:].strip()

    if "Closed" in fields:
        if (fields["Closed"] in ("cancelled", "superseded")
                and fields.get("Status", "") not in (None, "ACCEPTED")):
            return None
        return "resolve conflicting Closed or Status fields"
    if fields.get("Status") != "ACCEPTED":
        return "task is not explicitly closed (check Status)"
    if "Acceptance" not in fields:
        return None  # Legacy plan.
    if fields["Acceptance"] != "v1":
        return "use one Acceptance: v1 header"
    if not steps or unfinished or fence:
        return "complete Steps and close code fences"
    if fields.get("Level") not in ("L1", "L2", "L3"):
        return "set one valid Level"
    review = fields.get("Review")
    if review != "required" and not (review == "self" and fields["Level"] == "L1"):
        return "set Review (required for L2/L3)"
    for key in ("Goal", "Engineering"):
        if fields.get(key) != "PASS":
            return f"verify and record one {key}: PASS"
    if review == "required" or "Candidate" in fields or "Reviewed" in fields:
        if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", fields.get("Candidate") or ""):
            return "record the full Candidate tree"
        if fields.get("Reviewed") != fields["Candidate"]:
            return "confirm Reviewed matches Candidate"
    return None


def read_task(path, info, *, parent=None):
    """Validate through EOF, keeping only a preview and closure decision."""
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("invalid record")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    preview = io.StringIO()
    limit = 8192 if info.st_size > MAX_BYTES else MAX_BYTES
    nonblank = False

    def lines():
        nonlocal nonblank
        continuation = False
        while part := stream.readline(MAX_BYTES):
            if "\0" in part:
                raise ValueError("invalid record")
            nonblank |= bool(part.strip())
            preview.write(part[:limit - preview.tell()])
            if not continuation:
                yield part.rstrip("\r\n")
            continuation = not part.endswith(("\n", "\r"))

    fd = os.open(path, flags, dir_fd=parent)
    with os.fdopen(fd, encoding="utf-8-sig", newline="") as stream:
        if not os.path.samestat(info, os.fstat(fd)):
            raise ValueError("record changed")
        if Path(path).name == "spec.md":
            for _ in lines():
                pass
            error = None
        else:
            error = closure_error(lines())
        after = os.fstat(fd)
        if (not os.path.samestat(info, after) or info.st_size != after.st_size
                or info.st_mtime_ns != after.st_mtime_ns):
            raise ValueError("record changed")
    if not nonblank:
        raise ValueError("invalid record")
    if info.st_size > MAX_BYTES:
        preview.write("\n[Preview only; read the task file for the complete record.]")
    return preview.getvalue(), error


def discover(root: Path, selected=None) -> dict:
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
        if selected is None and text.lstrip("\ufeff").startswith(REMOTE.rstrip()):
            try:
                selection = remote_selection(text)
                if selection is None:
                    raise ValueError
                target, task_id = selection
                saved_target = Path(target)
                target = worktree(root, saved_target)
                if target != saved_target:
                    raise ValueError
                result = discover(target, selected=task_id)
                if result.get("status") != "one" or result.get("stale"):
                    raise ValueError
                result["root"] = str(target)
                return result
            except (OSError, ValueError, RuntimeError):
                return {"status": "none", "stale": True}
        if selected is not None:
            pointer = selected
        elif handoff_info and not text.strip():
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
                    if spec_info := inspect_path(spec):
                        if not spec.resolve(strict=True).is_relative_to(root):
                            raise ValueError
                        spec_text, _ = read_task(spec, spec_info)
                        docs.append(spec.relative_to(root).as_posix())
                    if plan_info := inspect_path(plan):
                        if not plan.resolve(strict=True).is_relative_to(root):
                            raise ValueError
                        text, error = read_task(plan, plan_info)
                        docs.append(plan.relative_to(root).as_posix())
                        if error is None:
                            closed_paths.append(docs[-1])
                        else:
                            plans[entry.name] = (plan, docs, text)
                    else:
                        before = len(legacy)
                        add_legacy(folder, docs or None)
                        if docs and len(legacy) == before:
                            legacy[spec] = (spec, docs, spec_text)
    else:
        add_legacy(root)
    if pointer is not None and pointer not in plans:
        stale = True
    choices = [plans[pointer]] if pointer in plans else ([] if selected is not None else list((plans or legacy).values()))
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
