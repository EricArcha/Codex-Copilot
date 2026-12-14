import importlib.util
from pathlib import Path
import tempfile
import subprocess
from unittest.mock import patch
import unittest

spec = importlib.util.spec_from_file_location("check_source", Path(__file__).parents[1] / "scripts" / "check_source.py")
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)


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

    def test_current_metadata_matches(self):
        from codex_copilot import VERSION
        self.assertEqual(source.validate(Path(__file__).parents[1]), VERSION)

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

    def test_committed_source_check_runs_only_when_requested(self):
        for args in ([], ["--committed"]):
            with self.subTest(args=args), patch("sys.argv", ["check_source.py", *args]), \
                    patch.object(source, "check_product_tree") as check, patch("builtins.print"):
                source.main()
                self.assertEqual(check.call_count, int(bool(args)))
