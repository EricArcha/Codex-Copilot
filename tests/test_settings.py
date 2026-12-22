"""Review choices apply only to the verified account."""
from concurrent.futures import ThreadPoolExecutor

import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from codex_copilot import settings
from codex_copilot.cli import main
from tests.test_native import environment


class SettingsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.env = environment(temporary.name)
        override = patch.dict(os.environ, self.env)
        override.start()
        self.addCleanup(override.stop)
        self.state = Path(self.env["CODEX_COPILOT_STATE_DIR"])
        self.paths = (Path(self.env["CODEX_HOME"]), Path(self.env["CODEX_COPILOT_SKILLS_HOME"]),
                      Path(self.env["CODEX_COPILOT_BIN_DIR"]), Path(self.env["CODEX_COPILOT_SHARE_DIR"]),
                      self.state)

    def write(self, name, payload):
        path = self.state / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_no_implicit_migration_or_default_file(self):
        self.assertEqual(settings.active_review_model("A"), "auto")
        self.assertFalse(any(path.exists() for path in self.paths))
        profile = self.write("profile.json", {"profile": "premium"})
        before = profile.read_bytes()
        self.assertEqual(settings.active_review_model("A"), "auto")
        settings.set_review_model("auto", "A")
        self.assertFalse(settings.settings_path().exists())
        self.assertEqual(profile.read_bytes(), before)

    def test_global_choice_is_preserved_but_inactive(self):
        old = {"review_model": "sol", "other": {"value": 2}}
        path = self.write("settings.json", old)
        self.assertEqual(settings.active_review_model("A"), "auto")
        settings.set_review_model("astra", "A")
        self.assertEqual(settings.active_review_model("A"), "astra")
        self.assertEqual(settings.active_review_model("B"), "auto")
        self.assertEqual(settings.active_review_model(None), "auto")
        self.assertEqual(json.loads(path.read_text()), dict(old, review_models_by_account={"A": "astra"}))

    def test_concurrent_settings_and_reset(self):
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda i: settings.set_review_model("sol", str(i)), range(12)))
        settings.set_review_model("auto", "0")
        self.assertEqual(settings.active_review_model("0"), "auto")
        for i in range(1, 12):
            self.assertEqual(settings.active_review_model(str(i)), "sol")

    def test_unknown_identity_does_not_write(self):
        path = self.write("settings.json", {"review_model": "sol"})
        before = path.read_bytes()
        for result in ({"rateLimits": {"primary": {"usedPercent": 1}}}, TimeoutError()):
            with patch("codex_copilot.quota._read_rpc_result", side_effect=[result]), redirect_stderr(
                    StringIO()) as errors, redirect_stdout(StringIO()):
                self.assertEqual(main(["set", "review-model", "astra"]), 1)
                self.assertIn("retry", errors.getvalue())
                self.assertEqual(path.read_bytes(), before)

    def test_replace_failure_keeps_prior_settings(self):
        settings.set_review_model("sol", "A")
        with patch.object(Path, "replace", side_effect=OSError()), self.assertRaises(OSError):
            settings.set_review_model("astra", "A")
        self.assertEqual(settings.active_review_model("A"), "sol")
        self.assertEqual(list(self.state.iterdir()), [settings.settings_path()])

    def test_existing_unsafe_files_are_preserved(self):
        self.write("profile.json", {"profile": "premium"})
        path = self.state / "settings.json"
        for raw in ("broken json", "[]", '{"review_models_by_account": []}'):
            with self.subTest(raw=raw):
                path.write_text(raw)
                self.assertEqual(settings.active_review_model("A"), "auto")
                with self.assertRaises(ValueError):
                    settings.set_review_model("sol", "A")
                self.assertEqual(path.read_text(), raw)
        path.unlink()
        path.mkdir()
        self.assertEqual(settings.active_review_model("A"), "auto")
        with self.assertRaises(ValueError):
            settings.set_review_model("sol", "A")
        path.rmdir()
        path.symlink_to(self.state / "missing")
        self.assertEqual(settings.active_review_model("A"), "auto")
        with self.assertRaises(ValueError):
            settings.set_review_model("sol", "A")
        self.assertTrue(path.is_symlink())
