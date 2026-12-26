"""Manage the local handoff marker and archive explicitly closed tasks."""
import argparse
from contextlib import ExitStack
from datetime import date
import os
import secrets
import stat
import sys

from find_handoff import EMPTY, ID, POINTER, closed, read_checked

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def directory(name, parent):
    return os.open(name, DIR_FLAGS, dir_fd=parent)


def record(name, parent, *, allow_blank=False, strip_bom=False):
    try:
        info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return None, None
    return info, read_checked(name, info, parent=parent, strip_bom=strip_bom, allow_blank=allow_blank)


def archive_directory(tasks):
    variants = [name for name in os.listdir(tasks) if name.casefold() == "archive"]
    if variants and variants != ["archive"]:
        raise ValueError("ambiguous archive directory")
    if not variants:
        os.mkdir("archive", dir_fd=tasks)
    return directory("archive", tasks)


def bound(parent, name, fd):
    info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if not stat.S_ISDIR(info.st_mode) or not os.path.samestat(info, os.fstat(fd)):
        raise ValueError("directory changed")


def write_handoff(parent, name, info, text):
    temp = ".codex-copilot-" + secrets.token_hex(12)
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(text.encode("utf-8"))
        if info is None:
            os.link(temp, name, src_dir_fd=parent, dst_dir_fd=parent, follow_symlinks=False)
        else:
            current = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if (not stat.S_ISREG(current.st_mode) or current.st_nlink != 1
                    or not os.path.samestat(info, current)
                    or current.st_size != info.st_size or current.st_mtime_ns != info.st_mtime_ns):
                raise ValueError("handoff changed")
            os.replace(temp, name, src_dir_fd=parent, dst_dir_fd=parent)
    finally:
        try:
            os.unlink(temp, dir_fd=parent)
        except FileNotFoundError:
            pass


def main(action, task_id):
    if not ID.fullmatch(task_id) or task_id.casefold() == "archive":
        raise ValueError("invalid task id")
    with ExitStack() as stack:
        def opened(name, parent=None):
            fd = os.open(name, DIR_FLAGS, dir_fd=parent)
            stack.callback(os.close, fd)
            return fd

        root = opened(".")
        local = opened(".codex-copilot", root)
        tasks = opened("tasks", local)
        if task_id not in os.listdir(tasks):
            raise ValueError("task id case does not match")
        task = opened(task_id, tasks)
        _, plan = record("plan.md", task, strip_bom=True)
        if plan is None:
            raise ValueError("task does not exist")
        info, text = record("handoff.md", local, allow_blank=True)
        selection = f"Codex Copilot: {task_id}\n"
        today = date.today().isoformat()

        def check_parents():
            bound(root, ".codex-copilot", local)
            bound(local, "tasks", tasks)

        if action == "handoff":
            if closed(plan):
                raise ValueError("task is closed")
            check_parents()
            if text is not None and not POINTER.fullmatch(text) and text != EMPTY:
                archive = archive_directory(tasks)
                stack.callback(os.close, archive)
                bound(tasks, "archive", archive)
                write_handoff(archive, f"{today}-handoff.md", None, text)
            check_parents()
            write_handoff(local, "handoff.md", info, selection)
            return
        if not closed(plan):
            raise ValueError("task is not explicitly closed")
        check_parents()
        archive = archive_directory(tasks)
        stack.callback(os.close, archive)
        bound(tasks, "archive", archive)
        bound(tasks, task_id, task)
        target = f"{today}-{task_id}"
        os.mkdir(target, dir_fd=archive)
        try:
            check_parents()
            bound(tasks, "archive", archive)
            os.rename(task_id, target, src_dir_fd=tasks, dst_dir_fd=archive)
        except (OSError, ValueError):
            os.rmdir(target, dir_fd=archive)
            raise
        if text == selection:
            try:
                check_parents()
                write_handoff(local, "handoff.md", info, EMPTY)
            except (OSError, ValueError) as exc:
                raise ValueError(f"moved to .codex-copilot/tasks/archive/{target}; selection clear incomplete: {exc}") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("handoff", "archive"))
    parser.add_argument("id")
    args = parser.parse_args()
    try:
        main(args.action, args.id)
    except (OSError, ValueError) as exc:
        print(f"task: {exc}", file=sys.stderr)
        sys.exit(1)
