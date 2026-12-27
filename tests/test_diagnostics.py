"""Regression coverage for preference retirement, safe dispatch and RPC diagnostics."""
import json
import hashlib
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from codex_copilot import cli, installer, quota, settings
from tests.test_native import environment
from tests.platform_support import require_symlinks
from tests import test_native


class InstallationDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = environment(temp.name)
        self.env = env
        ctx = patch.dict(os.environ, env)
        ctx.start()
        self.addCleanup(ctx.stop)
        self.config = Path(env["CODEX_HOME"]) / "config.toml"
        self.config.parent.mkdir(parents=True)
        self.config.write_text('service_tier = "default"\nprivate = "secret"\n', encoding="utf-8")

    def doctor(self):
        with patch.object(cli, "get_quota", return_value=quota.unknown_snapshot("unavailable")), patch.object(
            cli.shutil, "which", return_value=None
        ):
            return cli.doctor()

    def test_preference_is_preserved_in_install_upgrade_and_uninstall(self):
        installer.install()
        result = self.doctor()
        self.assertEqual(result["installation_state"], "complete")
        self.assertFalse(result["runtime_available"])
        self.assertFalse(result["quota_status"]["available"])
        self.assertNotIn("secret", json.dumps(result))
        self.assertFalse(installer.install()["changed"])
        installer.uninstall()
        self.assertIn('service_tier = "default"', self.config.read_text(encoding="utf-8"))

    def test_unset_user_settings_are_not_created(self):
        self.config.write_text("", encoding="utf-8")
        installer.install()
        self.assertNotIn("service_tier", self.config.read_text(encoding="utf-8"))
        self.assertNotIn("max_concurrent_threads_per_session", self.config.read_text(encoding="utf-8"))

    def test_concurrency_is_user_owned_through_install_and_uninstall(self):
        key = "agents.max_concurrent_threads_per_session"
        self.config.write_text(f"{key} = 6 # user\n")
        installer.install()
        self.assertIn(f"{key} = 6 # user\n", self.config.read_text())
        self.assertNotIn(key, [c["path"] for c in installer.load_manifest()["config_changes"]])
        self.config.write_text(self.config.read_text().replace("6 # user", "8 # user"))
        result = self.doctor()
        self.assertEqual(result["installation_state"], "complete")
        self.assertNotIn(key, [c["key"] for c in result["config_checks"]])
        self.assertFalse(installer.install()["changed"])
        installer.uninstall()
        self.assertIn(f"{key} = 8 # user\n", self.config.read_text())

    def test_old_concurrency_records_never_restore_an_earlier_value(self):
        for key, upgrade in (("max_concurrent_threads_per_session", False),
                             ("max_concurrent_threads_per_session", True), ("max_threads", True)):
            with self.subTest(key=key, upgrade=upgrade):
                self.config.write_text(f"[agents]\n{key} = 3\n")
                installer.install()
                manifest = installer.load_manifest()
                manifest["config_changes"].append(dict(path=f"agents.{key}", previous_present=True,
                                                       previous_value=2, installed_value=3))
                installer.manifest_path().write_text(json.dumps(manifest))
                if upgrade:
                    self.assertTrue(installer.install()["changed"])
                    self.assertFalse(installer.install()["changed"])
                installer.uninstall()
                self.assertIn(f"{key} = 3\n", self.config.read_text())

    def test_doctor_can_verify_installation_without_live_quota(self):
        installer.install()
        with patch.object(cli, "get_quota") as reader, patch.object(cli.shutil, "which", return_value=None):
            result = cli.doctor(skip_quota=True)
        reader.assert_not_called()
        self.assertEqual(result["installation_state"], "complete")
        self.assertFalse(result["quota_status"]["read_success"])
        self.assertEqual(result["quota_status"]["cache_status"], "not_checked")

    def test_catalog_diagnostics_are_path_only_and_separate_from_installation(self):
        installer.install()
        with patch.object(cli, "get_quota") as reader, patch.object(cli.shutil, "which", return_value="codex"), patch.object(
                cli, "run_codex", side_effect=lambda args, **kw: subprocess.CompletedProcess(
                    args, 0, stdout="codex-cli 0.177.4" if args == ["--version"] else "ChatGPT")), patch.object(
                cli.model_policy, "catalog") as catalog:
            for pairs, listed in ((None, None), ({("gpt-6.2-astra", "high")}, False),
                                  ({("gpt-6.3-astra", "medium")}, False),
                                  ({("gpt-6.3-astra", "high")}, True)):
                catalog.return_value = pairs
                result = cli.doctor(skip_quota=True)
                self.assertEqual(result["installation_state"], "complete")
                self.assertTrue(result["ok"])
                diagnostic = result["model_catalog"]
                self.assertEqual(diagnostic["source"], "PATH")
                self.assertIs(diagnostic["roles"]["copilot_astra_final_reviewer"]["listed"], listed)
            reader.assert_not_called()

    def test_catalog_protocol_errors_do_not_disclose_output(self):
        with patch.object(cli.model_policy, "run_codex") as reader:
            for payload in ("private", "{}", '{"models":{}}', '{"models":[null]}',
                            '{"models":[{"slug":"private","supported_reasoning_levels":null}]}'):
                reader.return_value = subprocess.CompletedProcess([], 0, stdout=payload)
                self.assertIsNone(cli.model_policy.catalog())
            reader.side_effect = subprocess.TimeoutExpired("private", 5)
            self.assertIsNone(cli.model_policy.catalog())

    def test_direct_uninstall_of_legacy_manifest_preserves_current_tier(self):
        installer.install()
        manifest = installer.load_manifest()
        manifest["config_changes"].append({"path": "service_tier", "installed_value": "default",
                                           "previous_present": True, "previous_value": "original"})
        installer.manifest_path().write_text(json.dumps(manifest), encoding="utf-8")
        installer.uninstall()
        self.assertIn('service_tier = "default"', self.config.read_text(encoding="utf-8"))

    def test_missing_runtime_pointer_record_is_incomplete(self):
        installer.install()
        manifest = installer.load_manifest()
        pointer = Path(self.env["CODEX_COPILOT_BIN_DIR"]) / "codex-copilot.runtime.json"
        manifest["artifacts"] = [a for a in manifest["artifacts"] if a["target"] != str(pointer)]
        installer.manifest_path().write_text(json.dumps(manifest), encoding="utf-8")
        pointer.unlink()
        result = self.doctor()
        self.assertEqual(result["installation_state"], "incomplete")
        check = next(c for c in result["checks"] if c["name"] == "installation_integrity")
        self.assertTrue(any(a["target"] == str(pointer) and a["status"] == "missing_record" for a in check["artifacts"]))

    def test_symlink_agent_target_drift_and_legacy_upgrade(self):
        root = Path(self.env["CODEX_HOME"])
        require_symlinks(self, str(root))
        installer.install(mode="symlink")
        target = root / "agents/copilot-scout.toml"
        record = next(a for a in installer.load_manifest()["artifacts"] if a["target"] == str(target))
        self.assertTrue(installer.artifact_matches(record))
        changed_content = target.read_bytes() + b'\n# changed instructions\n'
        original_read = Path.read_bytes
        def changed(path):
            return changed_content if path == target else original_read(path)
        with patch.object(Path, "read_bytes", changed):
            self.assertFalse(installer.artifact_matches(record))
        manifest = installer.load_manifest()
        for item in manifest["artifacts"]:
            item.pop("content_fingerprint", None)
        installer.manifest_path().write_text(json.dumps(manifest), encoding="utf-8")
        self.assertFalse(installer.artifact_matches(next(a for a in manifest["artifacts"] if a["target"] == str(target))))
        self.assertTrue(installer.install(mode="symlink")["changed"])
        self.assertTrue(installer.artifact_matches(next(a for a in installer.load_manifest()["artifacts"] if a["target"] == str(target))))

    def test_symlink_content_fingerprint_without_native_privilege(self):
        installer.install()
        target = Path(self.env["CODEX_HOME"]) / "agents/copilot-scout.toml"
        record = {"kind": "agent", "target": str(target), "fingerprint": "link", "content_fingerprint": hashlib.sha256(target.read_bytes()).hexdigest()}
        original_is_symlink = Path.is_symlink
        with patch.object(Path, "is_symlink", lambda p: True if p == target else original_is_symlink(p)), patch.object(installer, "artifact_fingerprint_for", return_value="link"):
            self.assertTrue(installer.artifact_matches(record))
            target.write_bytes(target.read_bytes() + b'\n# private instructions\n')
            self.assertFalse(installer.artifact_matches(record))

    def test_legacy_tier_ownership_is_retired_with_original_record(self):
        installer.install()
        manifest = installer.load_manifest()
        record = {"path": "service_tier", "installed_value": "standard", "previous_present": True,
                  "previous_value": "original"}
        manifest["config_changes"].append(record)
        manifest["version"] = "1.0.0"
        manifest.pop("retired_config_changes", None)
        installer.manifest_path().write_text(json.dumps(manifest), encoding="utf-8")
        before = self.config.read_bytes()
        self.assertTrue(installer.install()["changed"])
        updated = installer.load_manifest()
        self.assertEqual(updated["retired_config_changes"], [record])
        self.assertFalse(any(c["path"] == "service_tier" for c in updated["config_changes"]))
        self.assertEqual(self.config.read_bytes(), before)
        self.assertFalse(installer.install()["changed"])
        installer.uninstall()
        self.assertIn('service_tier = "default"', self.config.read_text(encoding="utf-8"))

    def test_retirement_rolls_back_manifest_and_configuration_on_failure(self):
        installer.install()
        manifest = installer.load_manifest()
        manifest["config_changes"].append({"path": "service_tier", "installed_value": "standard",
                                           "previous_present": False, "previous_value": None})
        installer.manifest_path().write_text(json.dumps(manifest), encoding="utf-8")
        before = installer.manifest_path().read_bytes(), self.config.read_bytes()
        original = installer._Transaction.text
        def fail_manifest(transaction, path, *args, **kwargs):
            if path == installer.manifest_path():
                raise OSError("simulated write failure")
            return original(transaction, path, *args, **kwargs)
        with patch.object(installer._Transaction, "text", fail_manifest), self.assertRaises(installer.InstallError):
            installer.install()
        self.assertEqual((installer.manifest_path().read_bytes(), self.config.read_bytes()), before)

    def test_source_check_precedes_config_write(self):
        before = self.config.read_text()
        def source_changed(root):
            self.assertEqual(self.config.read_text(), before)
            self.config.write_text(before + "concurrent = true\n")
            raise OSError("source changed")
        with patch.object(installer, "source_identity", source_changed), self.assertRaisesRegex(
                installer.InstallError, "source changed"):
            installer.install()
        self.assertIn("concurrent = true", self.config.read_text())
        self.assertFalse(installer.share_dir().exists())

    def test_journal_failure_or_edit_during_config_backup_preserves_user_change(self):
        original = installer._atomic_write
        for operation in (installer.install, installer.uninstall):
            if operation == installer.uninstall:
                installer.install()
            for fail in (True, False):
                before = self.config.read_text()
                edited = before + "# concurrent edit\n"
                def journal(target, content, *args, **kwargs):
                    if target.name == "recovery.json" and str(self.config) in json.loads(content):
                        self.config.write_text(edited)
                        if fail:
                            raise OSError("journal unavailable")
                    return original(target, content, *args, **kwargs)
                with patch.object(installer, "_atomic_write", journal), self.assertRaisesRegex(
                        installer.InstallError, "journal unavailable" if fail else "changed while backing up"):
                    operation()
                self.assertEqual(self.config.read_text(), edited)
                self.assertEqual(installer.share_dir().exists(), operation == installer.uninstall)

    def test_rollback_preserves_concurrent_config_edit(self):
        original = installer._Transaction.text
        def fail_after_write(tx, target, *args, **kwargs):
            original(tx, target, *args, **kwargs)
            if target == self.config:
                target.write_text(target.read_text() + "\n[concurrent_edit]\nvalue = 2\n")
                raise OSError("interrupted")
        with patch.object(installer._Transaction, "text", fail_after_write), self.assertRaisesRegex(
                installer.InstallError, "Rollback incomplete"):
            installer.install()
        self.assertIn("[concurrent_edit]", self.config.read_text())
        self.assertTrue(list((installer.state_dir() / "backups").glob("*/recovery.json")))
        self.assertFalse(installer.share_dir().exists())

    def test_uninstall_preserves_edit_while_removing_artifacts(self):
        installer.install()
        original = installer._Transaction.remove
        def concurrent(tx, target):
            original(tx, target)
            if target == installer.share_dir():
                self.config.write_text(self.config.read_text() + "\n[concurrent_edit]\nvalue = 2\n")
        with patch.object(installer._Transaction, "remove", concurrent), self.assertRaisesRegex(
                installer.InstallError, "configuration changed"):
            installer.uninstall()
        self.assertIn("[concurrent_edit]", self.config.read_text())
        self.assertTrue(installer.share_dir().exists())
        self.assertTrue(installer.manifest_path().exists())

    def test_clean_clone_cmd_line_endings_and_product_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "checkout"
            subprocess.run(["git", "clone", "--local", "--quiet", "--no-hardlinks",
                            str(installer.repo_root()), str(root)], check=True)
            head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            cmd = root / "bin/codex-copilot.cmd"
            self.assertIn(b"\r\n", cmd.read_bytes())
            with patch.object(installer, "repo_root", return_value=root):
                installer.install()
                result = self.doctor()
                self.assertTrue(result["source_verified"])
                self.assertEqual(result["source_revision"], head)
            original = cmd.read_bytes()
            cmd.write_bytes(original + b"changed")
            self.assertEqual(installer.source_identity(root)["source_state"], "modified")
            cmd.write_bytes(original)
            (root / "src/extra.txt").write_text("extra")
            self.assertEqual(installer.source_identity(root)["source_state"], "modified")

    def test_required_setting_is_reported_as_blocking_config(self):
        installer.install()
        self.config.write_text(self.config.read_text(encoding="utf-8").replace("fast_mode = false", "fast_mode = true"), encoding="utf-8")
        result = self.doctor()
        self.assertEqual(result["installation_state"], "incomplete")
        blocked = [c for c in result["config_checks"] if c["blocking"]]
        self.assertEqual([c["key"] for c in blocked], ["features.fast_mode"])

    def test_missing_agent_defaults_are_actionable_and_repair_is_idempotent(self):
        installer.install()
        original = self.config.read_text(encoding="utf-8")
        drifted = original.replace('default_subagent_model = "gpt-6-luna"\n', "").replace(
            'default_subagent_reasoning_effort = "high"\n', "")
        drifted += '\n[[skills.config]]\npath = "user-skill"\nenabled = true\n'
        self.assertNotEqual(original, drifted)
        self.config.write_text(drifted, encoding="utf-8")
        result = self.doctor()
        self.assertEqual(result["installation_state"], "incomplete")
        self.assertTrue(next(c for c in result["checks"] if c["name"] == "installation_integrity")["ok"])
        detail = next(c for c in result["checks"] if c["name"] == "managed_config")["detail"]
        for key in ("agents.default_subagent_model", "agents.default_subagent_reasoning_effort"):
            self.assertIn(key, detail)
        self.assertIn("install --dry-run", detail)
        self.assertIn("only when authorized", detail)
        installer.install(dry_run=True)
        self.assertEqual(self.config.read_text(encoding="utf-8"), drifted)
        installer.install()
        self.assertEqual(self.doctor()["installation_state"], "complete")
        self.assertIn('private = "secret"', self.config.read_text(encoding="utf-8"))
        self.assertIn('path = "user-skill"', self.config.read_text(encoding="utf-8"))
        self.assertFalse(installer.install()["changed"])

    def test_wrong_scalar_type_does_not_pass_as_equal_setting(self):
        installer.install()
        self.config.write_text(self.config.read_text(encoding="utf-8").replace("fast_mode = false", "fast_mode = 0"), encoding="utf-8")
        self.assertTrue(next(c for c in self.doctor()["config_checks"] if c["key"] == "features.fast_mode")["blocking"])

    def test_multi_agent_key_is_no_longer_managed_or_removed(self):
        self.config.write_text('private = "secret"\n[features]\nmulti_agent = false\n', encoding="utf-8")
        installer.install()
        checks = self.doctor()["config_checks"]
        self.assertFalse(any(c["key"] == "features.multi_agent" for c in checks))
        self.assertIn("multi_agent = false", self.config.read_text(encoding="utf-8"))
        installer.uninstall()
        self.assertIn("multi_agent = false", self.config.read_text(encoding="utf-8"))

    def test_doctor_warns_when_astra_review_roles_are_needed_but_missing(self):
        from dataclasses import replace
        installer.install()
        agents = Path(self.env["CODEX_HOME"]) / "agents"
        for name in ("copilot-astra-reviewer.toml", "copilot-astra-final-reviewer.toml"):
            (agents / name).unlink()

        def review_check(plan_type, scope="A"):
            snapshot = replace(quota.unknown_snapshot("unavailable"), plan_type=plan_type, scope=scope)
            with patch.object(cli, "get_quota", return_value=snapshot), patch.object(
                    cli.shutil, "which", return_value=None):
                return next(c for c in cli.doctor()["checks"] if c["name"] == "review_model")

        plus = review_check("plus")
        self.assertFalse(plus["ok"])
        self.assertEqual(plus["severity"], "warning")
        self.assertTrue(review_check("free")["ok"])
        pro = review_check("pro")
        self.assertFalse(pro["ok"])
        self.assertEqual(pro["severity"], "warning")
        self.assertIn("copilot-astra-reviewer.toml", pro["detail"])
        settings.set_review_model("astra", "A")
        selected = review_check("free")
        self.assertFalse(selected["ok"])
        self.assertEqual(selected["severity"], "warning")
        settings.set_review_model("sol", "A")
        self.assertTrue(review_check("plus")["ok"])
        self.assertFalse(review_check("plus", None)["ok"])

    def test_agent_missing_and_content_changes_are_identified(self):
        installer.install()
        target = Path(self.env["CODEX_HOME"]) / "agents/copilot-scout.toml"
        target.write_text(target.read_text(encoding="utf-8") + '\n# modified prompt\n', encoding="utf-8")
        result = self.doctor()
        artifacts = next(c for c in result["checks"] if c["name"] == "installation_integrity")["artifacts"]
        self.assertEqual(next(a for a in artifacts if a["target"] == str(target))["status"], "modified_or_unreadable")
        target.unlink()
        result = self.doctor()
        self.assertFalse(next(c for c in result["checks"] if c["name"] == "copilot-scout.toml")["ok"])

    def test_path_missing_is_an_independent_warning(self):
        installer.install()
        with patch.dict(os.environ, {"PATH": ""}):
            result = self.doctor()
        self.assertEqual(result["installation_state"], "complete")
        check = next(c for c in result["checks"] if c["name"] == "path")
        self.assertEqual(check["severity"], "warning")
        self.assertIn("absolute launcher", check["detail"])


class RpcDiagnosticsTests(unittest.TestCase):
    def test_strict_server_waits_for_initialize_before_later_messages(self):
        script = '''import json,sys,time,threading
first=json.loads(sys.stdin.readline())
pending=[]
threading.Thread(target=lambda: pending.append(sys.stdin.readline()),daemon=True).start()
time.sleep(0.15)
if pending: sys.exit(23)
print(json.dumps({'id':first['id'],'result':{}}),flush=True)
while not pending: time.sleep(0.005)
assert json.loads(pending[0])['method']=='initialized'
read=json.loads(sys.stdin.readline())
assert read['method']=='account/rateLimits/read'
print(json.dumps({'id':read['id'],'result':{'rateLimits':{'primary':{'usedPercent':10}}}}),flush=True)
time.sleep(10)
'''
        result = test_native.PipeTests().rpc(script)
        self.assertEqual(result["rateLimits"]["primary"]["usedPercent"], 10)

    def test_initialization_error_does_not_send_follow_up_requests(self):
        script = '''import sys,json,time,threading
sys.stdin.readline()
pending=[]
threading.Thread(target=lambda: pending.append(sys.stdin.readline()),daemon=True).start()
print(json.dumps({'id':0,'error':{'message':'secret'}}),flush=True)
time.sleep(0.1)
if pending: sys.exit(25)
time.sleep(10)
'''
        with self.assertRaises(quota.QuotaReadError) as caught:
            test_native.PipeTests().rpc(script)
        self.assertEqual(caught.exception.category, "initialization_failed")
        self.assertEqual(caught.exception.phase, "initialize")
        self.assertIsNone(caught.exception.exit_code)

    def test_natural_exit_code_is_captured(self):
        with self.assertRaises(quota.QuotaReadError) as caught:
            test_native.PipeTests().rpc("import sys;sys.stdin.readline();sys.exit(17)")
        self.assertEqual(caught.exception.exit_code, 17)
        self.assertEqual(caught.exception.phase, "initialize")

    def test_eof_without_exit_does_not_report_cleanup_kill_code(self):
        script = "import sys,os,time;sys.stdin.readline();os.close(1);os.close(2);time.sleep(10)"
        with self.assertRaises(quota.QuotaReadError) as caught:
            test_native.PipeTests().rpc(script)
        self.assertIsNone(caught.exception.exit_code)

    def test_startup_errors_are_safe_and_explicit(self):
        with patch.dict(os.environ, {"CODEX_COPILOT_QUOTA_FIXTURE": ""}), patch.object(
            quota, "codex_command", side_effect=PermissionError("secret")
        ), self.assertRaises(quota.QuotaReadError) as caught:
            quota._read_rpc_result(1)
        self.assertEqual(caught.exception.phase, "startup")
        self.assertEqual(caught.exception.category, "permission_denied")
        self.assertNotIn("secret", str(caught.exception))

    def test_cache_status_and_fallback_do_not_claim_live_success(self):
        result = {"rateLimits": {"primary": {"usedPercent": 10}}}
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch.object(
            quota, "_read_rpc_result", return_value=result
        ):
            live = quota.get_quota(refresh=True)
            self.assertTrue(live.quota_status["read_success"])
            cache = Path(temp) / "quota-cache.json"
            self.assertNotIn("quota_status", json.loads(cache.read_text(encoding="utf-8")))
            with patch.object(quota, "_read_rpc_result", side_effect=quota.QuotaReadError("process_exit", phase="initialize", exit_code=17)):
                fallback = quota.get_quota(refresh=True)
                self.assertFalse(fallback.quota_status["read_success"])
                self.assertFalse(fallback.quota_status["available"])
                self.assertEqual(fallback.quota_status["process_exit_code"], 17)
                for content, state in [(json.dumps({**json.loads(cache.read_text(encoding="utf-8")), "fetched_at":time.time()-61}), "expired"), ("bad", "invalid")]:
                    cache.write_text(content, encoding="utf-8")
                    unavailable = quota.get_quota(refresh=True)
                    self.assertFalse(unavailable.quota_status["available"])
                    self.assertEqual(unavailable.quota_status["cache_status"], state)
                cache.unlink()
                self.assertEqual(quota.get_quota(refresh=True).quota_status["cache_status"], "missing")



if __name__ == "__main__":
    unittest.main()
