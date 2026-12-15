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
        git("read-tree", "HEAD")
        git("rm", "-r", "--cached", "--quiet", "--ignore-unmatch", "--", ".codex-copilot")
        git("add", "-A", "--", ".", ":(exclude).codex-copilot")
        return git("write-tree").decode("ascii").strip()


if __name__ == "__main__":
    try:
        tree = snapshot()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Snapshot failed: {error}")
    print(tree)
