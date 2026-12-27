"""Print a complete review tree from the project root without changing the real index."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile


def snapshot() -> str:
    with tempfile.TemporaryDirectory(prefix="copilot-index-") as folder:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(folder).resolve() / "index"))

        def git(*args: str) -> bytes:
            return subprocess.check_output(["git", *args], env=env, stdin=subprocess.DEVNULL)

        if git("rev-parse", "--show-prefix").strip():
            raise ValueError("Run from the project root")
        try:
            subprocess.run(["git", "read-tree", "HEAD"], env=env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        except subprocess.CalledProcessError:
            ref = git("symbolic-ref", "-q", "HEAD").strip()
            try:
                refs = git("show-ref").splitlines()
            except subprocess.CalledProcessError as error:
                if error.returncode != 1:
                    raise
                refs = []
            if any(line.split(b" ", 1)[-1] == ref for line in refs):
                raise
            git("read-tree", "--empty")
        # Include force-added paths on every branch before refreshing working contents.
        entries = subprocess.check_output(["git", "ls-files", "--stage", "-z"],
                                          stdin=subprocess.DEVNULL)
        subprocess.run(["git", "update-index", "-z", "--index-info"], env=env,
                       input=entries, check=True)
        git("rm", "-r", "--cached", "--quiet", "--ignore-unmatch", "--", ".codex-copilot")
        git("add", "-A", "--", ".", ":(exclude).codex-copilot")
        return git("write-tree").decode("ascii").strip()


if __name__ == "__main__":
    try:
        tree = snapshot()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Snapshot failed: {error}")
    print(tree)
