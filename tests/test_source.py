import importlib.util
from pathlib import Path
import tempfile
import subprocess
from unittest.mock import patch
import unittest

spec = importlib.util.spec_from_file_location("check_source", Path(__file__).parents[1] / "scripts" / "check_source.py")
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)

ROOT = Path(__file__).parents[1]


class SourceChecks(unittest.TestCase):
    def test_source_fence_rejects_private_product_additions(self):
        for output in ("?? src/private-notes.txt\n", " M skill/codex-copilot/SKILL.md\n"):
            with self.subTest(output=output), patch.object(source.subprocess, "run", side_effect=[
                subprocess.CompletedProcess([], 0, output, ""), subprocess.CompletedProcess([], 0, "", "")
            ]):
                with self.assertRaisesRegex(ValueError, "uncommitted or untracked") as caught:
                    source.check_product_tree(Path("."))
                self.assertNotIn("private-notes", str(caught.exception))
        with patch.object(source.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")):
            source.check_product_tree(Path("."))

    def test_source_fence_rejects_ignored_credentials(self):
        clean = subprocess.CompletedProcess([], 0, "", "")
        for content, rejected in [("src/.env\0", True), ("src/private.key\0", True),
                                  ("src/__pycache__/quota.pyc\0", False)]:
            with self.subTest(rejected=rejected), patch.object(source.subprocess, "run", side_effect=[
                clean, subprocess.CompletedProcess([], 0, content, "")
            ]):
                if rejected:
                    with self.assertRaisesRegex(ValueError, "ignored non-runtime"):
                        source.check_product_tree(Path("."))
                else:
                    source.check_product_tree(Path("."))

    def test_real_git_ignored_product_secret_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            subprocess.run(["git", "init", "--quiet"], cwd=root, check=True, capture_output=True)
            (root / ".gitignore").write_text(".env\n*.key\n*.pyc\n")
            (root / "src").mkdir()
            (root / "src" / "generated.pyc").write_bytes(b"bytecode")
            source.check_product_tree(root)
            for name in (".env", "private.key"):
                path = root / "src" / name
                path.write_text("private-token")
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "ignored non-runtime") as caught:
                    source.check_product_tree(root)
                self.assertNotIn(name, str(caught.exception))
                path.unlink()

    def test_real_git_npm_and_package_states(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def git(*args):
                return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
            git("init", "--quiet")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.invalid")
            (root / "npm").mkdir()
            (root / "npm" / "codex-copilot.js").write_text("original")
            (root / "package.json").write_text("original")
            (root / ".gitignore").write_text("npm/ignored.txt\n")
            git("add", ".")
            git("commit", "--quiet", "-m", "fixture")
            source.check_product_tree(root)
            for name in ("npm/codex-copilot.js", "package.json"):
                path = root / name
                path.write_text("changed")
                with self.subTest(name=name, state="modified"), self.assertRaises(ValueError):
                    source.check_product_tree(root)
                git("add", name)
                with self.subTest(name=name, state="staged"), self.assertRaises(ValueError):
                    source.check_product_tree(root)
                path.write_text("original")
                git("add", name)
            for name in ("npm/new.txt", "npm/ignored.txt"):
                path = root / name
                path.write_text("new")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    source.check_product_tree(root)
                path.unlink()
            source.check_product_tree(root)

    def test_current_metadata_matches(self):
        from codex_copilot import VERSION
        self.assertEqual(source.validate(ROOT), VERSION)

    def test_rejects_mismatch_and_missing_notes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "VERSION").write_text("1.0.0\n")
            (root / "pyproject.toml").write_text('[project]\nversion = "1.0.1"\n')
            (root / "CHANGELOG.md").write_text("## [1.0.0] - 2026-10-02\n")
            with self.assertRaisesRegex(ValueError, "pyproject"):
                source.validate(root)
            (root / "pyproject.toml").write_text('[project]\nversion = "1.0.0"\n')
            (root / "CHANGELOG.md").write_text("no entry")
            with self.assertRaisesRegex(ValueError, "CHANGELOG"):
                source.validate(root)
            (root / "CHANGELOG.md").write_text("## [1.0.0] - 2026-10-02\n")
            (root / "package.json").write_text('{"version": "1.0.1"}\n')
            with self.assertRaisesRegex(ValueError, "package.json"):
                source.validate(root)
            (root / "package.json").write_text('{"version": "1.0.0"}\n')
            self.assertEqual(source.validate(root), "1.0.0")

    def test_committed_source_check_runs_only_when_requested(self):
        for args in ([], ["--committed"]):
            with self.subTest(args=args), patch("sys.argv", ["check_source.py", *args]), \
                    patch.object(source, "check_product_tree") as check, \
                    patch.object(source, "check_budgets"), patch("builtins.print"):
                source.main()
                self.assertEqual(check.call_count, int(bool(args)))


FIXTURE_CLI = """\
import argparse


def _parser():
    parser = argparse.ArgumentParser(prog="fixture")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("install")
    set_parser = sub.add_parser("set")
    nested = set_parser.add_subparsers(dest="setting", required=True)
    nested.add_parser("review-model")
    sub.add_parser("_hidden")
    return parser
"""


class BudgetTests(unittest.TestCase):
    def fixture(self, root: Path) -> None:
        skill = root / "skill" / "codex-copilot"
        (skill / "references").mkdir(parents=True)
        (skill / "SKILL.md").write_text("one two three\n")
        (skill / "references" / "a.md").write_text("four five\n")
        (root / "src" / "codex_copilot").mkdir(parents=True)
        (root / "src" / "codex_copilot" / "cli.py").write_text(FIXTURE_CLI)
        (root / "src" / "mod.py").write_text("first\nsecond\n")
        (root / "agents").mkdir()
        for name in ("one.toml", "two.toml"):
            (root / "agents" / name).write_text("")

    def test_measures_fixture_tree(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            self.assertEqual(source.skill_words(root), 5)
            self.assertEqual(source.source_lines(root), len(FIXTURE_CLI.splitlines()) + 2)
            self.assertEqual(source.role_count(root), 2)
            self.assertEqual(source.public_commands(root), {"install", "set"})
            source.check_budgets(root)

    def test_unreadable_commands_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            (root / "src" / "codex_copilot" / "cli.py").write_text("import argparse\n")
            with self.assertRaisesRegex(ValueError, "public CLI commands"):
                source.public_commands(root)

    def test_current_tree_within_budgets(self):
        source.check_budgets(ROOT)

    def test_lowered_budgets_fail(self):
        measured = {
            "SKILL_WORD_BUDGET": source.skill_words(ROOT),
            "SOURCE_LINE_BUDGET": source.source_lines(ROOT),
            "ROLE_BUDGET": source.role_count(ROOT),
            "COMMAND_BUDGET": len(source.public_commands(ROOT)),
        }
        messages = {
            "SKILL_WORD_BUDGET": "Skill words budget exceeded",
            "SOURCE_LINE_BUDGET": "source lines budget exceeded",
            "ROLE_BUDGET": "managed roles budget exceeded",
            "COMMAND_BUDGET": "public commands budget exceeded",
        }
        for name, value in measured.items():
            with self.subTest(name=name), patch.object(source, name, value - 1), \
                    self.assertRaisesRegex(ValueError, messages[name]):
                source.check_budgets(ROOT)

    def test_lowered_budget_copy_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            (root / "VERSION").write_text("1.0.0\n")
            (root / "pyproject.toml").write_text('[project]\nversion = "1.0.0"\n')
            (root / "CHANGELOG.md").write_text("## [1.0.0] - 2026-12-14\n")
            (root / "package.json").write_text('{"version": "1.0.0"}\n')
            (root / "scripts").mkdir()
            script = (ROOT / "scripts" / "check_source.py").read_text(encoding="utf-8")
            lowered = script.replace("SKILL_WORD_BUDGET = 3500", "SKILL_WORD_BUDGET = 1")
            self.assertNotEqual(lowered, script)
            (root / "scripts" / "check_source.py").write_text(lowered, encoding="utf-8")
            result = subprocess.run(["python3", str(root / "scripts" / "check_source.py")],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Skill words budget exceeded: 5 > 1", result.stderr)
