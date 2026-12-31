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

    def test_missing_config_is_never_created(self):
        self.config.unlink()
        installer.install()
        self.assertFalse(self.config.exists())
        self.assertEqual(self.doctor()["installation_state"], "complete")
        installer.uninstall()
        self.assertFalse(self.config.exists())

    def test_global_settings_are_neither_enforced_nor_backed_up(self):
        original = (b'model = "custom"\r\n[agents]\r\nmax_concurrent_threads_per_session = 6\r\n'
                    b'default_subagent_model = "chosen"\r\ndefault_subagent_reasoning_effort = "low"\r\n'
                    b'[features]\r\nfast_mode = true # keep')
        self.config.write_bytes(original)
        before = self.config.stat()
        preview = installer.install(dry_run=True)
        self.assertEqual(preview["config_changes"], [])
        installer.install(expected_plan_token=preview["plan_token"])
        manifest = installer.load_manifest()
        self.assertFalse(manifest["config_changes"])
        self.assertFalse(manifest.get("config_backup"))
        recovery = Path(manifest["backup_dir"]) / "recovery.json"
        self.assertNotIn(str(self.config), json.loads(recovery.read_text()))
        self.assertEqual(self.doctor()["installation_state"], "complete")
        self.assertFalse(installer.install()["changed"])
        installer.uninstall()
        self.assertEqual(self.config.read_bytes(), original)
        self.assertTrue(os.path.samestat(before, self.config.stat()))
        self.assertEqual(self.config.stat().st_mtime_ns, before.st_mtime_ns)

    def legacy_install(self):
        installer.install()
        self.config.write_text('[agents]\nmax_concurrent_threads_per_session = 3\n'
                               'default_subagent_model = "gpt-6-luna"\n'
                               'default_subagent_reasoning_effort = "high"\n[features]\nfast_mode = false\n')
        def entry(key, installed, previous=None):
            return dict(path=key, installed_value=installed, previous_present=previous is not None,
                        previous_value=previous)
        manifest = installer.load_manifest()
        manifest.update(version="2.5.0", config_changes=[
            entry("agents.default_subagent_model", "gpt-6-luna", "private-model"),
            entry("agents.default_subagent_reasoning_effort", "high", "high"),
            entry("features.fast_mode", False, True)],
            retired_config_changes=[entry("agents.max_concurrent_threads_per_session", 3)])
        installer.manifest_path().write_text(json.dumps(manifest))
        return manifest

    def test_recovery_prompt_only_with_upgrade_notice(self):
        prompt = "$codex-copilot 检查并恢复旧版遗留设置"
        def prompts():
            warnings = installer.install(dry_run=True)["warnings"]
            return [line for warning in warnings for line in warning.splitlines() if line == prompt]
        self.assertEqual(prompts(), [])
        self.legacy_install()
        original = self.config.read_bytes()
        self.assertEqual(prompts(), [prompt])
        installer.install()
        self.assertEqual(prompts(), [])
        self.assertEqual(original, self.config.read_bytes())
        skill = installer.skills_home() / "codex-copilot"
        self.assertIn(prompt, (skill / "SKILL.md").read_text())
        guide = (skill / "references/install.md").read_text().split("## Install")[0]
        inspect, consent, edit, verify = [guide.index(step) for step in (
            "doctor --skip-quota", "Wait for explicit confirmation", "Edit only confirmed", "Recheck doctor")]
        self.assertTrue(inspect < consent < edit < verify)

    def test_direct_and_bridged_advice_preserves_config(self):
        old = self.legacy_install()
        original = self.config.read_bytes()
        before = self.config.stat()
        direct = installer.install(dry_run=True)
        notice = installer.migration_notice(old)
        self.assertIn(notice, direct["warnings"])
        self.assertIn("max_concurrent_threads_per_session: previously unset", notice)
        self.assertIn("features.fast_mode: previously true", notice)
        self.assertIn("default_subagent_model", notice)
        self.assertNotIn("private-model", notice)
        self.assertNotIn("reasoning_effort", notice)
        with patch.object(installer, "VERSION", "3.0.1"):
            installer.install()
        self.assertEqual(installer.load_manifest()["config_changes"], [])
        self.assertIn(notice, installer.install(dry_run=True)["warnings"])
        self.assertIn(notice, installer.install()["warnings"])
        self.assertNotIn(notice, installer.install(dry_run=True)["warnings"])
        with patch.object(cli.shutil, "which", return_value=None):
            plain = cli.doctor(skip_quota=True, show_migration=True)
            structured = cli.doctor(skip_quota=True)
        self.assertEqual(plain["installation_state"], "complete")
        self.assertEqual(plain["ok"], structured["ok"])
        self.assertIn(notice, plain["warnings"])
        self.assertNotIn(notice, structured["warnings"])
        self.assertEqual(structured["config_checks"], [])
        installer.uninstall()
        self.assertEqual(before.st_ino, self.config.stat().st_ino)
        self.assertEqual(before.st_mtime_ns, self.config.stat().st_mtime_ns)
        self.assertEqual(self.config.read_bytes(), original)

    def test_later_edits_absence_equal_values_and_type_mismatch_are_silent(self):
        old = self.legacy_install()
        self.config.write_text('[agents]\nmax_concurrent_threads_per_session = 6\n'
                               'default_subagent_reasoning_effort = "high"\n[features]\nfast_mode = 0\n')
        self.assertIsNone(installer.migration_notice(old))
        self.config.unlink()
        self.assertIsNone(installer.migration_notice(old))
        self.assertFalse(self.config.exists())

    def test_contradictory_records_never_suggest_reverting_user_choices(self):
        old = self.legacy_install()
        entry = old["retired_config_changes"][0]
        self.config.write_text("[agents]\nmax_concurrent_threads_per_session = 6\n")
        entry["installed_value"] = 6
        self.assertNotIn("max_concurrent_threads_per_session", installer.migration_notice(old) or "")
        self.config.write_text("[agents]\nmax_concurrent_threads_per_session = 3\n")
        entry.update(installed_value=3, previous_value=3)
        self.assertNotIn("previously unset", installer.migration_notice(old) or "")
        entry["previous_value"] = None
        old["config_changes"].append(dict(entry, previous_present=True, previous_value=8))
        self.assertNotIn("max_concurrent_threads_per_session", installer.migration_notice(old) or "")
        self.config.write_text('[agents]\ndefault_subagent_model = "custom"\n'
                               'default_subagent_reasoning_effort = "medium"\n[features]\nfast_mode = true\n')
        for record, value in zip(old["config_changes"], ["custom", "medium", True]):
            record.update(installed_value=value, previous_present=False, previous_value=None)
        self.assertNotIn("previously unset", installer.migration_notice(old) or "")

    def test_unverified_legacy_backups_give_only_general_guidance(self):
        self.legacy_install()
        with patch.object(installer, "VERSION", "3.0.1"):
            installer.install()
        current = installer.load_manifest()
        folder = Path(current["backup_dir"])
        record = folder / "recovery.json"
        key = str(installer.manifest_path())
        saved = record.read_bytes()
        target = Path(json.loads(saved)[key])
        def general():
            notice = installer.migration_notice(current)
            self.assertIn("Could not verify", notice)
            self.assertNotIn("fast_mode", notice)
            self.assertNotIn("private-model", notice)
        record.unlink()
        general()
        record.write_text("{")
        general()
        record.write_text(json.dumps({key: str(target.parent / ".." / folder.name / target.name)}))
        general()
        record.write_bytes(saved)
        data = target.read_bytes()
        target.write_text(json.dumps(dict(json.loads(data), config_path="/other/config.toml")))
        general()
        target.write_text(json.dumps(current))
        general()
        target.unlink()
        other = folder / "other"
        other.write_bytes(data)
        target.symlink_to(other)
        general()
        self.assertTrue(installer.install(dry_run=True)["needs_confirmation"])
        target.unlink()
        target.write_bytes(data)
        self.assertIn("features.fast_mode", installer.migration_notice(current))

    def test_old_active_and_retired_keys_are_inert(self):
        for upgrade in (False, True):
            with self.subTest(upgrade=upgrade):
                installer.install()
                text = ('model = "prior"\n[agents]\nmax_concurrent_threads_per_session = 6\n'
                        'default_subagent_model = "gpt-6-luna"\ndefault_subagent_reasoning_effort = "high"\n'
                        '[features]\nfast_mode = false\nmulti_agent = true\n')
                self.config.write_text(text)
                manifest = installer.load_manifest()
                manifest["version"] = "2.8.1"
                def change(key, value):
                    return dict(path=key, installed_value=value, previous_present=False, previous_value=None)
                manifest["config_changes"] = [change("agents.default_subagent_model", "gpt-6-luna"),
                                              change("agents.default_subagent_reasoning_effort", "high"),
                                              change("features.fast_mode", False)]
                manifest["retired_config_changes"] = [change("model", "prior"), change("features.multi_agent", True),
                                                      change("agents.max_concurrent_threads_per_session", 6)]
                installer.manifest_path().write_text(json.dumps(manifest))
                if upgrade:
                    self.assertTrue(installer.install()["changed"])
                    self.assertFalse(installer.install()["changed"])
                    self.assertEqual(self.config.read_text(), text)
                installer.uninstall()
                self.assertEqual(self.config.read_text(), text)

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
                worker = diagnostic["roles"]["copilot_worker"]
                self.assertNotIn("model", worker)
                self.assertIs(worker["options"]["gpt-6.3-astra"], listed)
                self.assertIs(worker["options"]["gpt-6.1-terra"], None if pairs is None else False)
                self.assertEqual(worker["effort"], "high")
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

    def test_failure_restores_legacy_manifest_and_leaves_configuration_untouched(self):
        installer.install()
        manifest = installer.load_manifest()
        manifest["version"] = "2.8.1"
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

    def test_rollback_does_not_revert_a_concurrent_config_edit(self):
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

    def test_uninstall_preserves_edit_while_removing_artifacts(self):
        installer.install()
        original = installer._Transaction.remove
        def concurrent(tx, target):
            original(tx, target)
            if target == installer.share_dir():
                self.config.write_text(self.config.read_text() + "\n[concurrent_edit]\nvalue = 2\n")
        with patch.object(installer._Transaction, "remove", concurrent):
            installer.uninstall()
        self.assertIn("[concurrent_edit]", self.config.read_text())
        self.assertFalse(installer.share_dir().exists())
        self.assertFalse(installer.manifest_path().exists())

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

    def test_doctor_reports_invalid_toml_separately_without_repair(self):
        self.config.write_text("[broken")
        installer.install()
        result = self.doctor()
        self.assertEqual(result["installation_state"], "complete")
        self.assertFalse(next(c for c in result["checks"] if c["name"] == "config")["ok"])
        self.assertFalse(result["config_checks"])
        installer.uninstall()
        self.assertEqual(self.config.read_text(), "[broken")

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
