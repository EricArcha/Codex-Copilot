import json
import os
import shutil
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch
from tests.platform_support import require_symlinks

import codex_copilot.installer as installer
from codex_copilot.installer import (
    AGENT_FILES,
    IMPLICIT_INVOCATION_RELOAD_NOTICE,
    RESTART_NOTICE,
    SYMLINK_RISK_WARNING,
    InstallError,
    _is_current_install,
    artifact_matches,
    install,
    load_manifest,
    uninstall,
)


class InstallerTests(unittest.TestCase):
    def environment(self, root: str) -> dict[str, str]:
        base = Path(root)
        return {
            "CODEX_HOME": str(base / ".codex"),
            "CODEX_COPILOT_SKILLS_HOME": str(base / ".agents" / "skills"),
            "CODEX_COPILOT_BIN_DIR": str(base / ".local" / "bin"),
            "CODEX_COPILOT_SHARE_DIR": str(base / ".local" / "share" / "codex-copilot"),
            "CODEX_COPILOT_STATE_DIR": str(base / ".codex-copilot"),
        }

    def test_repository_root_non_product_files_are_not_installed(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            runtime = Path(os.environ["CODEX_COPILOT_SHARE_DIR"])
            self.assertEqual({item.name for item in runtime.iterdir()},
                             {"src", "skill", "agents", "bin", "VERSION"})
            skill = Path(os.environ["CODEX_COPILOT_SKILLS_HOME"]) / "codex-copilot"
            for name in ("docs", "scripts", "tests", "videos", "AGENTS.md", "CONTRIBUTING.md", "CHANGELOG.md"):
                self.assertFalse((runtime / name).exists())
                self.assertFalse((skill / name).exists())
            self.assertFalse(install()["changed"])

    def test_default_copy_install_is_idempotent_and_uninstalls(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            config = Path(env["CODEX_HOME"]) / "config.toml"
            config.parent.mkdir(parents=True)
            original = '# user comment\nmodel = "gpt-5.6-sol"\n\n[mcp_servers.demo]\nenabled = true\n'
            config.write_text(original)
            with patch.dict(os.environ, env, clear=False):
                first = install()
                second = install()
                self.assertTrue(first["changed"])
                self.assertFalse(second["changed"])
                parsed = tomllib.loads(config.read_text())
                self.assertEqual(parsed["model"], "gpt-5.6-sol")
                self.assertNotIn("multi_agent", parsed.get("features", {}))
                self.assertEqual(parsed["agents"]["default_subagent_model"], "gpt-6-luna")
                skill = Path(env["CODEX_COPILOT_SKILLS_HOME"]) / "codex-copilot"
                self.assertTrue(skill.is_dir())
                self.assertFalse(skill.is_symlink())
                self.assertIn(RESTART_NOTICE, first["warnings"])
                self.assertNotIn(RESTART_NOTICE, second["warnings"])
                self.assertNotIn(IMPLICIT_INVOCATION_RELOAD_NOTICE, second["warnings"])
                result = uninstall()
                self.assertTrue(result["changed"])
                self.assertFalse(Path(env["CODEX_COPILOT_SHARE_DIR"]).exists())
                restored = tomllib.loads(config.read_text())
                self.assertEqual(restored["model"], "gpt-5.6-sol")
                self.assertTrue(restored["mcp_servers"]["demo"]["enabled"])

    def test_copy_mode_and_dry_run(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False):
                result = install(mode="copy", dry_run=True)
                self.assertTrue(result["dry_run"])
                self.assertNotIn(RESTART_NOTICE, result["warnings"])
                self.assertNotIn(SYMLINK_RISK_WARNING, result["warnings"])
                self.assertFalse(Path(env["CODEX_COPILOT_STATE_DIR"]).exists())
                install(mode="copy")
                skill = Path(env["CODEX_COPILOT_SKILLS_HOME"]) / "codex-copilot"
                self.assertTrue(skill.is_dir())
                self.assertFalse(skill.is_symlink())
                manifest = load_manifest()
                assert manifest is not None
                distribution = next(item for item in manifest["artifacts"] if item["kind"] == "distribution")
                self.assertTrue(artifact_matches(distribution))
                (skill / ".DS_Store").write_text("macOS metadata")
                skill_artifact = next(item for item in manifest["artifacts"] if item["kind"] == "skill")
                self.assertTrue(artifact_matches(skill_artifact))
                (Path(distribution["target"]) / "VERSION").write_text("modified")
                self.assertFalse(artifact_matches(distribution))
                uninstall()
                self.assertFalse(skill.exists())

    def test_reload_notice_follows_the_installed_change(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            root = installer.repo_root()
            candidate = Path(temp) / "candidate"
            candidate.mkdir()
            for name in ("src", "skill", "agents", "bin"):
                shutil.copytree(root / name, candidate / name)
            shutil.copyfile(root / "VERSION", candidate / "VERSION")

            install(implicit_invocation="off")
            config = Path(os.environ["CODEX_HOME"]) / "config.toml"
            before = config.read_bytes()
            with patch.object(installer, "repo_root", return_value=candidate):
                cli = candidate / "src" / "codex_copilot" / "cli.py"
                with cli.open("ab") as update:
                    update.write(b"\n# CLI-only change\n")
                cli_update = install()
                self.assertTrue(cli_update["changed"])
                self.assertNotIn(RESTART_NOTICE, cli_update["warnings"])
                self.assertNotIn(IMPLICIT_INVOCATION_RELOAD_NOTICE, cli_update["warnings"])

                role = candidate / "agents" / AGENT_FILES[0]
                with role.open("ab") as update:
                    update.write(b"\n# Role update\n")
                preview = install(dry_run=True)
                self.assertNotIn(RESTART_NOTICE, preview["warnings"])
                roles_updated = install(expected_plan_token=preview["plan_token"])
                self.assertIn(RESTART_NOTICE, roles_updated["warnings"])
                self.assertNotIn(IMPLICIT_INVOCATION_RELOAD_NOTICE, roles_updated["warnings"])

                invocation_preview = install(dry_run=True, implicit_invocation="on")
                self.assertNotIn(IMPLICIT_INVOCATION_RELOAD_NOTICE, invocation_preview["warnings"])
                invocation_updated = install(
                    implicit_invocation="on", expected_plan_token=invocation_preview["plan_token"]
                )
                self.assertIn(IMPLICIT_INVOCATION_RELOAD_NOTICE, invocation_updated["warnings"])
                self.assertNotIn(RESTART_NOTICE, invocation_updated["warnings"])
                self.assertNotIn(IMPLICIT_INVOCATION_RELOAD_NOTICE, install()["warnings"])

                shutil.rmtree(self.policy().parents[1])
                repair = install(dry_run=True)
                self.assertNotIn(IMPLICIT_INVOCATION_RELOAD_NOTICE, repair["warnings"])
                repaired = install(expected_plan_token=repair["plan_token"])
                self.assertIn(IMPLICIT_INVOCATION_RELOAD_NOTICE, repaired["warnings"])
                self.assertNotIn(RESTART_NOTICE, repaired["warnings"])
                self.assertIn("allow_implicit_invocation: true", self.policy().read_text(encoding="utf-8"))
            self.assertEqual(config.read_bytes(), before)

    def test_install_rejects_an_obsolete_confirmed_plan(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            config = Path(env["CODEX_HOME"]) / "config.toml"
            config.parent.mkdir(parents=True)
            with patch.dict(os.environ, env, clear=False):
                preview = install(dry_run=True)
                config.write_text('model = "changed-after-preview"\n')
                with self.assertRaises(InstallError):
                    install(expected_plan_token=preview["plan_token"])
                self.assertFalse(Path(env["CODEX_COPILOT_STATE_DIR"]).exists())

    def test_symlink_mode_warns_and_can_be_replaced_by_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            require_symlinks(self, temp)
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False):
                preview = install(mode="symlink", dry_run=True)
                self.assertIn(SYMLINK_RISK_WARNING, preview["warnings"])
                install(mode="symlink")
                skill = Path(env["CODEX_COPILOT_SKILLS_HOME"]) / "codex-copilot"
                self.assertTrue(skill.is_symlink())
                migration = install(mode="copy")
                self.assertTrue(migration["changed"])
                self.assertFalse(skill.is_symlink())
                install(mode="symlink")
                self.assertTrue(skill.is_symlink())
                self.assertFalse(Path(env["CODEX_COPILOT_SHARE_DIR"]).exists())
                self.assertTrue(uninstall()["changed"])

    def test_refuses_unknown_collision(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            target = Path(env["CODEX_COPILOT_BIN_DIR"]) / "codex-copilot"
            target.parent.mkdir(parents=True)
            target.write_text("unknown")
            with patch.dict(os.environ, env, clear=False):
                with self.assertRaises(InstallError):
                    install()

    def test_uninstall_preserves_user_changed_managed_value(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False):
                install(mode="copy")
                config = Path(env["CODEX_HOME"]) / "config.toml"
                config.write_text('model = "custom"\n' + config.read_text())
                result = uninstall()
                self.assertEqual(tomllib.loads(config.read_text())["model"], "custom")

    def test_uninstall_restores_config_after_the_installed_skill_was_deleted(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            config = Path(env["CODEX_HOME"]) / "config.toml"
            config.parent.mkdir(parents=True)
            config.write_text('model = "gpt-5.6-sol"\n')
            with patch.dict(os.environ, env, clear=False):
                install()
                skill = Path(env["CODEX_COPILOT_SKILLS_HOME"]) / "codex-copilot"
                shutil.rmtree(skill)
                result = uninstall()
                self.assertTrue(result["changed"])
                restored = tomllib.loads(config.read_text())
                self.assertEqual(restored["model"], "gpt-5.6-sol")
                self.assertEqual(restored.get("features"), {})
                self.assertEqual(restored.get("agents"), {})

    def test_old_manifest_is_not_current_when_a_new_agent_is_required(self):
        with tempfile.TemporaryDirectory() as temp:
            env = self.environment(temp)
            with patch.dict(os.environ, env, clear=False):
                install()
                manifest = load_manifest()
                self.assertIsNotNone(manifest)
                assert manifest is not None
                astra_target = str(Path(env["CODEX_HOME"]) / "agents" / "copilot-astra-reviewer.toml")
                manifest["artifacts"] = [
                    item for item in manifest["artifacts"] if item["target"] != astra_target
                ]
                config = tomllib.loads((Path(env["CODEX_HOME"]) / "config.toml").read_text())
                self.assertIn("copilot-astra-reviewer.toml", AGENT_FILES)
                self.assertFalse(_is_current_install(manifest, "copy", config))

    def test_upgrade_removes_unmodified_retired_roles_and_preserves_user_edits(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            manifest = load_manifest()
            assert manifest is not None
            agents = Path(os.environ["CODEX_HOME"]) / "agents"
            retired = ("copilot-planner.toml", "copilot-investigator.toml",
                       "copilot-worker.toml", "copilot-final-reviewer.toml")
            for name in retired:
                target = agents / name
                target.write_text(f'name = "{name}"\n', encoding="utf-8")
                manifest["artifacts"].append({"kind": "agent", "source": str(target), "target": str(target),
                                              "fingerprint": installer.artifact_fingerprint(target)})
            edited = agents / "copilot-worker.toml"
            edited.write_text(edited.read_text(encoding="utf-8") + "# user edit\n", encoding="utf-8")
            manifest["version"] = "1.9.0"
            installer.manifest_path().write_text(json.dumps(manifest), encoding="utf-8")

            preview = install(dry_run=True)
            for name in retired:
                if name != edited.name:
                    self.assertIn(f"remove obsolete artifact: {agents / name}", preview["actions"])
            self.assertFalse(any(edited.name in action for action in preview["actions"]))

            result = install(expected_plan_token=preview["plan_token"])
            self.assertTrue(result["changed"])
            for name in retired:
                target = agents / name
                if name == edited.name:
                    self.assertIn("# user edit", target.read_text(encoding="utf-8"))
                else:
                    self.assertFalse(target.exists())
            self.assertTrue(any("Preserved" in warning and str(edited) in warning for warning in result["warnings"]))
            after = load_manifest()
            assert after is not None
            self.assertFalse(any(item["target"] == str(edited) for item in after["artifacts"]))
            self.assertEqual({Path(item["target"]).name for item in after["artifacts"] if item["kind"] == "agent"},
                             set(AGENT_FILES))

            uninstall()
            for name in AGENT_FILES:
                self.assertFalse((agents / name).exists())
            self.assertIn("# user edit", edited.read_text(encoding="utf-8"))

    def test_upgrade_retires_multi_agent_without_touching_the_user_value(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            config = Path(os.environ["CODEX_HOME"]) / "config.toml"
            text = config.read_text(encoding="utf-8").replace(
                "fast_mode = false", "fast_mode = false\nmulti_agent = false")
            config.write_text(text, encoding="utf-8")
            manifest = load_manifest()
            assert manifest is not None
            manifest["config_changes"].append({"path": "features.multi_agent", "installed_value": True,
                                               "previous_present": False, "previous_value": None})
            manifest["version"] = "1.9.0"
            installer.manifest_path().write_text(json.dumps(manifest), encoding="utf-8")

            self.assertTrue(install()["changed"])
            updated = load_manifest()
            assert updated is not None
            self.assertFalse(any(c["path"] == "features.multi_agent" for c in updated["config_changes"]))
            self.assertTrue(any(c["path"] == "features.multi_agent" for c in updated["retired_config_changes"]))
            self.assertIn("multi_agent = false", config.read_text(encoding="utf-8"))
            uninstall()
            self.assertIn("multi_agent = false", config.read_text(encoding="utf-8"))

    def legacy_manifest(self, changes):
        manifest = load_manifest()
        assert manifest is not None
        manifest["config_changes"].extend(changes)
        manifest["version"] = "1.9.0"
        installer.manifest_path().write_text(json.dumps(manifest), encoding="utf-8")

    def test_direct_uninstall_uses_legacy_active_keys_and_leaves_user_tier(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            config = Path(os.environ["CODEX_HOME"]) / "config.toml"
            extra = 'model = "B"\nmodel_reasoning_effort = "high"\nservice_tier = "default"\n'
            config.write_text(extra + config.read_text().replace("fast_mode = false",
                              "fast_mode = false\nmulti_agent = true"))
            self.legacy_manifest([dict(path=key, installed_value=now, previous_present=before is not None,
                                       previous_value=before) for key, now, before in [
                ("features.multi_agent", True, False), ("model", "B", "mine"),
                ("model_reasoning_effort", "high", None), ("service_tier", "default", "fast")]])
            uninstall()
            values = tomllib.loads(config.read_text())
            self.assertEqual(values["model"], "mine")
            self.assertFalse(values["features"]["multi_agent"])
            self.assertNotIn("model_reasoning_effort", values)
            self.assertEqual(values["service_tier"], "default")
            self.assertFalse(installer.manifest_path().exists())

    def test_upgrade_user_reselects_previous_model_and_residue_does_not_restore_twice(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            config = Path(os.environ["CODEX_HOME"]) / "config.toml"
            config.write_text('model = "B"\n' + config.read_text())
            self.legacy_manifest([dict(path="model", installed_value="B", previous_present=True, previous_value="mine")])
            manifest = load_manifest()
            manifest["retired_config_changes"] = [dict(path="model", installed_value="A",
                                                       previous_present=True, previous_value="mine")]
            installer.manifest_path().write_text(json.dumps(manifest))
            install()
            config.write_text(config.read_text().replace('"B"', '"A"'))
            edited = config.parent / "agents" / AGENT_FILES[0]
            edited.write_text("# user edit")
            uninstall()
            self.assertEqual(tomllib.loads(config.read_text())["model"], "A")
            self.assertEqual(load_manifest()["retired_config_changes"], [])
            edited.unlink()
            config.write_text(config.read_text().replace('"A"', '"B"'))
            uninstall()
            self.assertEqual(tomllib.loads(config.read_text())["model"], "B")

    def test_uninstall_removes_a_retired_1x_key_the_user_did_not_have(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            config = Path(os.environ["CODEX_HOME"]) / "config.toml"
            config.write_text(config.read_text(encoding="utf-8").replace(
                "fast_mode = false", "fast_mode = false\nmulti_agent = true"), encoding="utf-8")
            self.legacy_manifest([{"path": "features.multi_agent", "installed_value": True,
                                   "previous_present": False, "previous_value": None}])
            install()
            self.assertIn("multi_agent = true", config.read_text(encoding="utf-8"))
            uninstall()
            self.assertNotIn("multi_agent", tomllib.loads(config.read_text(encoding="utf-8")).get("features", {}))

    def test_uninstall_restores_a_retired_1x_key_the_user_had_set(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            config = Path(os.environ["CODEX_HOME"]) / "config.toml"
            config.write_text(config.read_text(encoding="utf-8").replace(
                "fast_mode = false", "fast_mode = false\nmulti_agent = true"), encoding="utf-8")
            self.legacy_manifest([{"path": "features.multi_agent", "installed_value": True,
                                   "previous_present": True, "previous_value": False}])
            install()
            uninstall()
            self.assertIs(tomllib.loads(config.read_text(encoding="utf-8"))["features"]["multi_agent"], False)

    def test_uninstall_restores_a_retired_1x_default_model_change(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            config = Path(os.environ["CODEX_HOME"]) / "config.toml"
            config.write_text('model = "legacy-default"\n' + config.read_text(encoding="utf-8"), encoding="utf-8")
            self.legacy_manifest([{"path": "model", "installed_value": "legacy-default",
                                   "previous_present": True, "previous_value": "user-original"}])
            install()
            self.assertEqual(tomllib.loads(config.read_text(encoding="utf-8"))["model"], "legacy-default")
            uninstall()
            self.assertEqual(tomllib.loads(config.read_text(encoding="utf-8"))["model"], "user-original")

    def test_uninstall_keeps_a_retired_key_edited_after_the_upgrade(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            config = Path(os.environ["CODEX_HOME"]) / "config.toml"
            config.write_text(config.read_text(encoding="utf-8").replace(
                "fast_mode = false", "fast_mode = false\nmulti_agent = true"), encoding="utf-8")
            self.legacy_manifest([{"path": "features.multi_agent", "installed_value": True,
                                   "previous_present": False, "previous_value": None}])
            install()
            config.write_text(config.read_text(encoding="utf-8").replace(
                "multi_agent = true", "multi_agent = false"), encoding="utf-8")
            result = uninstall()
            self.assertIs(tomllib.loads(config.read_text(encoding="utf-8"))["features"]["multi_agent"], False)
            self.assertTrue(any("features.multi_agent" in warning for warning in result["warnings"]))

    def policy(self):
        return (Path(os.environ["CODEX_COPILOT_SKILLS_HOME"]) /
                "codex-copilot/agents/openai.yaml")

    def test_implicit_invocation_fresh_copy_defaults_on(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            self.assertIn("  allow_implicit_invocation: true", self.policy().read_text(encoding="utf-8"))
            self.assertEqual(load_manifest()["implicit_invocation"], "on")

    def test_implicit_invocation_on_only_changes_installed_skill(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            source = Path(__file__).resolve().parents[1] / "skill/codex-copilot/agents/openai.yaml"
            original = source.read_bytes()
            install(implicit_invocation="on")
            self.assertIn("  allow_implicit_invocation: true", self.policy().read_text(encoding="utf-8"))
            self.assertEqual(source.read_bytes(), original)
            copied_source = Path(os.environ["CODEX_COPILOT_SHARE_DIR"]) / "skill/codex-copilot/agents/openai.yaml"
            self.assertEqual(copied_source.read_bytes(), original)
            manifest = load_manifest()
            self.assertEqual(manifest["implicit_invocation"], "on")
            self.assertTrue(all(artifact_matches(a) for a in manifest["artifacts"]))
            uninstall()
            self.assertFalse(self.policy().exists())

    def test_implicit_invocation_upgrade_preserves_on(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install(implicit_invocation="on")
            self.assertFalse(install()["changed"])
            manifest_file = Path(os.environ["CODEX_COPILOT_STATE_DIR"]) / "install.json"
            manifest = load_manifest()
            manifest["version"] = "1.0.0"
            manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertTrue(install()["changed"])
            self.assertEqual(load_manifest()["implicit_invocation"], "on")
            self.assertIn("  allow_implicit_invocation: true", self.policy().read_text(encoding="utf-8"))

    def test_implicit_invocation_switch_changes_plan_and_installed_policy(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install(implicit_invocation="off")
            off = install(dry_run=True)
            on = install(dry_run=True, implicit_invocation="on")
            self.assertTrue(on["needs_confirmation"])
            self.assertIn("set implicit invocation: on", on["actions"])
            self.assertNotEqual(off["plan_token"], on["plan_token"])
            with self.assertRaisesRegex(InstallError, "plan changed"):
                install(implicit_invocation="on", expected_plan_token=off["plan_token"])
            install(implicit_invocation="on", expected_plan_token=on["plan_token"])
            install(implicit_invocation="off")
            self.assertEqual(load_manifest()["implicit_invocation"], "off")
            self.assertIn("  allow_implicit_invocation: false", self.policy().read_text(encoding="utf-8"))

    def test_implicit_invocation_legacy_upgrade_defaults_off_with_notice(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            manifest_file = Path(os.environ["CODEX_COPILOT_STATE_DIR"]) / "install.json"
            manifest = load_manifest()
            manifest.pop("implicit_invocation", None)
            # Represent the previous release's true policy and matching artifact record.
            self.policy().write_text(self.policy().read_text(encoding="utf-8").replace(
                "allow_implicit_invocation: false", "allow_implicit_invocation: true"), encoding="utf-8")
            from codex_copilot.installer import artifact_fingerprint
            for item in manifest["artifacts"]:
                if item["kind"] == "skill":
                    item["fingerprint"] = artifact_fingerprint(Path(item["target"]))
            manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertIsNotNone(load_manifest())
            result = install()
            self.assertTrue(result["changed"])
            self.assertEqual(load_manifest()["implicit_invocation"], "off")
            self.assertIn("allow_implicit_invocation: false", self.policy().read_text(encoding="utf-8"))
            self.assertTrue(any("previous release allowed implicit invocation" in n for n in result["warnings"]))

    def test_implicit_invocation_symlink_on_is_rejected_without_mutation(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            with self.assertRaisesRegex(InstallError, "copy mode"):
                install(mode="symlink", implicit_invocation="on")
            self.assertFalse(Path(os.environ["CODEX_COPILOT_STATE_DIR"]).exists())
            self.assertFalse(self.policy().exists())
            install(implicit_invocation="on")
            manifest_file = Path(os.environ["CODEX_COPILOT_STATE_DIR"]) / "install.json"
            original = manifest_file.read_bytes()
            with self.assertRaisesRegex(InstallError, "repository default"):
                install(mode="symlink")
            self.assertEqual(manifest_file.read_bytes(), original)
            self.assertTrue(all(artifact_matches(a) for a in load_manifest()["artifacts"]))

    def test_implicit_invocation_dry_run_actions_and_notice(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            result = install(dry_run=True)
            self.assertIn("set implicit invocation: on", result["actions"])
            notices = " ".join(result["warnings"])
            for text in ("$codex-copilot", "read quota", "create run state", "New copy installations",
                         "install --implicit-invocation on|off", "doctor --json"):
                self.assertIn(text, notices)
            self.assertNotIn("reload", notices.lower())
            self.assertNotIn("restart", notices.lower())
            self.assertFalse(Path(os.environ["CODEX_COPILOT_STATE_DIR"]).exists())

    def test_implicit_invocation_invalid_manifest_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            install()
            manifest_file = Path(os.environ["CODEX_COPILOT_STATE_DIR"]) / "install.json"
            manifest = load_manifest()
            for value in (None, True, "true", [], {}):
                with self.subTest(value=value):
                    manifest_file.write_text(json.dumps({**manifest, "implicit_invocation": value}), encoding="utf-8")
                    with self.assertRaises(InstallError):
                        load_manifest()

    def test_implicit_invocation_bad_policy_rolls_back_upgrade(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, self.environment(temp)):
            from codex_copilot import installer
            source = Path(temp) / "source"
            source.mkdir()
            root = Path(__file__).resolve().parents[1]
            for name in ("src", "skill", "agents", "bin"):
                shutil.copytree(root / name, source / name, ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy2(root / "VERSION", source / "VERSION")
            with patch.object(installer, "repo_root", return_value=source):
                install(implicit_invocation="off")
                manifest_file = Path(os.environ["CODEX_COPILOT_STATE_DIR"]) / "install.json"
                original_manifest = manifest_file.read_bytes()
                config = Path(os.environ["CODEX_HOME"]) / "config.toml"
                original_config = config.read_bytes()
                policy_source = source / "skill/codex-copilot/agents/openai.yaml"
                original_policy = policy_source.read_text(encoding="utf-8")
                line = "  allow_implicit_invocation: false"
                for replacement in ("", line + "\n" + line):
                    with self.subTest(replacement=replacement):
                        policy_source.write_text(original_policy.replace(line, replacement), encoding="utf-8")
                        with self.assertRaisesRegex(InstallError, "policy"):
                            install(implicit_invocation="on")
                        self.assertEqual(manifest_file.read_bytes(), original_manifest)
                        self.assertEqual(config.read_bytes(), original_config)
                        self.assertTrue(all(artifact_matches(a) for a in load_manifest()["artifacts"]))
                        self.assertIn(line, self.policy().read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
