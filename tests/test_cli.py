import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from tests.platform_support import require_symlinks

from codex_copilot.cli import _status_text, doctor, main
from codex_copilot.installer import (
    IMPLICIT_INVOCATION_RELOAD_NOTICE,
    RESTART_NOTICE,
    SYMLINK_RISK_WARNING,
    install,
    load_manifest,
)
from codex_copilot.quota import unknown_snapshot


class CliTests(unittest.TestCase):
    def test_live_quota_cache_warning_is_not_reported_as_unavailable(self):
        from dataclasses import replace
        from codex_copilot.cli import _status_text
        from codex_copilot.quota import snapshot_from_result
        snapshot = replace(snapshot_from_result({"rateLimits": {"primary": {"usedPercent": 10}}}),
                           error="Cache unavailable", error_category="state_write_failed", retryable=True)
        text = _status_text(snapshot)
        self.assertIn("Quota warning", text)
        self.assertNotIn("Quota unavailable", text)
        self.assertIn("state_write_failed", text)

    def environment(self, root: str) -> dict[str, str]:
        base = Path(root)
        return {
            "CODEX_HOME": str(base / ".codex"),
            "CODEX_COPILOT_SKILLS_HOME": str(base / ".agents" / "skills"),
            "CODEX_COPILOT_BIN_DIR": str(base / ".local" / "bin"),
            "CODEX_COPILOT_SHARE_DIR": str(base / ".local" / "share" / "codex-copilot"),
            "CODEX_COPILOT_STATE_DIR": str(base / ".codex-copilot"),
        }

    def test_doctor_accepts_copy_install_and_warns_for_symlink_agents(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False), patch(
                "codex_copilot.cli.shutil.which", return_value=None
            ), patch("codex_copilot.cli.get_quota", return_value=unknown_snapshot("test")):
                install()
                copied = doctor()
                copied_checks = {check["name"]: check for check in copied["checks"]}
                self.assertTrue(copied_checks["installation_integrity"]["ok"])
                self.assertIn("regular file", copied_checks["copilot-scout.toml"]["detail"])
                self.assertFalse(any(SYMLINK_RISK_WARNING in warning for warning in copied["warnings"]))

                require_symlinks(self, temp)
                install(mode="symlink", implicit_invocation="off")
                linked = doctor()
                linked_checks = {check["name"]: check for check in linked["checks"]}
                self.assertTrue(linked_checks["installation_integrity"]["ok"])
                self.assertIn("symlink", linked_checks["copilot-scout.toml"]["detail"])
                self.assertTrue(any(SYMLINK_RISK_WARNING in warning for warning in linked["warnings"]))

    def test_doctor_reports_unavailable_quota_as_a_warning(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            env["PATH"] = f"{env['CODEX_COPILOT_BIN_DIR']}{os.pathsep}{os.environ.get('PATH', '')}"
            responses = iter(
                (
                    SimpleNamespace(stdout="codex-cli 0.147.0", stderr="", returncode=0),
                    SimpleNamespace(stdout="Logged in using ChatGPT", stderr="", returncode=0),
                    SimpleNamespace(stdout='{"models":[]}', stderr="", returncode=0),
                )
            )
            with patch.dict(os.environ, env, clear=False):
                install()
            with patch.dict(os.environ, env, clear=False), patch(
                "codex_copilot.cli.shutil.which", return_value="/usr/local/bin/codex"
            ), patch("codex_copilot.cli.subprocess.run", side_effect=responses), patch(
                "codex_copilot.cli.get_quota", return_value=unknown_snapshot("timed out")
            ):
                result = doctor()
                self.assertTrue(result["ok"])
                self.assertTrue(any("Quota check unavailable" in warning for warning in result["warnings"]))

    def test_symlink_dry_run_prints_risk_warning(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False):
                stdout, stderr = StringIO(), StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = main(["install", "--mode", "symlink", "--dry-run"])
                self.assertEqual(code, 0)
                self.assertIn(SYMLINK_RISK_WARNING, stderr.getvalue())

    def test_install_dry_run_omits_global_settings(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            stdout, stderr = StringIO(), StringIO()
            with patch.dict(os.environ, env, clear=False), redirect_stdout(stdout), redirect_stderr(stderr):
                code = main(["install", "--dry-run"])
            self.assertEqual(code, 0)
            self.assertNotIn("Managed settings", stdout.getvalue())
            self.assertNotIn("config.toml", stdout.getvalue())
            self.assertNotIn("Configuration backup", stdout.getvalue())
            self.assertFalse(Path(env["CODEX_COPILOT_STATE_DIR"]).exists())

    def test_install_refuses_non_interactive_without_yes(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            stdout, stderr = StringIO(), StringIO()
            with patch.dict(os.environ, env, clear=False), patch("codex_copilot.cli.sys.stdin", SimpleNamespace(isatty=lambda: False)), redirect_stdout(stdout), redirect_stderr(stderr):
                code = main(["install"])
            self.assertEqual(code, 2)
            self.assertIn("without --yes", stderr.getvalue())
            self.assertFalse(Path(env["CODEX_COPILOT_STATE_DIR"]).exists())

    def test_install_can_be_confirmed_with_yes_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False):
                first_out, first_err = StringIO(), StringIO()
                with redirect_stdout(first_out), redirect_stderr(first_err):
                    self.assertEqual(main(["install", "--yes"]), 0)
                self.assertNotIn("Managed settings", first_out.getvalue())
                self.assertEqual(first_err.getvalue().count(RESTART_NOTICE), 1)
                self.assertFalse((Path(env["CODEX_HOME"]) / "config.toml").exists())

                second_out, second_err = StringIO(), StringIO()
                with redirect_stdout(second_out), redirect_stderr(second_err):
                    self.assertEqual(main(["install"]), 0)
                self.assertIn("Already installed; no changes.", second_out.getvalue())
                self.assertNotIn("without --yes", second_err.getvalue())
                self.assertNotIn(RESTART_NOTICE, second_err.getvalue())

    def test_install_implicit_invocation_flag_reaches_preview_and_confirmation(self):
        for setting in ("on", "off"):
            with self.subTest(setting=setting), tempfile.TemporaryDirectory() as temp:
                with patch.dict(os.environ, self.environment(temp)), patch(
                    "codex_copilot.cli.install", wraps=install
                ) as calls, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    self.assertEqual(main(["install", "--implicit-invocation", setting, "--yes"]), 0)
                self.assertEqual(len(calls.call_args_list), 2)
                self.assertTrue(all(c.kwargs["implicit_invocation"] == setting for c in calls.call_args_list))

    def test_install_implicit_invocation_notice_prints_once_for_dry_real_and_repeat(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            for args, expected_reload in (
                (["install", "--dry-run"], None),
                (["install", "--implicit-invocation", "off", "--yes"], RESTART_NOTICE),
                (["install", "--implicit-invocation", "on", "--yes"], IMPLICIT_INVOCATION_RELOAD_NOTICE),
                (["install"], None),
            ):
                stdout, stderr = StringIO(), StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(main(args), 0)
                self.assertEqual(stderr.getvalue().count("Explicit invocation is $codex-copilot"), 1)
                for notice in (RESTART_NOTICE, IMPLICIT_INVOCATION_RELOAD_NOTICE):
                    self.assertEqual(stderr.getvalue().count(notice), int(notice == expected_reload))

    def test_doctor_json_reports_implicit_invocation_on_off_and_unknown(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)), patch(
            "codex_copilot.cli.shutil.which", return_value=None
        ), patch("codex_copilot.cli.get_quota", return_value=unknown_snapshot("test")):
            def reported():
                output = StringIO()
                with redirect_stdout(output):
                    main(["doctor", "--json"])
                return json.loads(output.getvalue())["implicit_invocation"]
            self.assertEqual(reported(), "unknown")
            install(implicit_invocation="off")
            self.assertEqual(reported(), "off")
            install(implicit_invocation="on")
            self.assertEqual(reported(), "on")
            manifest_file = Path(os.environ["CODEX_COPILOT_STATE_DIR"]) / "install.json"
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            manifest.pop("implicit_invocation")
            manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(reported(), "unknown")

    def test_copy_to_symlink_preview_lists_the_distribution_removal(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False):
                install(mode="copy")
                distribution = Path(env["CODEX_COPILOT_SHARE_DIR"])
                stdout, stderr = StringIO(), StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(main(["install", "--mode", "symlink", "--implicit-invocation", "off", "--dry-run"]), 0)
                self.assertIn("remove obsolete copied distribution", stdout.getvalue())
                self.assertTrue(distribution.exists())

                require_symlinks(self, temp)
                with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    self.assertEqual(main(["install", "--mode", "symlink", "--implicit-invocation", "off", "--yes"]), 0)
                self.assertFalse(distribution.exists())

    def test_install_decline_leaves_no_state(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            stdout, stderr = StringIO(), StringIO()
            interactive_stdin = SimpleNamespace(isatty=lambda: True)
            with (
                patch.dict(os.environ, env, clear=False),
                patch("codex_copilot.cli.sys.stdin", interactive_stdin),
                patch("codex_copilot.cli.builtins.input", return_value=""),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                code = main(["install"])
            self.assertEqual(code, 2)
            self.assertIn("Installation cancelled", stderr.getvalue())
            self.assertFalse(Path(env["CODEX_COPILOT_STATE_DIR"]).exists())

    def test_doctor_explains_recovery_when_the_installed_skill_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False), patch(
                "codex_copilot.cli.shutil.which", return_value=None
            ), patch("codex_copilot.cli.get_quota", return_value=unknown_snapshot("test")):
                install()
                shutil.rmtree(Path(env["CODEX_COPILOT_SKILLS_HOME"]) / "codex-copilot")
                result = doctor()
            self.assertTrue(any("installation residue" in warning for warning in result["warnings"]))

    def test_low_allowance_never_offers_consent_for_blocked_usage(self):
        for band in ("red", "critical"):
            low = replace(unknown_snapshot(""), band=band, permission="allowed")
            self.assertIn("task consent", _status_text(low))
            blocked = replace(low, spend_control_reached=True, restriction="spend_control")
            self.assertNotIn("task consent", _status_text(blocked))
            self.assertIn("Ordinary usage paused", _status_text(blocked))

    def test_status_json_with_fixture(self):
        fixture = Path(__file__).parent / "fixtures" / "quota-green.json"
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, self.environment(temp)), patch(
                    "codex_copilot.quota._read_rpc_result", return_value=json.loads(fixture.read_text())["result"]):
                output = StringIO()
                with redirect_stdout(output):
                    code = main(["status", "--json", "--refresh"])
                self.assertEqual(code, 0)
                payload = json.loads(output.getvalue())
                self.assertEqual(payload["band"], "green")
                self.assertEqual(payload["plan_class"], "full_astra")
                policy = payload["worker_policy"]
                self.assertEqual(policy["agent_type"], "copilot_worker")
                self.assertEqual(policy["fork_turns"], "none")
                self.assertEqual(policy["reasoning_effort"], "high")
                self.assertEqual(policy["gate"], "eligible")
                self.assertEqual(payload["review_model"], "auto")
                self.assertEqual(payload["review_roles"],
                                 {"review": "copilot_astra_reviewer", "final_review": "copilot_astra_final_reviewer"})

    def test_set_review_model_updates_settings_and_status(self):
        fixture = Path(__file__).parent / "fixtures" / "quota-green.json"
        result = dict(json.loads(fixture.read_text())["result"], accountId="test-account-A")
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False), patch(
                    "codex_copilot.quota._read_rpc_result", return_value=result):
                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(["set", "review-model", "sol"]), 0)
                self.assertEqual(output.getvalue().strip(), "sol")
                raw = (Path(env["CODEX_COPILOT_STATE_DIR"]) / "settings.json").read_text()
                self.assertNotIn("test-account-A", raw)
                self.assertEqual(list(json.loads(raw)["review_models_by_account"].values()), ["sol"])
                result["accountId"] = "test-account-B"
                with redirect_stdout(StringIO()) as other:
                    self.assertEqual(main(["status", "--json"]), 0)
                self.assertEqual(json.loads(other.getvalue())["review_model"], "auto")
                result["accountId"] = "test-account-A"

                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(["set", "review-model"]), 0)
                self.assertEqual(output.getvalue().strip(), "sol")

                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(["status", "--json", "--refresh"]), 0)
                payload = json.loads(output.getvalue())
                self.assertEqual(payload["review_model"], "sol")
                self.assertEqual(payload["review_roles"],
                                 {"review": "copilot_reviewer",
                                  "final_review": "copilot_reviewer"})

if __name__ == "__main__":
    unittest.main()
