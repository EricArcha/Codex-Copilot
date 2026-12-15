"""Review-model settings and the one-time profile.json migration."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codex_copilot import settings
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

    def test_defaults_to_auto_without_creating_settings(self):
        self.assertEqual(settings.active_review_model(), "auto")
        self.assertFalse((self.state / "settings.json").exists())
        self.assertFalse(any(path.exists() for path in self.paths))

    def test_legacy_profile_values_migrate_and_the_old_file_stays(self):
        for legacy, expected in (("premium", "astra"), ("conservative", "sol"), ("balanced", "auto")):
            with self.subTest(legacy=legacy):
                (self.state / "settings.json").unlink(missing_ok=True)
                profile = self.write("profile.json", {"profile": legacy})
                original = profile.read_bytes()
                self.assertEqual(settings.active_review_model(), expected)
                self.assertEqual(json.loads((self.state / "settings.json").read_text(encoding="utf-8")),
                                 {"review_model": expected})
                self.assertEqual(profile.read_bytes(), original)

    def test_settings_win_over_a_legacy_profile(self):
        self.write("profile.json", {"profile": "premium"})
        self.write("settings.json", {"review_model": "sol"})
        self.assertEqual(settings.active_review_model(), "sol")

    def test_unreadable_or_unknown_values_fall_back_to_auto(self):
        for payload in ("not json", json.dumps({"profile": "unknown"}), json.dumps({})):
            with self.subTest(payload=payload):
                (self.state / "settings.json").unlink(missing_ok=True)
                (self.state / "profile.json").unlink(missing_ok=True)
                self.state.mkdir(parents=True, exist_ok=True)
                (self.state / "profile.json").write_text(payload, encoding="utf-8")
                self.assertEqual(settings.active_review_model(), "auto")
                self.assertFalse((self.state / "settings.json").exists())

    def test_unknown_stored_value_uses_the_legacy_mapping(self):
        self.write("profile.json", {"profile": "balanced"})
        self.write("settings.json", {"review_model": "bogus"})
        self.assertEqual(settings.active_review_model(), "auto")
        self.assertEqual(json.loads((self.state / "settings.json").read_text(encoding="utf-8")),
                         {"review_model": "auto"})

    def test_set_review_model_validates_and_round_trips(self):
        with self.assertRaises(ValueError):
            settings.set_review_model("bogus")
        self.assertFalse((self.state / "settings.json").exists())
        for value in ("auto", "sol", "astra"):
            with self.subTest(value=value):
                settings.set_review_model(value)
                self.assertEqual(settings.active_review_model(), value)
                self.assertEqual(json.loads((self.state / "settings.json").read_text(encoding="utf-8")),
                                 {"review_model": value})


if __name__ == "__main__":
    unittest.main()
