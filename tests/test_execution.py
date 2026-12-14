import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from codex_copilot import execution as ex
from codex_copilot.metrics import metrics_path, record
from codex_copilot.quota import Window, unknown_snapshot
from dataclasses import replace


def uid():
    return str(uuid.uuid4())


def quota(band="green", used=10, reset=1000, source="app-server"):
    return replace(unknown_snapshot("test"), band=band, source=source, error=None,
                   primary=Window(used, 100-used, 300, reset))


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.parent = uid()
        self.env = patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": self.tmp.name, "CODEX_THREAD_ID": self.parent})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.run = uid()

    def begin(self, **kwargs):
        options = dict(run_id=self.run, normal_calls=3, worst_calls=6, call_limit=6)
        options.update(kwargs)
        result = ex.begin(**options)
        if "workflow" not in kwargs:
            with ex._database() as db:
                record = ex._load(db, self.run)
                record.pop("requires_heavy_l3", None)
                ex._save(db, record)
        return result

    def reserve(self, **kwargs):
        options = dict(run_id=self.run, request_id=uid(), kind="model", category="generation",
                       phase="evaluation", snapshot=quota(), role="data_model", model="gpt-6.2-sol",
                       effort="medium", level="L2", profile="balanced")
        options.update(kwargs)
        if options["role"] == "copilot_reviewer" and "effort" not in kwargs:
            options["effort"] = "high"
        return ex.reserve(**options)

    def preflight(self):
        return ex.checkpoint(run_id=self.run, stage="offline", outcome="success", evidence_id=uid())

    def finish(self, call, **kwargs):
        return ex.complete(run_id=self.run, request_id=call["request_id"], outcome="success", **kwargs)

    def grant(self, **kwargs):
        options = dict(run_id=self.run, grant_id=uid(), phase="evaluation", category="generation", user_authorized=True)
        options.update(kwargs)
        return ex.grant(**options)

    def desktop(self, level, workflow, **kwargs):
        self.begin(task_level=level, workflow=workflow, profile="balanced", reserve_calls=1, **kwargs)

    def desktop_call(self, role, phase, level, band="green", **kwargs):
        from codex_copilot.delegation import _ROLE_CONFIGURATION
        model, effort = _ROLE_CONFIGURATION[role]
        return self.reserve(kind="subagent", role=role, phase=phase, level=level, model=model,
                            effort=effort, category="review" if phase == "final_review" else "subagent",
                            snapshot=quota(band), **kwargs)

    def test_ordinary_denial_is_sticky_even_for_grants_or_legacy_snapshots(self):
        now = 1800000000
        self.desktop("L1", "light", normal_calls=1, worst_calls=2, call_limit=2, self_review=True)
        blocked = replace(quota("critical", reset=now+100), permission="denied",
                          restriction="ordinary_denied", fetched_at=now, scope="a")
        with patch("codex_copilot.execution.time.time", return_value=now):
            with self.assertRaisesRegex(ex.ExecutionDenied, "Ordinary"):
                ex.authorize_write(self.run, blocked)
        self.assertEqual(ex.status(self.run)["access_hold"], "ordinary_denied")
        live = replace(quota(reset=now+300), fetched_at=now+105, permission="allowed", scope="a")
        with patch("codex_copilot.execution.time.time", return_value=now+105):
            for change in (dict(scope="b"), dict(permission="legacy"), dict(source="cache"),
                           dict(fetched_at=now-1), dict(scope=None)):
                with self.assertRaises(ex.ExecutionDenied):
                    ex.authorize_write(self.run, replace(live, **change))
            self.assertTrue(ex.authorize_write(self.run, live)["writing_started"])
        self.run = uid()
        self.begin()
        self.preflight()
        grant = self.grant()
        with self.assertRaisesRegex(ex.ExecutionDenied, "Ordinary"):
            self.reserve(snapshot=blocked, grant_id=grant["grant_id"])
        self.assertEqual(ex.status(self.run)["consumed"], 0)
        self.assertEqual(ex.status(self.run)["grants"][0]["remaining"], 1)

    def test_yellow_light_pair_and_self_review_elevation(self):
        self.desktop("L1", "light", call_limit=2, self_review=True)
        worker = self.desktop_call("copilot_terra_worker", "implementation", "L1", "yellow")
        with self.assertRaisesRegex(ex.ExecutionDenied, "writer"):
            ex.authorize_write(self.run, quota("yellow"))
        self.finish(worker, session_id=uid())
        ex.verify_desktop(self.run, engineering="passed", review="self_passed")
        self.assertEqual(ex.reclassify(self.run)["consumed"], 1)
        with self.assertRaisesRegex(ex.ExecutionDenied, "independent review"):
            ex.verify_desktop(self.run, review="self_passed")
        with self.assertRaisesRegex(ex.ExecutionDenied, "incomplete"):
            ex.close(run_id=self.run, outcome="completed")
        ex.verify_desktop(self.run, engineering="passed")
        review = self.desktop_call("copilot_reviewer", "final_review", "L1", "yellow")
        self.finish(review, session_id=uid())
        ex.verify_desktop(self.run, review="passed")
        self.assertTrue(ex.close(run_id=self.run, outcome="completed")["publication_eligible"])

    def test_legacy_review_recovers_once_after_live_quota_returns(self):
        from codex_copilot.resume_hook import evaluate
        self.desktop("L1", "light", normal_calls=2, worst_calls=2, call_limit=2)
        writer = self.desktop_call("copilot_terra_worker", "implementation", "L1")
        self.finish(writer, session_id=uid())
        ex.verify_desktop(self.run, engineering="passed")
        with ex._database() as db:
            data = ex._load(db, self.run)
            data.pop("red_windows")
            data.update(current_band="red", effective_band="red", quota_source="app-server")
            ex._save(db, data)
        candidate = Path(self.tmp.name) / "candidate"
        candidate.write_text("verified candidate", encoding="utf-8")
        event = dict(hook_event_name="PreToolUse", session_id=self.parent, tool_name="Bash",
                     tool_input={"command": "python3 unrelated_research.py"})
        self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
        launcher = Path(__file__).resolve().parents[1] / "bin" / "codex-copilot"
        hook = subprocess.run([sys.executable, str(launcher), "_resume-hook", "--run-id", self.run],
                              input=json.dumps(event), text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(hook.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(evaluate(self.run, dict(event, agent_id=uid())), {})
        event["tool_input"]["command"] = f"codex-copilot run status --run-id {self.run}"
        self.assertEqual(evaluate(self.run, event), {})
        event["tool_input"]["command"] = f"codex-copilot run verify --run-id {self.run} --review failed"
        self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
        event["tool_input"]["command"] = f"codex-copilot run status --run-id {self.run}; touch bad"
        self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
        event["tool_input"]["command"] = "git diff --no-ext-diff --no-textconv --stat"
        self.assertEqual(evaluate(self.run, event), {})
        event["tool_input"]["command"] = "git diff --output=/tmp/bad"
        self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
        event["tool_input"]["command"] = "./fake/git status"
        self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
        event["tool_input"]["command"] = None
        self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
        ex.close(run_id=self.run, outcome="paused")
        event["tool_input"]["command"] = "python3 unrelated_research.py"
        self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
        event["tool_input"]["command"] = f"codex-copilot run begin --run-id {self.run} --resume-consumed 1"
        self.assertEqual(evaluate(self.run, event), {})
        self.desktop("L1", "light", normal_calls=2, worst_calls=2, call_limit=2, resume_consumed=1)
        options = dict(kind="subagent", role="copilot_reviewer", phase="final_review", level="L1",
                       model="gpt-6.2-sol", effort="high", category="review")
        live = replace(quota(reset=1700002000), fetched_at=1700001500)
        with patch("codex_copilot.execution.time.time", return_value=1700001500):
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=replace(live, source="cache-fallback"), **options)
            request = uid()
            review = self.reserve(snapshot=live, request_id=request, **options)
            self.assertEqual(review["ordinal"], 2)
            self.assertEqual((review["effective_band"], review["route_band"]), ("red", "green"))
            self.assertTrue(self.reserve(snapshot=live, request_id=request, **options)["replayed"])
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=live, **options)
        self.assertEqual(candidate.read_text(encoding="utf-8"), "verified candidate")
        self.finish(review, session_id=uid())
        event["tool_input"]["command"] = f"codex-copilot run verify --run-id {self.run} --review failed"
        self.assertEqual(evaluate(self.run, event), {})
        with ex._database() as db:
            data = ex._load(db, self.run)
            data["review_after"] = review["ordinal"]
            ex._save(db, data)
        self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
        with ex._database() as db:
            data = ex._load(db, self.run)
            data["review_after"] = review["ordinal"] - 1
            ex._save(db, data)
        ex.verify_desktop(self.run, review="passed")
        self.assertEqual(ex.close(run_id=self.run, outcome="completed")["consumed"], 2)

    def test_recorded_red_window_requires_fresh_rollover(self):
        self.desktop("L1", "light", normal_calls=2, worst_calls=2, call_limit=2)
        worker = self.desktop_call("copilot_terra_worker", "implementation", "L1")
        self.finish(worker, session_id=uid())
        ex.verify_desktop(self.run, engineering="passed")
        opts = dict(kind="subagent", role="copilot_reviewer", phase="final_review", level="L1",
                    model="gpt-6.2-sol", effort="high", category="review")
        with patch("codex_copilot.execution.time.time", return_value=1700001000):
            red = replace(quota("red", reset=1700001100), fetched_at=1700001000)
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=red, **opts)
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=replace(red, band="green"), **opts)
        with patch("codex_copilot.execution.time.time", return_value=1700001200):
            stale = replace(quota(reset=1700001300), fetched_at=1700001000)
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=stale, **opts)
            live = replace(quota(reset=1700001300), fetched_at=1700001200)
            self.assertEqual(self.reserve(snapshot=live, **opts)["ordinal"], 2)

    def test_restrictive_observation_order_and_expired_live_snapshot(self):
        base = 1700001000
        self.desktop("L1", "light", normal_calls=2, worst_calls=2, call_limit=2)
        worker = self.desktop_call("copilot_terra_worker", "implementation", "L1")
        self.finish(worker, session_id=uid())
        ex.verify_desktop(self.run, engineering="passed")
        opts = dict(kind="subagent", role="copilot_reviewer", phase="final_review", level="L1",
                    model="gpt-6.2-sol", effort="high", category="review")
        with patch("codex_copilot.execution.time.time", return_value=base):
            for red in (replace(quota("red", reset=base + 100), fetched_at=base),
                        replace(quota("red", reset=base + 10), fetched_at=base - 1),
                        replace(quota("red", reset=base - 1), fetched_at=base)):
                with self.assertRaises(ex.ExecutionDenied):
                    self.reserve(snapshot=red, **opts)
            state = ex.status(self.run)
            self.assertEqual((state["red_observed_at"], state["red_windows"]),
                             (base, {"primary": base + 100}))
        with patch("codex_copilot.execution.time.time", return_value=base + 101):
            for snap in (replace(quota(reset=base + 100), fetched_at=base + 99),
                         replace(quota(reset=base + 200), fetched_at=base)):
                with self.assertRaises(ex.ExecutionDenied):
                    self.reserve(snapshot=snap, **opts)

    def test_pending_review_allows_reviewer_checks_and_parent_checkpoint_on_drift(self):
        from codex_copilot.resume_hook import evaluate

        self.desktop("L3", "heavy", normal_calls=3, worst_calls=3, call_limit=3)
        self.finish(self.desktop_call("copilot_planner", "planning", "L3"), session_id=uid())
        ex.accept_plan(self.run, uid())
        self.finish(self.desktop_call("copilot_terra_worker", "implementation", "L3"), session_id=uid())
        ex.verify_desktop(self.run, engineering="passed")
        reviewer = self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        session = uid()

        def check(command, **extra):
            event = dict(hook_event_name="PreToolUse", session_id=self.parent, tool_name="Bash",
                         tool_input={"command": command}, **extra)
            return evaluate(self.run, event)

        compare = "python3 tools/git_evidence.py --compare candidate.json"
        self.assertEqual(check(compare)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(check(compare, agent_id=session), {})
        # No trustworthy verdict was possible. Preserve the real receipt and
        # consumed slot without claiming a review finding or changing engineering.
        complete = (f"codex-copilot _delegate complete --run-id {self.run} --ordinal 3 "
                    f"--outcome failure --session-id {session}")
        self.assertEqual(check(complete), {})
        ex.complete(run_id=self.run, request_id=reviewer["request_id"], outcome="failure", session_id=session)
        for flag in ("--engineering failed", "--review failed", "--review passed"):
            result = check(f"codex-copilot run verify --run-id {self.run} {flag}")
            self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(check(f"codex-copilot run close --run-id {self.run} --outcome paused"), {})
        state = ex.close(run_id=self.run, outcome="paused")
        self.assertEqual((state["status"], state["review"], state["consumed"]), ("paused", "pending", 3))
        self.assertFalse(state["publication_eligible"])

    def test_resume_hook_authorized_alternate_and_bound_followup(self):
        from codex_copilot.resume_hook import evaluate
        base = 1700001000
        self.desktop("L1", "light", normal_calls=2, worst_calls=2, call_limit=2)
        worker = self.desktop_call("copilot_terra_worker", "implementation", "L1")
        self.finish(worker, session_id=uid())
        ex.verify_desktop(self.run, engineering="passed")
        with ex._database() as db:
            data = ex._load(db, self.run)
            data.update(effective_band="red", red_observed_at=base, red_windows={"primary": base + 100})
            ex._save(db, data)
        event = dict(hook_event_name="PreToolUse", session_id=self.parent, tool_name="Bash",
                     cwd=self.tmp.name, tool_input={"command": "python3 check_other_delivery.py"})
        fallback = dict(fallback_command=event["tool_input"]["command"], fallback_acceptance="check report output",
                        fallback_cwd=self.tmp.name)
        with patch("codex_copilot.execution.time.time", return_value=base + 1):
            self.assertIn("check report output", evaluate(self.run, event, **fallback)["hookSpecificOutput"]["additionalContext"])
            self.assertEqual(evaluate(self.run, event)["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertEqual(evaluate(self.run, dict(event, cwd="/"), **fallback)["hookSpecificOutput"]["permissionDecision"], "deny")
            expanded = "python3 alternate/*.py"
            expanded_event = dict(event, tool_input={"command": expanded})
            expanded_fallback = dict(fallback, fallback_command=expanded)
            self.assertEqual(evaluate(self.run, expanded_event, **expanded_fallback)["hookSpecificOutput"]["permissionDecision"], "deny")
            with ex._database() as db:
                data = ex._load(db, self.run)
                pending = dict(data["calls"][0], phase="final_review", role="copilot_reviewer", ordinal=2,
                               request_id=uid(), followup_id=uid(), session_id=uid(), outcome=None)
                data["calls"].append(pending)
                data["consumed"] += 1
                data["child_consumed"] += 1
                ex._save(db, data)
            self.assertEqual(evaluate(self.run, event, **fallback)["hookSpecificOutput"]["permissionDecision"], "deny")
            continuation = dict(event, tool_name="collaboration.followup_task", tool_input={"target": pending["session_id"]})
            self.assertEqual(evaluate(self.run, continuation), {})
            self.assertEqual(evaluate(self.run, dict(event, tool_name="send_input", tool_input={"id": pending["session_id"]})), {})
            continuation["tool_input"]["target"] = uid()
            self.assertEqual(evaluate(self.run, continuation)["hookSpecificOutput"]["permissionDecision"], "deny")
            spawn = dict(event, tool_name="collaboration.spawn_agent", tool_input={"agent_type": "copilot_reviewer"})
            self.assertEqual(evaluate(self.run, spawn)["hookSpecificOutput"]["permissionDecision"], "deny")
        with patch("codex_copilot.execution.time.time", return_value=base + 101):
            self.assertEqual(evaluate(self.run, event, **fallback)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_yellow_mandatory_pair_requires_a_closing_reserve(self):
        self.desktop("L1", "light", call_limit=1)
        with self.assertRaisesRegex(ex.ExecutionDenied, "closing reserve"):
            self.desktop_call("copilot_terra_worker", "implementation", "L1", "yellow")
        self.assertEqual(ex.status(self.run)["consumed"], 0)
        with self.assertRaisesRegex(ex.ExecutionDenied, "Terra and reviewer pair"):
            ex.authorize_write(self.run, quota("yellow"))
        ex.verify_desktop(self.run, engineering="passed")
        with self.assertRaisesRegex(ex.ExecutionDenied, "quota band"):
            self.desktop_call("copilot_reviewer", "final_review", "L1", "yellow")
        self.assertFalse(ex.status(self.run)["writing_started"])

    def test_light_l0_only_allows_required_review(self):
        self.desktop("L0", "light", call_limit=1)
        ex.authorize_write(self.run, quota("yellow"))
        ex.verify_desktop(self.run, engineering="passed")
        review = self.desktop_call("copilot_reviewer", "final_review", "L0", "yellow")
        self.finish(review, session_id=uid())
        self.assertEqual(ex.verify_desktop(self.run, review="passed")["consumed"], 1)

    def test_heavy_green_plans_writes_and_reviews_in_distinct_sessions(self):
        self.desktop("L3", "heavy", call_limit=3)
        with self.assertRaisesRegex(ex.ExecutionDenied, r"Plan \+ Spec"):
            ex.authorize_write(self.run, quota())
        planner = self.desktop_call("copilot_planner", "planning", "L3")
        with self.assertRaisesRegex(ex.ExecutionDenied, "completed independent"):
            ex.accept_plan(self.run, uid())
        with self.assertRaisesRegex(ex.ExecutionDenied, "separate session"):
            self.finish(planner, session_id=self.parent)
        planner_session = uid()
        self.finish(planner, session_id=planner_session)
        evidence = uid()
        self.assertEqual(ex.accept_plan(self.run, evidence)["plan_evidence"], evidence)
        worker = self.desktop_call("copilot_terra_worker", "implementation", "L3")
        self.finish(worker, session_id=uid())
        ex.verify_desktop(self.run, engineering="passed")
        review = self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        with self.assertRaisesRegex(ex.ExecutionDenied, "already bound"):
            self.finish(review, session_id=planner_session)
        self.finish(review, session_id=uid())
        ex.verify_desktop(self.run, review="passed")
        self.assertEqual(ex.close(run_id=self.run, outcome="completed")["consumed"], 3)

    def prepare_heavy_findings(self, writer="terra", **budget):
        self.desktop("L3", "heavy", **budget)
        self.finish(self.desktop_call("copilot_planner", "planning", "L3"), session_id=uid())
        ex.accept_plan(self.run, uid())
        implementation = None
        if writer == "terra":
            implementation = self.desktop_call("copilot_terra_worker", "implementation", "L3")
            self.finish(implementation, session_id=uid())
        else:
            ex.authorize_write(self.run, quota())
        ex.verify_desktop(self.run, engineering="passed")
        reviewer = self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        self.finish(reviewer, session_id=uid())
        ex.verify_desktop(self.run, review="failed")
        return implementation, reviewer

    def test_legacy_terra_call_limit_and_receipts_survive_green_refresh_and_resume(self):
        budget = dict(normal_calls=3, worst_calls=3, call_limit=3)
        writer, reviewer = self.prepare_heavy_findings(**budget)
        before = ex.close(run_id=self.run, outcome="paused")
        self.desktop("L3", "heavy", resume_consumed=3, **budget)
        with self.assertRaisesRegex(ex.ExecutionDenied, "review cannot be reserved"):
            ex.authorize_write(self.run, quota(reset=2000))
        with self.assertRaisesRegex(ex.ExecutionDenied, "closing reserve"):
            self.desktop_call("copilot_terra_worker", "implementation", "L3", followup_id=writer["request_id"])
        with self.assertRaisesRegex(ex.ExecutionDenied, "closing reserve"):
            self.desktop_call("copilot_final_reviewer", "final_review", "L3", followup_id=reviewer["request_id"])
        after = ex.status(self.run)
        self.assertEqual((after["current_band"], after["consumed"], after["child_consumed"]), ("green", 3, 3))
        self.assertEqual((after["policy"], after["calls"]), (before["policy"], before["calls"]))
        with self.assertRaisesRegex(ex.ExecutionDenied, "different budget"):
            self.desktop("L3", "heavy", review_rework="terra", normal_calls=3, worst_calls=5, call_limit=5)

    def test_legacy_parent_needs_remaining_review_capacity_to_write_again(self):
        self.prepare_heavy_findings(writer="parent", normal_calls=2, worst_calls=2, call_limit=2)
        before = ex.status(self.run)
        with self.assertRaisesRegex(ex.ExecutionDenied, "review cannot be reserved"):
            ex.authorize_write(self.run, quota(reset=2000))
        after = ex.status(self.run)
        self.assertEqual((after["consumed"], after["engineering"], after["review"]), (2, "passed", "failed"))
        self.assertEqual(after["calls"], before["calls"])

    def test_engineering_repair_is_preapproved_bound_and_once_only(self):
        budget = dict(review_rework="terra", normal_calls=3, worst_calls=6, call_limit=6,
                      engineering_rework=True)
        for invalid in (dict(review_rework=None), dict(worst_calls=5, call_limit=5), dict(call_limit=5)):
            with self.assertRaises(ex.ExecutionDenied):
                self.desktop("L3", "heavy", **(budget | invalid))
        self.desktop("L3", "heavy", **budget)
        self.finish(self.desktop_call("copilot_planner", "planning", "L3"), session_id=uid())
        ex.accept_plan(self.run, uid())
        with self.assertRaises(ex.ExecutionDenied):
            ex.verify_desktop(self.run, engineering="failed")
        writer = self.desktop_call("copilot_terra_worker", "implementation", "L3")
        session = uid()
        self.finish(writer, session_id=session)
        args = dict(followup_id=writer["request_id"], request_id=uid())
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_terra_worker", "implementation", "L3", **args)
        ex.verify_desktop(self.run, engineering="failed")
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_terra_worker", "implementation", "L3")
        with self.assertRaises(ex.ExecutionDenied):
            ex.authorize_write(self.run, quota())
        ex.close(run_id=self.run, outcome="paused")
        self.desktop("L3", "heavy", resume_consumed=2, **budget)
        repair = self.desktop_call("copilot_terra_worker", "implementation", "L3", **args)
        self.assertTrue(self.desktop_call("copilot_terra_worker", "implementation", "L3", **args)["replayed"])
        with self.assertRaises(ex.ExecutionDenied):
            self.finish(repair, session_id=uid())
        self.finish(repair, session_id=session)
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        ex.verify_desktop(self.run, engineering="failed")
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_terra_worker", "implementation", "L3", followup_id=writer["request_id"])
        self.assertEqual(ex.status(self.run)["consumed"], 3)

    def test_engineering_repair_parent_cannot_reopen_or_retrofit_opt_in(self):
        budget = dict(review_rework="parent", normal_calls=2, worst_calls=3, call_limit=3)
        self.desktop("L3", "heavy", **budget)
        with self.assertRaisesRegex(ex.ExecutionDenied, "different budget"):
            self.desktop("L3", "heavy", engineering_rework=True, **budget)
        self.run = uid()
        self.desktop("L3", "heavy", engineering_rework=True, **budget)
        self.finish(self.desktop_call("copilot_planner", "planning", "L3"), session_id=uid())
        ex.accept_plan(self.run, uid())
        ex.authorize_write(self.run, quota())
        ex.verify_desktop(self.run, engineering="failed")
        with patch.dict(os.environ, {"CODEX_THREAD_ID": uid()}), self.assertRaises(ex.ExecutionDenied):
            ex.authorize_write(self.run, quota())
        self.assertEqual(ex.authorize_write(self.run, quota()), ex.authorize_write(self.run, quota()))
        ex.verify_desktop(self.run, engineering="failed")
        with self.assertRaises(ex.ExecutionDenied):
            ex.authorize_write(self.run, quota())
        self.assertEqual(ex.status(self.run)["consumed"], 1)

    def test_heavy_terra_repairs_in_original_sessions_and_rechecks_new_candidate(self):
        budget = dict(review_rework="terra", normal_calls=3, worst_calls=5, call_limit=5)
        original_writer, original_review = self.prepare_heavy_findings(**budget)
        paused = ex.close(run_id=self.run, outcome="paused")
        self.desktop("L3", "heavy", resume_consumed=3, **budget)
        prior = ex.status(self.run)
        self.assertEqual((prior["status"], prior["policy"], prior["calls"]),
                         ("active", paused["policy"], paused["calls"]))
        with self.assertRaisesRegex(ex.ExecutionDenied, "original|Terra"):
            ex.authorize_write(self.run, quota())
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_final_reviewer", "final_review", "L3", followup_id=original_review["request_id"])
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_terra_worker", "implementation", "L3", followup_id=original_review["request_id"])
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_terra_worker", "implementation", "L3")
        options = dict(followup_id=original_writer["request_id"], request_id=uid())
        repair = self.desktop_call("copilot_terra_worker", "implementation", "L3", **options)
        self.assertEqual(repair["session_id"], prior["calls"][1]["session_id"])
        self.assertTrue(self.desktop_call("copilot_terra_worker", "implementation", "L3", **options)["replayed"])
        with self.assertRaisesRegex(ex.ExecutionDenied, "active write"):
            ex.verify_desktop(self.run, engineering="passed")
        with self.assertRaisesRegex(ex.ExecutionDenied, "different session"):
            self.finish(repair, session_id=uid())
        with self.assertRaisesRegex(ex.ExecutionDenied, "session"):
            self.finish(repair)
        ex.complete(run_id=self.run, request_id=repair["request_id"], outcome="unknown")
        with self.assertRaisesRegex(ex.ExecutionDenied, "active write"):
            ex.verify_desktop(self.run, engineering="passed")
        self.finish(repair, session_id=repair["session_id"])
        with self.assertRaises(ex.ExecutionDenied):
            ex.verify_desktop(self.run, review="passed")
        with self.assertRaisesRegex(ex.ExecutionDenied, "engineering verification"):
            self.desktop_call("copilot_final_reviewer", "final_review", "L3", followup_id=original_review["request_id"])
        ex.verify_desktop(self.run, engineering="passed")
        with self.assertRaises(ex.ExecutionDenied):
            self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        recheck = self.desktop_call("copilot_final_reviewer", "final_review", "L3", followup_id=original_review["request_id"])
        self.assertEqual(recheck["session_id"], prior["calls"][2]["session_id"])
        self.finish(recheck, session_id=recheck["session_id"])
        ex.verify_desktop(self.run, review="passed")
        state = ex.close(run_id=self.run, outcome="completed")
        self.assertTrue(state["publication_eligible"])
        self.assertEqual((state["consumed"], state["calls"][:3]), (5, prior["calls"]))

    def test_heavy_parent_repair_requires_original_thread_and_stops_after_recheck(self):
        _, original_review = self.prepare_heavy_findings(
            writer="parent", review_rework="parent", normal_calls=2, worst_calls=3, call_limit=3)
        with patch.dict(os.environ, {"CODEX_THREAD_ID": uid()}):
            with self.assertRaisesRegex(ex.ExecutionDenied, "original Desktop thread"):
                ex.authorize_write(self.run, quota())
        state = ex.authorize_write(self.run, quota())
        self.assertEqual((state["consumed"], state["engineering"], state["review"]), (2, "pending", "pending"))
        self.assertEqual(ex.authorize_write(self.run, quota())["rework_review_ordinal"], 2)
        with self.assertRaises(ex.ExecutionDenied):
            ex.verify_desktop(self.run, review="passed")
        ex.verify_desktop(self.run, engineering="passed")
        recheck = self.desktop_call("copilot_final_reviewer", "final_review", "L3", followup_id=original_review["request_id"])
        self.finish(recheck, session_id=recheck["session_id"])
        ex.verify_desktop(self.run, review="failed")
        with self.assertRaises(ex.ExecutionDenied):
            ex.authorize_write(self.run, quota())
        with self.assertRaisesRegex(ex.ExecutionDenied, "incomplete"):
            ex.close(run_id=self.run, outcome="completed")
        self.assertEqual(ex.status(self.run)["consumed"], 3)

    def test_heavy_rework_requires_bound_verdict_and_compatible_review_configuration(self):
        from codex_copilot.delegation import _ROLE_CONFIGURATION
        self.desktop("L3", "heavy", review_rework="parent", normal_calls=2, worst_calls=3, call_limit=3)
        self.finish(self.desktop_call("copilot_planner", "planning", "L3"), session_id=uid())
        ex.accept_plan(self.run, uid())
        ex.authorize_write(self.run, quota())
        ex.verify_desktop(self.run, engineering="passed")
        first_review = self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        with self.assertRaisesRegex(ex.ExecutionDenied, "completed bound reviewer"):
            ex.verify_desktop(self.run, review="failed")
        self.finish(first_review, session_id=uid())
        with self.assertRaisesRegex(ex.ExecutionDenied, "first-review findings"):
            ex.authorize_write(self.run, quota())
        ex.verify_desktop(self.run, review="failed")
        with self.assertRaisesRegex(ex.ExecutionDenied, "cannot be replaced"):
            ex.verify_desktop(self.run, review="passed")
        with patch.object(ex, "ROLE_CONFIGURATION", {**_ROLE_CONFIGURATION, "copilot_final_reviewer": ("gpt-6.1-sol", "high")}):
            with self.assertRaisesRegex(ex.ExecutionDenied, "original model and effort"):
                ex.authorize_write(self.run, quota())
        self.assertEqual(ex.status(self.run)["consumed"], 2)

    def test_live_rollover_recovers_pending_terra_repair_and_original_reviewer(self):
        budget = dict(review_rework="terra", normal_calls=3, worst_calls=5, call_limit=5)
        writer, reviewer = self.prepare_heavy_findings(**budget)
        base = 1700001000
        args = dict(kind="subagent", category="subagent", phase="implementation", role="copilot_terra_worker",
                    model="gpt-6.1-terra", effort="high", level="L3", followup_id=writer["request_id"])
        yellow = replace(quota("yellow", used=60, reset=base + 100), fetched_at=base,
                         secondary=Window(15, 85, 10080, base + 900))
        with patch("codex_copilot.execution.time.time", return_value=base):
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=yellow, **args)
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=replace(yellow, primary=Window(5, 95, 300, base + 100), band="green"), **args)
        prior = ex.close(run_id=self.run, outcome="paused")
        self.desktop("L3", "heavy", resume_consumed=3, **budget)
        fresh = replace(quota(reset=base + 300), fetched_at=base + 105, secondary=yellow.secondary)
        with patch("codex_copilot.execution.time.time", return_value=base + 105):
            for bad in (replace(fresh, source="cache-fallback"), replace(fresh, source="cache"),
                        replace(fresh, fetched_at=base + 40), replace(fresh, fetched_at=base + 106),
                        replace(fresh, secondary=None), replace(fresh, secondary=Window(10, 90, 300, base + 900)),
                        replace(fresh, secondary=Window(10, 90, 10080, base + 899))):
                with self.assertRaises(ex.ExecutionDenied):
                    self.reserve(snapshot=bad, **args)
            self.assertEqual(ex.status(self.run)["calls"], prior["calls"])
            self.assertEqual(ex.status(self.run)["route_band"], "yellow")
            with patch.dict(os.environ, {"CODEX_THREAD_ID": uid()}), self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=fresh, **args)
            repair = self.reserve(snapshot=fresh, **args)
            self.assertEqual((repair["effective_band"], repair["route_band"], repair["ordinal"]), ("yellow", "green", 4))
            self.finish(repair, session_id=repair["session_id"])
            ex.verify_desktop(self.run, engineering="passed")
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=fresh, **args)
            review = self.reserve(snapshot=fresh, role="copilot_final_reviewer", category="review",
                                  phase="final_review", model="gpt-6.2-sol", effort="high", level="L3",
                                  kind="subagent", followup_id=reviewer["request_id"])
            self.finish(review, session_id=review["session_id"])
            ex.verify_desktop(self.run, review="passed")
            closed = ex.close(run_id=self.run, outcome="completed")
            self.assertEqual((closed["consumed"], closed["policy"]), (5, prior["policy"]))

    def test_temporary_unavailability_does_not_erase_a_proven_window(self):
        self.desktop("L3", "heavy", review_rework="parent", normal_calls=2, worst_calls=3, call_limit=3)
        self.finish(self.desktop_call("copilot_planner", "planning", "L3"), session_id=uid())
        ex.accept_plan(self.run, uid())
        base = 1700001000
        yellow = replace(quota("yellow", used=60, reset=base + 100), fetched_at=base)
        green = replace(quota(reset=base + 500), fetched_at=base + 105)
        with patch("codex_copilot.execution.time.time", return_value=base):
            for invalid in (yellow, replace(green, fetched_at=base), unknown_snapshot("offline")):
                with self.assertRaises(ex.ExecutionDenied):
                    ex.authorize_write(self.run, invalid)
            self.assertEqual(ex.status(self.run)["route_windows"], {"primary": base + 100})
        with patch("codex_copilot.execution.time.time", return_value=base + 105):
            result = ex.authorize_write(self.run, green)
        self.assertEqual((result["route_band"], result["effective_band"]), ("green", "unknown"))

    def test_weekly_restriction_survives_primary_rollover_before_parent_write(self):
        self.desktop("L3", "heavy", review_rework="parent", normal_calls=2, worst_calls=3, call_limit=3)
        self.finish(self.desktop_call("copilot_planner", "planning", "L3"), session_id=uid())
        ex.accept_plan(self.run, uid())
        base = 1700001000
        red = replace(quota("red", used=76, reset=base + 100), fetched_at=base,
                      secondary=Window(75, 25, 10080, base + 400))
        green = replace(quota(reset=base + 700), fetched_at=base + 105,
                        secondary=Window(5, 95, 10080, base + 400))
        for snap, band in ((red, "red"), (green, "yellow")):
            with patch("codex_copilot.execution.time.time", return_value=snap.fetched_at):
                with self.assertRaises(ex.ExecutionDenied):
                    ex.authorize_write(self.run, snap)
                self.assertEqual(ex.status(self.run)["route_band"], band)
        with patch("codex_copilot.execution.time.time", return_value=base + 405):
            result = ex.authorize_write(self.run, replace(green, fetched_at=base + 405,
                                                          secondary=Window(5, 95, 10080, base + 999)))
        self.assertEqual((result["consumed"], result["route_band"], result["effective_band"]), (1, "green", "red"))

    def test_planning_after_reset_keeps_observed_allowance_guard(self):
        base = 1700001000
        red = replace(quota("critical", used=95, reset=base + 100), fetched_at=base)
        green = replace(quota(reset=base + 300), fetched_at=base + 101)
        for guard in (None, 10):
            self.run = uid()
            with patch("codex_copilot.execution.cached_quota", return_value=red):
                self.desktop("L3", "heavy", quota_limit_pp=guard)
            args = dict(kind="subagent", category="subagent", phase="planning", role="copilot_planner",
                        model="gpt-6.2-sol", effort="high", level="L3")
            with patch("codex_copilot.execution.time.time", return_value=base), self.assertRaises(ex.ExecutionDenied):
                self.reserve(snapshot=red, **args)
            with patch("codex_copilot.execution.time.time", return_value=base + 101):
                if guard:
                    with self.assertRaisesRegex(ex.ExecutionDenied, "allowance guard"):
                        self.reserve(snapshot=green, **args)
                    self.assertTrue(ex.status(self.run)["quota_guard_blocked"])
                else:
                    self.assertEqual(self.reserve(snapshot=green, **args)["route_band"], "green")
                self.assertEqual(ex.status(self.run)["consumed"], 0 if guard else 1)

    def test_heavy_repair_blocks_on_low_quota_even_after_refresh(self):
        for band in ("yellow", "red", "critical", "unknown"):
            with self.subTest(band=band):
                self.run = uid()
                writer, _ = self.prepare_heavy_findings(
                    review_rework="terra", normal_calls=3, worst_calls=5, call_limit=5)
                for current in (band, "green"):
                    with self.assertRaises(ex.ExecutionDenied):
                        self.desktop_call("copilot_terra_worker", "implementation", "L3",
                                          current, followup_id=writer["request_id"])
                state = ex.status(self.run)
                self.assertEqual((state["current_band"], state["effective_band"], state["consumed"]),
                                 ("green", band, 3))

    def test_heavy_recheck_still_needs_green_after_an_authorized_repair(self):
        _, reviewer = self.prepare_heavy_findings(
            writer="parent", review_rework="parent", normal_calls=2, worst_calls=3, call_limit=3)
        ex.authorize_write(self.run, quota())
        ex.verify_desktop(self.run, engineering="passed")
        with self.assertRaisesRegex(ex.ExecutionDenied, "quota band"):
            self.desktop_call("copilot_final_reviewer", "final_review", "L3", "yellow",
                              followup_id=reviewer["request_id"])
        self.assertEqual(ex.status(self.run)["consumed"], 2)
        with self.assertRaisesRegex(ex.ExecutionDenied, "incomplete"):
            ex.close(run_id=self.run, outcome="completed")

    def test_heavy_yellow_has_no_planning_or_writer_even_with_grant(self):
        self.desktop("L2", "heavy", call_limit=3)
        grant = self.grant(phase="planning", category="subagent")
        with self.assertRaisesRegex(ex.ExecutionDenied, "quota band"):
            self.desktop_call("copilot_planner", "planning", "L2", "yellow", grant_id=grant["grant_id"])
        with self.assertRaises(ex.ExecutionDenied):
            ex.authorize_write(self.run, quota())
        state = ex.status(self.run)
        self.assertEqual((state["consumed"], state["writing_started"], state["effective_band"]), (0, False, "yellow"))

    def test_new_native_l3_cannot_skip_the_heavy_workflow(self):
        ex.begin(run_id=self.run, normal_calls=1, worst_calls=1, call_limit=1, reserve_calls=1)
        with self.assertRaisesRegex(ex.ExecutionDenied, "budgeted heavy workflow"):
            self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        self.assertEqual(ex.status(self.run)["consumed"], 0)

    def test_heavy_parent_keeps_review_slot_and_rejects_second_writer(self):
        self.desktop("L2", "heavy", call_limit=3)
        planner = self.desktop_call("copilot_planner", "planning", "L2")
        self.finish(planner, session_id=uid())
        ex.accept_plan(self.run, uid())
        ex.authorize_write(self.run, quota())
        with self.assertRaisesRegex(ex.ExecutionDenied, "current writer"):
            self.desktop_call("copilot_terra_worker", "implementation", "L2")
        ex.verify_desktop(self.run, engineering="passed")
        self.assertEqual(self.desktop_call("copilot_reviewer", "final_review", "L2")["child_ordinal"], 2)

    def test_heavy_parent_preflight_honors_observed_allowance_and_window(self):
        with patch("codex_copilot.execution.cached_quota", return_value=quota()):
            self.desktop("L2", "heavy", call_limit=3, quota_limit_pp=10, quota_reserve_pp=2)
        planner = self.desktop_call("copilot_planner", "planning", "L2")
        self.finish(planner, session_id=uid())
        ex.accept_plan(self.run, uid())
        for snapshot in (quota(used=18), quota(used=21), quota(reset=2000)):
            with self.subTest(snapshot=snapshot), self.assertRaisesRegex(ex.ExecutionDenied, "allowance guard"):
                ex.authorize_write(self.run, snapshot)
        self.assertFalse(ex.status(self.run)["writing_started"])

    def test_reclassified_parent_cannot_reopen_when_reviewer_cannot_follow(self):
        self.desktop("L1", "light", call_limit=2)
        ex.authorize_write(self.run, quota())
        ex.verify_desktop(self.run, engineering="passed")
        review = self.desktop_call("copilot_reviewer", "final_review", "L1")
        self.finish(review, session_id=uid())
        ex.reclassify(self.run, "L2", "standard")
        with self.assertRaisesRegex(ex.ExecutionDenied, "existing reviewer cannot continue"):
            ex.authorize_write(self.run, quota())

    def test_parent_cannot_write_while_final_reviewer_is_active(self):
        self.desktop("L3", "heavy", call_limit=3)
        planner = self.desktop_call("copilot_planner", "planning", "L3")
        self.finish(planner, session_id=uid())
        ex.accept_plan(self.run, uid())
        ex.authorize_write(self.run, quota())
        ex.verify_desktop(self.run, engineering="passed")
        self.desktop_call("copilot_final_reviewer", "final_review", "L3")
        with self.assertRaisesRegex(ex.ExecutionDenied, "existing reviewer cannot continue"):
            ex.authorize_write(self.run, quota())
        self.assertEqual(ex.status(self.run)["consumed"], 2)

    def test_desktop_write_is_bound_to_parent_and_rejects_read_only_worker(self):
        self.desktop("L1", "light", call_limit=2)
        with self.assertRaisesRegex(ex.ExecutionDenied, "read-only request"):
            self.desktop_call("copilot_terra_worker", "implementation", "L1", read_only=True)
        ex.authorize_write(self.run, quota())
        with patch.dict(os.environ, {"CODEX_THREAD_ID": uid()}):
            with self.assertRaisesRegex(ex.ExecutionDenied, "original Desktop thread"):
                ex.authorize_write(self.run, quota())
        self.assertEqual(ex.status(self.run)["consumed"], 0)

    def test_managed_unknown_writer_must_have_a_bound_definitive_receipt(self):
        self.desktop("L1", "light", call_limit=2, self_review=True)
        worker = self.desktop_call("copilot_terra_worker", "implementation", "L1")
        ex.complete(run_id=self.run, request_id=worker["request_id"], outcome="unknown")
        with self.assertRaisesRegex(ex.ExecutionDenied, "current writer"):
            ex.authorize_write(self.run, quota())
        ex.complete(run_id=self.run, request_id=worker["request_id"], outcome="cancelled", session_id=uid())
        self.assertTrue(ex.authorize_write(self.run, quota())["writing_started"])
        self.assertEqual(ex.status(self.run)["consumed"], 1)

    def test_missing_or_partial_budget_permits_only_offline(self):
        ex.begin(run_id=self.run)
        self.preflight()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve()
        with self.assertRaises(ex.ExecutionDenied):
            ex.begin(run_id=uid(), call_limit=4)

    def test_preflight_is_required_and_unknown_quota_never_expands_bulk(self):
        self.begin()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve()
        self.preflight()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(snapshot=unknown_snapshot("test"))
        self.assertEqual(ex.status(self.run)["consumed"], 0)
        self.assertEqual(ex.status(self.run)["effective_band"], "unknown")

    def test_green_does_not_override_total_budget_or_final_reserve(self):
        self.begin(call_limit=2, reserve_calls=1)
        self.preflight()
        call = self.reserve()
        self.finish(call)
        grant = self.grant(count=10)
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(grant_id=grant["grant_id"])
        review = self.reserve(kind="subagent", role="copilot_reviewer", category="review", phase="final_review")
        ex.complete(run_id=self.run, request_id=review["request_id"], outcome="failure")
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(kind="subagent", role="copilot_reviewer", category="review", phase="final_review")

    def test_grant_is_scoped_single_use_and_cannot_reset_budget(self):
        self.begin()
        self.preflight()
        grant = self.grant()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(snapshot=quota("critical"), grant_id=grant["grant_id"], category="repair")
        self.reserve(snapshot=quota("critical"), grant_id=grant["grant_id"])
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(grant_id=grant["grant_id"])
        self.assertEqual(self.grant(grant_id=grant["grant_id"])["remaining"], 0)
        with self.assertRaises(ex.ExecutionDenied):
            self.begin(call_limit=100)

    def test_expired_grant_and_authorization_declaration(self):
        self.begin()
        self.preflight()
        with self.assertRaises(ex.ExecutionDenied):
            self.grant(user_authorized=False)
        with patch("codex_copilot.execution.time.time", return_value=100):
            grant = self.grant(expires_in=1)
        with patch("codex_copilot.execution.time.time", return_value=102):
            with self.assertRaises(ex.ExecutionDenied):
                self.reserve(grant_id=grant["grant_id"])

    def test_restrictive_observation_survives_denial_and_natural_window_reset(self):
        self.begin()
        self.preflight()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(snapshot=quota("critical"))
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(snapshot=quota("green", reset=2000))
        state = ex.status(self.run)
        self.assertEqual((state["current_band"], state["effective_band"]), ("green", "critical"))
        grant = self.grant()
        self.reserve(grant_id=grant["grant_id"])
        self.assertEqual(ex.status(self.run)["consumed"], 1)

    def test_idempotent_reservation_claim_and_completion_survive_reopen(self):
        self.begin()
        self.preflight()
        request = uid()
        call = self.reserve(request_id=request)
        self.assertTrue(self.reserve(request_id=request)["replayed"])
        self.assertTrue(ex.claim_model(run_id=self.run, request_id=request))
        self.assertFalse(ex.claim_model(run_id=self.run, request_id=request))
        session = uid()
        self.finish(call, session_id=session)
        self.finish(call, session_id=session)
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(request_id=request, category="repair")
        with self.assertRaises(ex.ExecutionDenied):
            ex.complete(run_id=self.run, request_id=request, outcome="failure")
        self.assertEqual(ex.status(self.run)["consumed"], 1)

    def test_parallel_reservations_never_overspend(self):
        self.begin(call_limit=1)
        self.preflight()
        def attempt(_):
            try:
                self.reserve()
                return True
            except ex.ExecutionDenied:
                return False
        with ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(sum(pool.map(attempt, range(12))), 1)
        self.assertEqual(ex.status(self.run)["consumed"], 1)

    def test_rotation_does_not_restore_budget(self):
        self.begin(call_limit=1)
        self.preflight()
        self.reserve()
        record({"run_id": self.run, "event": "test"})
        metrics_path().unlink()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve()

    def test_unknown_corrupt_or_unwritable_state_fails_closed(self):
        path = Path(self.tmp.name) / "execution.sqlite3"
        path.write_bytes(b"unknown user file")
        with self.assertRaises(ex.ExecutionDenied):
            self.begin()
        self.assertEqual(path.read_bytes(), b"unknown user file")
        path.unlink()
        self.begin()
        with patch("codex_copilot.execution.sqlite3.connect", side_effect=sqlite3.OperationalError("secret /path")):
            with self.assertRaisesRegex(ex.ExecutionDenied, "Execution state unavailable") as error:
                self.reserve()
            self.assertNotIn("secret", str(error.exception))
        with closing(sqlite3.connect(path)) as db, db:
            data = json.loads(db.execute("SELECT payload FROM runs").fetchone()[0])
            data["consumed"] = -1
            db.execute("UPDATE runs SET payload=?", (json.dumps(data),))
        with self.assertRaises(ex.ExecutionDenied):
            ex.status(self.run)

    def test_failed_cancelled_unknown_calls_remain_consumed(self):
        self.begin(call_limit=3)
        self.preflight()
        for outcome in ("failure", "cancelled", "unknown"):
            call = self.reserve()
            ex.complete(run_id=self.run, request_id=call["request_id"], outcome=outcome)
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve()

    def test_session_followup_cannot_relabel_or_overlap(self):
        self.begin()
        self.preflight()
        call = self.reserve()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(followup_id=call["request_id"])
        self.finish(call, session_id=uid())
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(followup_id=call["request_id"], effort="low")
        next_call = self.reserve(followup_id=call["request_id"])
        self.assertEqual(next_call["session_id"], ex.status(self.run)["calls"][0]["session_id"])
        with self.assertRaises(ex.ExecutionDenied):
            self.finish(next_call, session_id=uid())

    def test_model_upgrade_keeps_old_session_readable_without_rebinding_or_refund(self):
        from codex_copilot.delegation import _ROLE_CONFIGURATION
        self.begin()
        options = dict(kind="subagent", role="copilot_reviewer", phase="final_review", category="review")
        with patch.object(ex, "ROLE_CONFIGURATION", {**_ROLE_CONFIGURATION, "copilot_reviewer": ("gpt-6.1-sol", "high")}):
            call = self.reserve(**options, model="gpt-6.1-sol")
            self.finish(call, session_id=uid())
        self.assertEqual(ex.status(self.run)["calls"][0]["model"], "gpt-6.1-sol")
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(**options, request_id=call["request_id"], model="gpt-6.1-sol")
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(**options, request_id=call["request_id"])
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(**options, followup_id=call["request_id"])
        self.assertEqual(ex.status(self.run)["consumed"], 1)

    def test_data_plane_rejects_legacy_or_premium_models_and_extra_efforts(self):
        self.begin()
        self.preflight()
        for model, effort in (("gpt-6.1-sol", "medium"), ("gpt-6.2-astra", "medium"),
                              ("gpt-6.2-sol", "high"), ("gpt-6.2-sol", "ultra")):
            with self.subTest(model=model, effort=effort), self.assertRaises(ex.ExecutionDenied):
                self.reserve(model=model, effort=effort)
        self.assertEqual(ex.status(self.run)["consumed"], 0)

    def test_writer_slot_cannot_be_reopened_by_grant(self):
        self.begin()
        first = self.reserve(kind="subagent", role="copilot_worker", phase="implementation", category="subagent")
        grant = self.grant(phase="implementation", category="subagent")
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(kind="subagent", role="copilot_worker", phase="implementation", category="subagent", grant_id=grant["grant_id"])
        ex.complete(run_id=self.run, request_id=first["request_id"], outcome="unknown")
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(kind="subagent", role="copilot_worker", phase="implementation", category="subagent", grant_id=grant["grant_id"])

    def worker(self, role, **kwargs):
        options = dict(kind="subagent", role=role, phase="implementation", category="subagent",
                       model="gpt-6.1-terra" if role == "copilot_terra_worker" else "gpt-6.2-sol",
                       effort="high" if role == "copilot_terra_worker" else "medium", level="L1")
        options.update(kwargs)
        return self.reserve(**options)

    def test_sol_and_terra_workers_share_unresolved_writer_slot_even_with_grant(self):
        roles = ("copilot_worker", "copilot_terra_worker")
        for first_role in roles:
            for second_role in roles:
                with self.subTest(first=first_role, second=second_role):
                    self.run = uid()
                    self.begin()
                    first = self.worker(first_role)
                    grant = self.grant(phase="implementation", category="subagent")
                    for outcome in (None, "unknown"):
                        if outcome:
                            ex.complete(run_id=self.run, request_id=first["request_id"], outcome=outcome)
                        with self.subTest(outcome=outcome), self.assertRaisesRegex(ex.ExecutionDenied, "writer slot"):
                            self.worker(second_role, grant_id=grant["grant_id"])
                    self.assertEqual(ex.status(self.run)["consumed"], 1)
                    self.assertEqual(ex.status(self.run)["grants"][0]["remaining"], 1)

    def test_parallel_sol_and_terra_requests_claim_only_one_writer(self):
        self.begin()
        def attempt(role):
            try:
                self.worker(role)
                return True
            except ex.ExecutionDenied:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(attempt, ("copilot_worker", "copilot_terra_worker"))), 1)
        self.assertEqual(ex.status(self.run)["consumed"], 1)

    def test_terra_followup_pins_session_and_retains_review_reserve(self):
        self.begin(call_limit=3, reserve_calls=1)
        first = self.worker("copilot_terra_worker")
        self.finish(first, session_id=uid())
        grant = self.grant(phase="implementation", category="subagent")
        with self.assertRaisesRegex(ex.ExecutionDenied, "Follow-up cannot change"):
            self.worker("copilot_worker", followup_id=first["request_id"], grant_id=grant["grant_id"])
        continuation = self.worker("copilot_terra_worker", followup_id=first["request_id"],
                                   grant_id=grant["grant_id"])
        self.assertEqual(continuation["session_id"], ex.status(self.run)["calls"][0]["session_id"])
        self.finish(continuation, session_id=continuation["session_id"])
        extra = self.grant(phase="implementation", category="subagent")
        with self.assertRaisesRegex(ex.ExecutionDenied, "closing reserve"):
            self.worker("copilot_terra_worker", grant_id=extra["grant_id"])
        self.assertEqual(ex.status(self.run)["consumed"], 2)

    def test_failed_terra_worker_releases_writer_without_refunding_attempt(self):
        self.begin()
        first = self.worker("copilot_terra_worker")
        ex.complete(run_id=self.run, request_id=first["request_id"], outcome="failure")
        grant = self.grant(phase="implementation", category="subagent")
        self.worker("copilot_worker", grant_id=grant["grant_id"])
        self.assertEqual(ex.status(self.run)["consumed"], 2)

    def review(self, **kwargs):
        options = dict(kind="subagent", role="copilot_reviewer", effort="high",
                       category="review", phase="final_review")
        options.update(kwargs)
        return self.reserve(**options)

    def test_second_fresh_final_review_is_denied_for_green_levels_and_profiles(self):
        for level, profile, role, fallback in (
            ("L1", "balanced", "copilot_reviewer", False),
            ("L2", "balanced", "copilot_reviewer", False),
            ("L3", "balanced", "copilot_final_reviewer", False),
            ("L3", "conservative", "copilot_final_reviewer", False),
            ("L3", "premium", "copilot_astra_final_reviewer", False),
            ("L3", "premium", "copilot_reviewer", True),
        ):
            with self.subTest(level=level, profile=profile, role=role):
                self.run = uid()
                self.begin()
                options = dict(level=level, profile=profile, role=role,
                               model="gpt-6.3-astra" if role == "copilot_astra_final_reviewer" else "gpt-6.2-sol",
                               astra_unavailable=fallback)
                call = self.review(**options)
                self.finish(call, session_id=uid())
                with self.assertRaisesRegex(ex.ExecutionDenied, "This run already used its final-review session; recheck with a follow-up of that reviewer session or obtain a bounded user grant"):
                    self.review(**options)
                self.assertEqual(ex.status(self.run)["child_consumed"], 1)

    def test_green_reviewer_followup_uses_second_slot(self):
        for level, role in (("L1", "copilot_reviewer"), ("L2", "copilot_reviewer"),
                            ("L3", "copilot_final_reviewer")):
            with self.subTest(level=level):
                self.run = uid()
                self.begin()
                call = self.review(level=level, role=role)
                session = uid()
                self.finish(call, session_id=session)
                followup = self.review(level=level, role=role, followup_id=call["request_id"])
                self.assertEqual(followup["session_id"], session)
                self.assertEqual(ex.status(self.run)["child_consumed"], 2)

    def test_investigator_then_final_review_leaves_no_followup_slot(self):
        self.begin()
        scout = self.reserve(kind="subagent", category="subagent", role="copilot_investigator",
                             phase="exploration", level="L3")
        self.finish(scout)
        review = self.review(level="L3", role="copilot_final_reviewer")
        self.finish(review, session_id=uid())
        with self.assertRaisesRegex(ex.ExecutionDenied, "cumulative child cap reached"):
            self.review(level="L3", role="copilot_final_reviewer", followup_id=review["request_id"])

    def test_bounded_grant_allows_second_fresh_final_review(self):
        self.begin()
        self.finish(self.review())
        grant = self.grant(phase="final_review", category="review")
        call = self.review(grant_id=grant["grant_id"])
        self.assertIsNone(call["followup_id"])
        self.assertEqual(ex.status(self.run)["grants"][0]["remaining"], 0)

    def test_legacy_consumption_retains_existing_final_slot(self):
        self.begin(resume_consumed=1)
        call = self.review(level="L3", role="copilot_final_reviewer")
        self.assertEqual(call["child_ordinal"], 2)
        self.finish(call, session_id=uid())
        with self.assertRaises(ex.ExecutionDenied):
            self.review(level="L3", role="copilot_final_reviewer", followup_id=call["request_id"])

    def test_stages_require_real_calls_paired_scoring_and_bounded_batches(self):
        self.begin(comparison=True, smoke_calls=2, pilot_calls=2, batch_calls=2, call_limit=10)
        self.preflight()
        with self.assertRaises(ex.ExecutionDenied):
            ex.checkpoint(run_id=self.run, stage="smoke", outcome="success", evidence_id=uid())
        self.finish(self.reserve())
        self.finish(self.reserve(category="scoring"))
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve()
        ex.checkpoint(run_id=self.run, stage="smoke", outcome="success", evidence_id=uid(), scored=True)
        self.finish(self.reserve())
        self.finish(self.reserve(category="scoring"))
        with self.assertRaises(ex.ExecutionDenied):
            ex.checkpoint(run_id=self.run, stage="pilot", outcome="success", evidence_id=uid())
        ex.checkpoint(run_id=self.run, stage="pilot", outcome="success", evidence_id=uid(), paired=True, scored=True)
        self.finish(self.reserve())
        self.finish(self.reserve(category="scoring"))
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve()
        ex.checkpoint(run_id=self.run, stage="batch", outcome="success", evidence_id=uid(), paired=True, scored=True)
        self.finish(self.reserve())

    def test_two_blockers_pause_until_new_offline_diagnosis_evidence(self):
        self.begin()
        self.preflight()
        for _ in range(2):
            ex.checkpoint(run_id=self.run, stage="smoke", outcome="blocked", blocker="protocol")
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve()
        self.preflight()
        self.assertEqual(ex.status(self.run)["stage"], "smoke")
        self.reserve()

    def test_paused_stage_cannot_be_unpaused_by_different_blocker_or_old_success(self):
        self.begin()
        self.preflight()
        self.finish(self.reserve())
        for _ in range(2):
            ex.checkpoint(run_id=self.run, stage="smoke", outcome="blocked", blocker="protocol")
        ex.checkpoint(run_id=self.run, stage="smoke", outcome="blocked", blocker="runtime")
        self.assertTrue(ex.status(self.run)["paused"])
        with self.assertRaises(ex.ExecutionDenied):
            ex.checkpoint(run_id=self.run, stage="smoke", outcome="success", evidence_id=uid())
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve()

    def test_repeated_pause_resume_with_the_same_confirmed_count(self):
        self.begin(resume_consumed=0)
        for _ in range(3):
            ex.close(run_id=self.run, outcome="paused")
            self.assertEqual(self.begin(resume_consumed=0)["status"], "active")

    def test_unknown_outcome_blocks_stage_expansion_and_completed_close(self):
        self.begin()
        ex.checkpoint(run_id=self.run, stage="offline", outcome="success", evidence_id=uid(), engineering="passed", review="passed")
        self.finish(self.reserve())
        call = self.reserve()
        ex.complete(run_id=self.run, request_id=call["request_id"], outcome="unknown")
        with self.assertRaises(ex.ExecutionDenied):
            ex.checkpoint(run_id=self.run, stage="smoke", outcome="success", evidence_id=uid(), engineering="passed", review="passed")
        # Acceptance fields alone cannot make an unresolved run complete.
        with self.assertRaises(ex.ExecutionDenied):
            ex.close(run_id=self.run, outcome="completed")

    def test_durable_resume_does_not_depend_on_metrics_readability(self):
        self.begin()
        ex.close(run_id=self.run, outcome="paused")
        with patch("codex_copilot.metrics.records_for_run", side_effect=OSError("metrics unreadable")):
            self.assertEqual(self.begin(resume_consumed=0)["status"], "active")
            with self.assertRaises(ex.ExecutionDenied):
                self.begin(run_id=uid())

    def test_status_opens_sqlite_read_only(self):
        self.begin()
        connect = sqlite3.connect
        with patch("codex_copilot.execution.sqlite3.connect", wraps=connect) as spy:
            ex.status(self.run)
        self.assertIn("?mode=ro", spy.call_args.args[0])

    def test_engineering_success_does_not_complete_comparison(self):
        self.begin(comparison=True)
        ex.checkpoint(run_id=self.run, stage="offline", outcome="success", evidence_id=uid(), engineering="passed", review="passed")
        with self.assertRaises(ex.ExecutionDenied):
            ex.close(run_id=self.run, outcome="completed")
        self.assertFalse(ex.status(self.run)["publication_eligible"])
        ex.close(run_id=self.run, outcome="paused")
        state = self.begin(resume_consumed=0, comparison=True)
        self.assertEqual(state["status"], "active")
        self.assertEqual(state["effect"], "pending")

    def test_legacy_trace_requires_confirmed_count_and_never_lowers_it(self):
        record({"event": "subagent_dispatched", "run_id": self.run, "subagent_ordinal": 90,
                "quota_band": "critical", "profile": "balanced", "task_level": "L3"})
        with self.assertRaises(ex.ExecutionDenied):
            self.begin(call_limit=100)
        with self.assertRaises(ex.ExecutionDenied):
            self.begin(call_limit=100, resume_consumed=89)
        state = self.begin(call_limit=100, resume_consumed=90)
        self.assertEqual(state["consumed"], 90)
        self.assertEqual(state["effective_band"], "critical")

    def test_observed_guard_reuses_start_snapshot_and_never_overrides_limit(self):
        with patch("codex_copilot.execution.cached_quota", return_value=quota(used=10)):
            self.begin(quota_limit_pp=10, quota_reserve_pp=2)
        self.preflight()
        self.reserve(snapshot=quota(used=17))
        grant = self.grant()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(snapshot=quota(used=18), grant_id=grant["grant_id"])
        # Closing review may use the reserve, but not the absolute observed limit.
        self.reserve(kind="subagent", role="copilot_reviewer", category="review", phase="final_review", snapshot=quota(used=19))
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(kind="subagent", role="copilot_reviewer", category="review", phase="final_review", snapshot=quota(used=20))

    def test_observed_guard_rejects_cross_window_without_rebasing(self):
        with patch("codex_copilot.execution.cached_quota", return_value=quota()):
            self.begin(quota_limit_pp=10)
        self.preflight()
        with self.assertRaises(ex.ExecutionDenied):
            self.reserve(snapshot=quota(reset=2000))
        self.assertEqual(ex.status(self.run)["consumed"], 0)

    def test_budget_state_does_not_start_measurement_or_store_content(self):
        with patch("codex_copilot.execution.cached_quota") as cached:
            self.begin()
            cached.assert_not_called()
        self.assertFalse((Path(self.tmp.name)/"measurement.json").exists())
        with self.assertRaises(ex.ExecutionDenied):
            ex.checkpoint(run_id=self.run, stage="offline", outcome="success", evidence_id="private prompt")
        raw = (Path(self.tmp.name)/"execution.sqlite3").read_bytes()
        self.assertNotIn(b"private prompt", raw)
