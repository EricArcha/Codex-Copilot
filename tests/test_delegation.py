import os
import tempfile
import tomllib
import unittest
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from codex_copilot import config_policy, delegation, execution
from codex_copilot.delegation import DelegationDenied, complete, dispatch, dispatch_spec, trace
from codex_copilot.quota import QuotaSnapshot, Window
from codex_copilot.routing import Profile, QuotaBand, TaskLevel


def snapshot(band: QuotaBand) -> QuotaSnapshot:
    return QuotaSnapshot(
        fetched_at=0,
        band=band.value,
        effective_remaining_percent=None,
        primary=None,
        secondary=None,
        plan_type=None,
        credits_balance=None,
        reset_credits_available=0,
        reached_type=None,
        spend_control_reached=False,
        source="test",
    )


class DelegationTests(unittest.TestCase):
    RUN_1 = "11111111-1111-4111-8111-111111111111"
    RUN_2 = "22222222-2222-4222-8222-222222222222"
    RUN_3 = "33333333-3333-4333-8333-333333333333"
    RUN_4 = "44444444-4444-4444-8444-444444444444"
    RUN_5 = "55555555-5555-4555-8555-555555555555"

    def test_role_model_and_effort_sources_are_consistent(self):
        root = Path(__file__).resolve().parents[1]
        routing = root / "skill/codex-copilot/references/routing.md"
        documented = routing.read_text(encoding="utf-8")
        for role, expected in delegation._ROLE_CONFIGURATION.items():
            path = root / "agents" / (role.replace("_", "-") + ".toml")
            with self.subTest(role=role):
                actual = tomllib.loads(path.read_text(encoding="utf-8"))
                self.assertEqual((actual.get("model"), actual.get("model_reasoning_effort")),
                                 expected, f"{path.name}: {role} model/effort drift")
                self.assertTrue(expected[0] in documented,
                                f"{routing.name}: {role} model {expected[0]} missing")
        self.assertEqual(config_policy.REQUIRED_CONFIG["agents.default_subagent_model"],
                         delegation._ROLE_CONFIGURATION["copilot_scout"][0],
                         "config_policy.py: copilot_scout default model drift")

    def setUp(self):
        catalog = patch("codex_copilot.model_policy.catalog", return_value=set(delegation._ROLE_CONFIGURATION.values()))
        self.catalog = catalog.start()
        self.addCleanup(catalog.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        home = Path(self.temp.name) / "codex"
        agents = home / "agents"
        agents.mkdir(parents=True)
        specs = {
            "copilot-scout": ("gpt-6-luna", "high"),
            "copilot-investigator": ("gpt-6.2-sol", "medium"),
            "copilot-planner": ("gpt-6.2-sol", "high"),
            "copilot-worker": ("gpt-6.2-sol", "medium"),
            "copilot-terra-worker": ("gpt-6.1-terra", "high"),
            "copilot-reviewer": ("gpt-6.2-sol", "high"),
            "copilot-final-reviewer": ("gpt-6.2-sol", "high"),
            "copilot-astra-final-reviewer": ("gpt-6.3-astra", "high"),
        }
        for name, (model, effort) in specs.items():
            role = name.replace("-", "_")
            sandbox = "workspace-write" if name.endswith("worker") else "read-only"
            (agents / f"{name}.toml").write_text(
                f'name = "{role}"\nmodel = "{model}"\nmodel_reasoning_effort = "{effort}"\nsandbox_mode = "{sandbox}"\n'
            )
        self.environment = patch.dict(
            os.environ,
            {"CODEX_HOME": str(home), "CODEX_COPILOT_STATE_DIR": str(Path(self.temp.name) / "state")},
            clear=False,
        )
        from codex_copilot.config_edit import apply_updates
        from codex_copilot.config_policy import REQUIRED_CONFIG
        (home / "config.toml").write_text(apply_updates("", REQUIRED_CONFIG)[0], encoding="utf-8")
        self.environment.start()
        self.addCleanup(self.environment.stop)
        for run_id in (self.RUN_1, self.RUN_2, self.RUN_3, self.RUN_4, self.RUN_5):
            execution.begin(run_id=run_id, normal_calls=2, worst_calls=3, call_limit=3)
            with execution._database() as database:
                record = execution._load(database, run_id)
                record.pop("requires_heavy_l3")
                execution._save(database, record)


    def test_green_l3_reserves_final_sol_review_and_traces_declared_config(self):
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)):
            first = dispatch(
                run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_investigator", phase="exploration"
            )
            second = dispatch(
                run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review"
            )
            complete(run_id=self.RUN_1, ordinal=second["subagent_ordinal"], outcome="success")
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_reviewer", phase="final_review")
        result = trace(self.RUN_1)
        self.assertEqual(first["subagent_model"], "gpt-6.2-sol")
        self.assertEqual(first["quota_source"], "test")
        self.assertEqual(result["compliance"], "COMPLIANT")
        self.assertEqual(result["agents"][1]["model"], "gpt-6.2-sol")
        self.assertEqual(result["agents"][1]["quota_source"], "test")
        self.assertEqual(result["agents"][1]["status"], "success")

    def test_downgrade_is_sticky_and_blocks_a_second_l3_child(self):
        with patch(
            "codex_copilot.delegation.get_quota",
            side_effect=[snapshot(QuotaBand.GREEN), snapshot(QuotaBand.YELLOW)],
        ):
            dispatch(run_id=self.RUN_2, level=TaskLevel.L3, role="copilot_scout", phase="exploration")
            with self.assertRaises(DelegationDenied):
                dispatch(
                    run_id=self.RUN_2, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review"
                )

    def test_fresh_reviewer_denial_and_bound_followup_through_dispatch(self):
        for run_id, level, role in ((self.RUN_1, TaskLevel.L1, "copilot_reviewer"),
                                    (self.RUN_2, TaskLevel.L2, "copilot_reviewer"),
                                    (self.RUN_3, TaskLevel.L3, "copilot_final_reviewer")):
            with self.subTest(level=level), patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)):
                request = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
                session = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
                call = dispatch(run_id=run_id, request_id=request, level=level, role=role, phase="final_review")
                complete(run_id=run_id, ordinal=call["subagent_ordinal"], outcome="success", session_id=session)
                with self.assertRaisesRegex(DelegationDenied, "already used its final-review session"):
                    dispatch(run_id=run_id, level=level, role=role, phase="final_review")
                followup = dispatch(run_id=run_id, level=level, role=role, phase="final_review", followup_id=request)
                self.assertEqual(followup["subagent_ordinal"], 2)
                self.assertEqual(execution.status(run_id)["calls"][1]["session_id"], session)

    def test_yellow_l3_reserves_its_only_slot_for_final_review(self):
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.YELLOW)):
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_3, level=TaskLevel.L3, role="copilot_scout", phase="exploration")
            event = dispatch(
                run_id=self.RUN_3, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review"
            )
        self.assertEqual(event["subagent_ordinal"], 1)

    def test_unknown_role_and_missing_installed_config_are_rejected(self):
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)):
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_4, level=TaskLevel.L1, role="other", phase="exploration")
            Path(os.environ["CODEX_HOME"]).joinpath("agents", "copilot-scout.toml").unlink()
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_4, level=TaskLevel.L1, role="copilot_scout", phase="exploration")

    def test_explicit_override_is_visible_in_trace(self):
        grant_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        execution.grant(run_id=self.RUN_5, grant_id=grant_id, phase="final_review", category="review", user_authorized=True)
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.RED)):
            dispatch(
                run_id=self.RUN_5,
                level=TaskLevel.L3,
                role="copilot_final_reviewer",
                phase="final_review",
                grant_id=grant_id,
            )
        result = trace(self.RUN_5)
        self.assertEqual(result["compliance"], "OVERRIDDEN BY USER")
        self.assertTrue(result["agents"][0]["override"])

    def test_role_phase_and_non_uuid_run_ids_are_rejected(self):
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)):
            with self.assertRaises(DelegationDenied):
                dispatch(run_id="not-a-uuid", level=TaskLevel.L1, role="copilot_scout", phase="exploration")
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_final_reviewer", phase="exploration")

    def test_modified_agent_policy_is_rejected(self):
        path = Path(os.environ["CODEX_HOME"]) / "agents" / "copilot-reviewer.toml"
        path.write_text('model = "gpt-5.6-terra"\nmodel_reasoning_effort = "high"\n')
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.YELLOW)):
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_1, level=TaskLevel.L1, role="copilot_reviewer", phase="final_review")

    def test_distribution_agents_match_dispatch_policy(self):
        import shutil

        source = Path(__file__).resolve().parents[1] / "agents"
        target = Path(os.environ["CODEX_HOME"]) / "agents"
        for path in source.glob("copilot-*.toml"):
            shutil.copy2(path, target / path.name)
            role = path.stem.replace("-", "_")
            spec = dispatch_spec(role, Profile.PREMIUM)
            if role == "copilot_terra_worker":
                self.assertEqual((spec.model, spec.effort), ("gpt-6.1-terra", "high"))
            elif role not in {"copilot_scout", "copilot_astra_final_reviewer"}:
                self.assertEqual(spec.model, "gpt-6.2-sol")
                self.assertIn(spec.effort, {"medium", "high"})

    def test_previous_sol_and_unsupported_efforts_require_agent_upgrade(self):
        path = Path(os.environ["CODEX_HOME"]) / "agents" / "copilot-reviewer.toml"
        for model, effort in (("gpt-6-sol", "high"), ("gpt-6.1-sol", "high"),
                              ("gpt-6.2-astra", "high"), ("gpt-6.2-sol", "none"),
                              ("gpt-6.2-sol", "minimal"), ("gpt-6.2-sol", "max"),
                              ("gpt-6.2-sol", "ultra")):
            with self.subTest(model=model, effort=effort):
                path.write_text(f'model = "{model}"\nmodel_reasoning_effort = "{effort}"\n')
                with self.assertRaises(DelegationDenied):
                    dispatch_spec("copilot_reviewer", Profile.BALANCED)

    def test_terra_worker_reserves_review_and_replay_does_not_spend_again(self):
        request = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)) as reader:
            first = dispatch(run_id=self.RUN_1, request_id=request, level=TaskLevel.L1,
                             role="copilot_terra_worker", phase="implementation")
            replay = dispatch(run_id=self.RUN_1, request_id=request, level=TaskLevel.L1,
                              role="copilot_terra_worker", phase="implementation")
            self.assertTrue(replay["replayed"])
            self.assertEqual(reader.call_count, 1)
            self.assertEqual((first["subagent_model"], first["subagent_effort"]), ("gpt-6.1-terra", "high"))
            complete(run_id=self.RUN_1, ordinal=first["subagent_ordinal"], outcome="success")
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_1, level=TaskLevel.L1, role="copilot_scout", phase="exploration")
            reviewer = dispatch(run_id=self.RUN_1, level=TaskLevel.L1,
                                role="copilot_reviewer", phase="final_review")
            self.assertEqual(reviewer["subagent_model"], "gpt-6.2-sol")
            self.assertEqual(trace(self.RUN_1)["dispatched"], 2)

    def test_recovered_legacy_pair_dispatches_one_review_in_original_thread(self):
        thread_id, run_id = str(uuid.uuid4()), str(uuid.uuid4())
        with patch.dict(os.environ, {"CODEX_THREAD_ID": thread_id}):
            execution.begin(run_id=run_id, normal_calls=2, worst_calls=2, call_limit=2,
                            reserve_calls=1, task_level="L1", profile="balanced", workflow="light")
            now = int(time.time())
            live = replace(snapshot(QuotaBand.GREEN), source="app-server", fetched_at=now,
                           primary=Window(10, 90, 300, now + 300))
            with patch("codex_copilot.delegation.get_quota", return_value=live):
                worker = dispatch(run_id=run_id, request_id=str(uuid.uuid4()), level=TaskLevel.L1,
                                  role="copilot_terra_worker", phase="implementation")
                complete(run_id=run_id, ordinal=worker["subagent_ordinal"], outcome="success",
                         session_id=str(uuid.uuid4()))
                execution.verify_desktop(run_id, engineering="passed")
                with execution._database() as db:
                    data = execution._load(db, run_id)
                    data.pop("red_windows")
                    data.update(current_band="red", effective_band="red", quota_source="app-server")
                    execution._save(db, data)
                def reserve(_):
                    try:
                        return dispatch(run_id=run_id, request_id=str(uuid.uuid4()), level=TaskLevel.L1,
                                        role="copilot_reviewer", phase="final_review")
                    except DelegationDenied:
                        return None
                with ThreadPoolExecutor(max_workers=4) as pool:
                    results = list(pool.map(reserve, range(4)))
                self.assertEqual(sum(item is not None for item in results), 1)
                state = execution.status(run_id)
                self.assertEqual((state["consumed"], state["effective_band"]), (2, "red"))
                with patch("codex_copilot.delegation.get_quota") as reader:
                    with self.assertRaises(DelegationDenied):
                        dispatch(run_id=run_id, request_id=str(uuid.uuid4()), level=TaskLevel.L1,
                                 role="copilot_reviewer", phase="final_review")
                    reader.assert_not_called()

    def test_heavy_planner_waits_for_live_reset_and_keeps_existing_metrics(self):
        run_id = str(uuid.uuid4())
        base = 1700001000
        yellow = replace(snapshot(QuotaBand.YELLOW), source="app-server", fetched_at=base,
                         primary=Window(60, 40, 300, base + 50))
        green = replace(yellow, band="green", fetched_at=base + 60, primary=Window(5, 95, 300, base + 300))
        with patch.dict(os.environ, {"CODEX_THREAD_ID": str(uuid.uuid4())}), patch(
                "codex_copilot.delegation.get_quota", side_effect=[yellow, green]) as reader:
            execution.begin(run_id=run_id, normal_calls=3, worst_calls=5, call_limit=5, reserve_calls=1,
                            task_level="L3", profile="balanced", workflow="heavy", review_rework="terra")
            args = dict(run_id=run_id, level=TaskLevel.L3, role="copilot_planner", phase="planning")
            with patch("codex_copilot.execution.time.time", return_value=base):
                for _ in range(2):
                    with self.assertRaises(DelegationDenied):
                        dispatch(**args)
                reader.assert_called_once_with(refresh=True)
            with patch("codex_copilot.execution.time.time", return_value=base + 60):
                call = dispatch(**args)
            self.assertEqual((call["effective_quota_band"], call["route_quota_band"]), ("yellow", "green"))
            complete(run_id=run_id, ordinal=1, outcome="success", session_id=str(uuid.uuid4()))
            events = delegation.records_for_run(run_id)
            self.assertEqual([e["event"] for e in events], ["subagent_dispatched", "subagent_completed"])
            self.assertTrue(all("route_quota_band" not in e for e in events))

    def test_known_restrictive_window_suppresses_repeat_quota_fetch(self):
        thread_id, run_id = str(uuid.uuid4()), str(uuid.uuid4())
        now = int(time.time())
        live = replace(snapshot(QuotaBand.GREEN), source="app-server", fetched_at=now,
                       primary=Window(10, 90, 300, now + 300))
        red = replace(live, band="red")
        with patch.dict(os.environ, {"CODEX_THREAD_ID": thread_id}):
            execution.begin(run_id=run_id, normal_calls=2, worst_calls=2, call_limit=2,
                            reserve_calls=1, task_level="L1", profile="balanced", workflow="light")
            with patch("codex_copilot.delegation.get_quota", return_value=live):
                worker = dispatch(run_id=run_id, request_id=str(uuid.uuid4()), level=TaskLevel.L1,
                                  role="copilot_terra_worker", phase="implementation")
                complete(run_id=run_id, ordinal=worker["subagent_ordinal"], outcome="success",
                         session_id=str(uuid.uuid4()))
            execution.verify_desktop(run_id, engineering="passed")
            with patch("codex_copilot.delegation.get_quota", return_value=red) as reader:
                for _ in range(2):
                    with self.assertRaises(DelegationDenied):
                        dispatch(run_id=run_id, request_id=str(uuid.uuid4()), level=TaskLevel.L1,
                                 role="copilot_reviewer", phase="final_review")
                self.assertEqual(reader.call_count, 1)

    def test_terra_worker_default_access_is_only_green_l1_implementation(self):
        for band in QuotaBand:
            for level in TaskLevel:
                for phase in ("exploration", "implementation", "final_review"):
                    with self.subTest(band=band, level=level, phase=phase):
                        allowed = delegation._allow_role(level, band, "copilot_terra_worker", phase,
                                                        0, False, Profile.BALANCED)
                        self.assertEqual(allowed, band is QuotaBand.GREEN and level is TaskLevel.L1
                                         and phase == "implementation")
                        self.assertFalse(delegation._allow_role(level, band, "copilot_terra_worker", phase,
                                                               1, False, Profile.BALANCED))

    def test_terra_role_and_phase_cannot_be_widened_by_grant(self):
        grant_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        execution.grant(run_id=self.RUN_1, grant_id=grant_id, phase="implementation",
                        category="subagent", user_authorized=True)
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)) as reader:
            for level, phase in ((TaskLevel.L0, "implementation"), (TaskLevel.L2, "implementation"),
                                 (TaskLevel.L3, "implementation"), (TaskLevel.L1, "exploration"),
                                 (TaskLevel.L1, "final_review")):
                with self.subTest(level=level, phase=phase), self.assertRaises(DelegationDenied):
                    dispatch(run_id=self.RUN_1, level=level, role="copilot_terra_worker",
                             phase=phase, grant_id=grant_id)
            reader.assert_not_called()
        self.assertEqual(execution.status(self.RUN_1)["consumed"], 0)

    def test_terra_worker_rejects_missing_model_and_effort_changes_without_substitution(self):
        path = Path(os.environ["CODEX_HOME"]) / "agents/copilot-terra-worker.toml"
        for model, effort in (("gpt-6.2-sol", "medium"), ("gpt-5.6-terra", "medium"),
                              ("gpt-6.1-terra", "none"), ("gpt-6.1-terra", "low"),
                              ("gpt-6.1-terra", "medium"), ("gpt-6.1-terra", "max"),
                              ("gpt-6.1-terra", "ultra")):
            with self.subTest(model=model, effort=effort):
                path.write_text(f'model = "{model}"\nmodel_reasoning_effort = "{effort}"\n')
                with self.assertRaises(DelegationDenied):
                    dispatch_spec("copilot_terra_worker", Profile.BALANCED)
        path.unlink()
        with self.assertRaises(DelegationDenied):
            dispatch_spec("copilot_terra_worker", Profile.BALANCED)

    def test_catalog_checks_writer_and_reviewer_before_spending_on_planner(self):
        run_id = str(uuid.uuid4())
        with patch.dict(os.environ, {"CODEX_THREAD_ID": str(uuid.uuid4())}), patch(
                "codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)) as reader:
            execution.begin(run_id=run_id, normal_calls=3, worst_calls=5, call_limit=5, reserve_calls=1,
                            task_level="L3", profile="premium", workflow="heavy", review_rework="terra")
            args = dict(run_id=run_id, level=TaskLevel.L3, profile=Profile.PREMIUM, role="copilot_planner",
                        phase="planning", request_id=str(uuid.uuid4()))
            pins = set(delegation._ROLE_CONFIGURATION.values())
            for unavailable in (None, pins - {("gpt-6.1-terra", "high")},
                                pins - {("gpt-6.3-astra", "high")} | {("gpt-6.2-astra", "high"),
                                                                     ("gpt-6.3-astra", "persistent")}):
                self.catalog.return_value = unavailable
                with self.assertRaisesRegex(DelegationDenied, "PATH CLI"):
                    dispatch(**args)
            reader.assert_not_called()
            self.assertEqual(execution.status(run_id)["consumed"], 0)
            result = dispatch(**args, astra_unavailable=True)
            self.assertFalse(result["replayed"])
            self.catalog.return_value = None
            self.assertTrue(dispatch(**args, astra_unavailable=True)["replayed"])
            reader.assert_called_once_with(refresh=True)

    def test_astra_role_cannot_change_name_model_effort_or_sandbox(self):
        path = Path(os.environ["CODEX_HOME"]) / "agents/copilot-astra-final-reviewer.toml"
        original = path.read_text()
        for before, after in (("copilot_astra_final_reviewer", "copilot_worker"),
                              ("gpt-6.3-astra", "gpt-6.2-astra"), ("high", "persistent"),
                              ("read-only", "workspace-write")):
            path.write_text(original.replace(before, after))
            with self.assertRaises(DelegationDenied):
                dispatch_spec("copilot_astra_final_reviewer", Profile.PREMIUM)

    def test_premium_l3_uses_dedicated_astra_final_reviewer(self):
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)):
            event = dispatch(
                run_id=self.RUN_1,
                level=TaskLevel.L3,
                role="copilot_astra_final_reviewer",
                phase="final_review",
                profile=Profile.PREMIUM,
            )
        self.assertEqual(event["subagent_model"], "gpt-6.3-astra")
        self.assertEqual(event["profile"], "premium")

    def test_astra_fallback_uses_the_standard_sol_reviewer(self):
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.YELLOW)):
            event = dispatch(
                run_id=self.RUN_1,
                level=TaskLevel.L3,
                role="copilot_reviewer",
                phase="final_review",
                astra_unavailable=True,
                profile=Profile.PREMIUM,
            )
        self.assertEqual(event["subagent_model"], "gpt-6.2-sol")


    def test_legacy_trace_stays_readable_after_explicit_recovery_and_new_calls(self):
        from codex_copilot.metrics import record
        run_id = "66666666-6666-4666-8666-666666666666"
        record(dict(event="subagent_dispatched", run_id=run_id, subagent_ordinal=1,
                    task_level="L3", quota_band="green", profile="balanced",
                    subagent_role="copilot_investigator", subagent_model="gpt-6.2-sol",
                    subagent_effort="medium", subagent_phase="exploration"))
        self.assertEqual(trace(run_id)["dispatched"], 1)
        execution.begin(run_id=run_id, normal_calls=2, worst_calls=2, call_limit=2, resume_consumed=1)
        self.assertEqual(trace(run_id)["dispatched"], 1)
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)):
            dispatch(run_id=run_id, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review")
        result = trace(run_id)
        self.assertEqual(result["dispatched"], 2)
        self.assertTrue(result["legacy"])

    def test_unknown_then_green_retains_its_permitted_l3_fallback(self):
        with patch("codex_copilot.delegation.get_quota", side_effect=[snapshot(QuotaBand.UNKNOWN), snapshot(QuotaBand.GREEN)]):
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_scout", phase="exploration")
            call = dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_reviewer", phase="final_review")
        self.assertEqual(call["effective_quota_band"], "unknown")
        self.assertFalse(call["override"])

    def test_bare_override_and_scoped_grants_never_bypass_role_phase(self):
        grant_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        execution.grant(run_id=self.RUN_1, grant_id=grant_id, phase="final_review", category="review", user_authorized=True)
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)):
            for role, phase in (("copilot_worker", "final_review"), ("copilot_worker", "implementation"),
                                ("copilot_investigator", "final_review")):
                with self.subTest(role=role, phase=phase), self.assertRaises(DelegationDenied):
                    dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role=role, phase=phase, grant_id=grant_id)
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review", override=True)
        self.assertEqual(execution.status(self.RUN_1)["consumed"], 0)

    def test_metrics_failure_and_rotation_cannot_restore_child_slots(self):
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)), patch(
                "codex_copilot.delegation.record", side_effect=OSError("no metrics access")):
            dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_investigator", phase="exploration")
            dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review")
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review")
        self.assertEqual(trace(self.RUN_1)["dispatched"], 2)

    def test_followup_is_pinned_and_replay_does_not_read_quota_again(self):
        request = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        session = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
        grant_id = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
        with patch("codex_copilot.delegation.get_quota", return_value=snapshot(QuotaBand.GREEN)) as quota_read:
            call = dispatch(run_id=self.RUN_1, request_id=request, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review")
            again = dispatch(run_id=self.RUN_1, request_id=request, level=TaskLevel.L3, role="copilot_final_reviewer", phase="final_review")
            self.assertTrue(again["replayed"])
            self.assertEqual(quota_read.call_count, 1)
            complete(run_id=self.RUN_1, ordinal=call["subagent_ordinal"], outcome="success", session_id=session)
            execution.grant(run_id=self.RUN_1, grant_id=grant_id, phase="exploration", category="subagent", user_authorized=True)
            with self.assertRaises(DelegationDenied):
                dispatch(run_id=self.RUN_1, level=TaskLevel.L3, role="copilot_investigator", phase="exploration", followup_id=request, grant_id=grant_id)


if __name__ == "__main__":
    unittest.main()
