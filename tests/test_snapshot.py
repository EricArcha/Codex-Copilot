"""Exercise the actual Skill entry point against isolated Git repositories."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "skill/codex-copilot/tools/snapshot.py"


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())) / "中文 project"
        self.root.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.git("init", "-q")
        self.task = self.root / ".codex-copilot" / "plan.md"
        self.task.parent.mkdir()
        self.task.write_text("initial")
        (self.root / "removed").write_text("old")
        self.changed = self.root / "tracked"
        self.changed.write_text("old")
        self.git("add", "-A")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgSign=false", "commit", "-qm", "baseline")
        self.index = self.root / ".git/index"

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env)

    def run_tool(self, cwd=None):
        return subprocess.run([sys.executable, "-I", str(TOOL)], env=self.env,
                              cwd=cwd or self.root, text=True, capture_output=True)

    def tree(self):
        result = self.run_tool()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        return result.stdout.strip()

    def test_complete_tree_excludes_task_files_and_preserves_staging(self):
        self.changed.write_text("staged")
        self.git("add", "tracked")
        self.changed.write_text("edited")
        (self.root / "removed").unlink()
        (self.root / "new").write_text("new")
        index = self.index.read_bytes()
        tree = self.tree()
        self.assertEqual(self.git("ls-tree", "-r", "--name-only", tree).splitlines(), [b"new", b"tracked"])
        self.assertEqual(self.git("show", tree + ":tracked"), b"edited")
        self.task.write_text("review in progress")
        (self.task.parent / "other").write_text("ignored task")
        self.assertEqual(self.tree(), tree)
        (self.root / "late").write_text("drift")
        self.assertNotEqual(self.tree(), tree)
        self.assertEqual(self.index.read_bytes(), index)

    def test_force_staged_addition_after_first_commit_uses_worktree(self):
        (self.root / ".gitignore").write_text("*.inc\n")
        (self.root / "skip.inc").write_text("ignored")
        picked = self.root / "picked.inc"
        picked.write_text("staged")
        self.git("add", "-f", "picked.inc")
        self.git("rm", "-q", "removed")
        before = self.index.read_bytes()
        first = self.tree()
        picked.write_text("edited")
        second = self.tree()
        self.assertNotEqual(first, second)
        self.assertEqual(self.git("show", second + ":picked.inc"), b"edited")
        self.assertEqual(self.git("ls-tree", second, "skip.inc", "removed"), b"")
        self.assertEqual(self.index.read_bytes(), before)

    def test_failed_add_or_wrong_directory_never_prints_a_tree(self):
        self.git("init", "-q", "no-head")
        index = self.index.read_bytes()
        for cwd in (self.root, self.task.parent):
            result = self.run_tool(cwd)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertIn("Snapshot failed", result.stderr)
            self.assertEqual(self.index.read_bytes(), index)

    def test_unborn_branch_snapshots_worktree_without_changing_index(self):
        self.git("init", "-q", "no-head")
        root = self.root / "no-head"
        (root / ".gitignore").write_text("ignored\nconfig.ini\n")
        (root / "ignored").write_text("ignored")
        (root / "tracked").write_text("staged")
        subprocess.check_call(["git", "add", "tracked"], cwd=root, env=self.env)
        (root / "config.ini").write_text("staged config")
        subprocess.check_call(["git", "add", "-f", "config.ini"], cwd=root, env=self.env)
        (root / "config.ini").write_text("edited config")
        (root / "tracked").write_text("edited")
        (root / "new").write_text("new")
        (root / ".codex-copilot").mkdir()
        (root / ".codex-copilot" / "plan.md").write_text("excluded")
        index = (root / ".git/index").read_bytes()
        result = self.run_tool(root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        tree = result.stdout.strip()
        names = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", tree],
                                        cwd=root, env=self.env).splitlines()
        self.assertEqual(names, [b".gitignore", b"config.ini", b"new", b"tracked"])
        content = subprocess.check_output(["git", "show", tree + ":tracked"],
                                          cwd=root, env=self.env)
        self.assertEqual(content, b"edited")
        content = subprocess.check_output(["git", "show", tree + ":config.ini"],
                                          cwd=root, env=self.env)
        self.assertEqual(content, b"edited config")
        (root / "config.ini").write_text("changed again")
        later = self.run_tool(root)
        self.assertEqual(later.returncode, 0, later.stderr)
        self.assertNotEqual(later.stdout.strip(), tree)
        self.assertEqual((root / ".git/index").read_bytes(), index)

    def test_unborn_empty_repository(self):
        self.git("init", "-q", "no-head")
        root = self.root / "no-head"
        result = self.run_tool(root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(subprocess.check_output(["git", "ls-tree", result.stdout.strip()],
                                                 cwd=root, env=self.env), b"")
        self.assertFalse((root / ".git/index").exists())

    def test_corrupt_head_ref_never_prints_a_tree(self):
        ref = self.git("symbolic-ref", "HEAD").decode().strip()
        (self.root / ".git" / ref).write_text("corrupt\n")
        index = self.index.read_bytes()
        result = self.run_tool()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Snapshot failed", result.stderr)
        self.assertEqual(self.index.read_bytes(), index)
