"""Offline C02 and D10 scenarios. No actual child or model calls."""
import ast
import json
import os
import sqlite3
import tempfile
import time
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from codex_copilot import execution as ex, role_policy
from codex_copilot.model_policy import ROLE_CONFIGURATION
from codex_copilot.quota import get_quota


def uid():
    return str(uuid.uuid4())


def observation():
    return dict(accountId="synthetic", ordinaryUsageAllowed=True, rateLimits=dict(
        primary=dict(windowDurationMins=300, resetsAt=int(time.time()) + 600, usedPercent=10)))


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.enterContext(patch.dict(os.environ, CODEX_COPILOT_STATE_DIR=tmp.name, CODEX_THREAD_ID=uid()))
        with patch("codex_copilot.quota._read_rpc_result", return_value=observation()):
            self.live = get_quota(refresh=True)
        self.yellow = replace(self.live, band="yellow", primary=replace(
            self.live.primary, remaining_percent=45, used_percent=55))

    def begin(self, light=False, **changes):
        self.run = uid()
        self.level = "L1" if light else "L3"
        options = (dict(workflow="light", light_review_rework=True, normal_calls=2, worst_calls=4, call_limit=4)
                   if light else dict(workflow="heavy", pre_review_recovery=True, review_rework="terra",
                                      normal_calls=3, worst_calls=6, call_limit=6))
        self.options = dict(options, run_id=self.run, task_level=self.level, profile="balanced", reserve_calls=1)
        return ex.begin(**(self.options | changes))

    def call(self, phase="implementation", original=None, **changes):
        role = {"planning": "copilot_planner", "implementation": "copilot_terra_worker",
                "final_review": "copilot_reviewer" if self.level == "L1" else "copilot_final_reviewer"}[phase]
        model, effort = ROLE_CONFIGURATION[role]
        args = dict(run_id=self.run, request_id=uid(), kind="subagent", phase=phase, snapshot=self.live,
                    category="review" if phase == "final_review" else "subagent", level=self.level,
                    role=role, model=model, effort=effort, profile="balanced",
                    followup_id=original["request_id"] if original else None)
        return ex.reserve(**(args | changes))

    def finish(self, reservation, outcome="success", **kwargs):
        kwargs.setdefault("session_id", reservation["session_id"] or uid())
        return ex.complete(run_id=self.run, request_id=reservation["request_id"], outcome=outcome, **kwargs)

    def planned(self):
        self.begin()
        self.finish(self.call("planning"))
        ex.accept_plan(self.run, uid())

    def freeze(self):
        evidence = uid()
        ex.verify_desktop(self.run, engineering="passed", evidence_id=evidence)
        return evidence

    def review(self, candidate, verdict="failed", original=None):
        call = self.finish(self.call("final_review", original, candidate_id=candidate))
        ex.verify_desktop(self.run, review=verdict, evidence_id=candidate)
        return call

    def test_c02_no_candidate_then_findings_preserve_sessions_and_reserve(self):
        self.planned()
        first = self.finish(self.call(), "failure", no_candidate=True)
        self.assertEqual(ex.status(self.run)["next_action"], "recover_no_candidate")
        self.assertRaises(ex.ExecutionDenied, self.finish, first, "failure")
        self.assertRaises(ex.ExecutionDenied, self.call, original=first)
        self.assertRaises(ex.ExecutionDenied, self.freeze)
        request, proof = uid(), uid()
        def retry():
            return self.call(original=first, recovery_evidence_id=proof, request_id=request)
        with ThreadPoolExecutor(2) as workers:
            calls = list(workers.map(lambda _: retry(), range(2)))
        self.assertEqual(sorted(c["replayed"] for c in calls), [False, True])
        retry_call = calls[0]
        self.assertRaises(ex.ExecutionDenied, self.call, original=first, request_id=request, recovery_evidence_id=uid())
        self.assertRaises(ex.ExecutionDenied, self.finish, retry_call, session_id=uid())
        writer = self.finish(retry_call)
        self.assertEqual(writer["session_id"], first["session_id"])
        candidate = self.freeze()
        reviewer = self.review(candidate)
        self.assertRaises(ex.ExecutionDenied, self.call, original=first, candidate_id=candidate)
        self.finish(self.call(original=writer, candidate_id=candidate))
        new = self.freeze()
        self.review(new, "passed", reviewer)
        result = ex.close(run_id=self.run, outcome="completed")
        self.assertEqual((result["consumed"], result["remaining_calls"]), (6, 0))
        self.assertEqual(result["pre_review_used"], "recover_no_candidate")
        self.assertEqual(result["calls"][1]["outcome"], "failure")
        self.assertTrue(result["publication_eligible"])

    def test_only_one_pre_review_opportunity(self):
        for failed in (False, True):
            self.planned()
            if failed:
                original = self.finish(self.call(), "failure", no_candidate=True)
                repair = self.call(original=original, recovery_evidence_id=uid())
            else:
                original = self.finish(self.call())
                ex.verify_desktop(self.run, engineering="failed")
                self.assertRaises(ex.ExecutionDenied, self.call, original=original, recovery_evidence_id=uid())
                repair = self.call(original=original)
            self.assertRaises(ex.ExecutionDenied, self.finish, repair, "failure", no_candidate=True)
            self.finish(repair)
            state = ex.verify_desktop(self.run, engineering="failed")
            self.assertEqual(state["next_action"], "checkpoint")
            self.assertRaises(ex.ExecutionDenied, self.call, original=repair)
            self.assertRaises(ex.ExecutionDenied, self.freeze)

    def test_no_resumption_on_unknown_partial_cancelled_or_changed_account(self):
        for outcome in ("failure", "cancelled", "unknown"):
            self.planned()
            first = self.finish(self.call(), outcome)
            self.assertRaises(ex.ExecutionDenied, self.call, original=first, recovery_evidence_id=uid())
            self.assertRaises(ex.ExecutionDenied, self.freeze)
        self.planned()
        first = self.finish(self.call(), "failure", no_candidate=True)
        for snapshot in (replace(self.live, scope="new"), replace(self.live, source="cache"),
                         replace(self.live, secondary=self.live.primary), self.yellow):
            self.assertRaises(ex.ExecutionDenied, self.call, original=first, recovery_evidence_id=uid(),
                              snapshot=snapshot)
        self.assertRaises(ex.ExecutionDenied, self.call, original=first, recovery_evidence_id=uid())
        self.assertEqual(ex.status(self.run)["consumed"], 2)

    def test_d10_two_findings_and_concurrent_last_review(self):
        self.begin(light=True)
        writer = self.finish(self.call())
        self.assertRaises(ex.ExecutionDenied, ex.authorize_write, self.run, self.live)
        frozen = self.freeze()
        self.assertRaises(ex.ExecutionDenied, self.call, "final_review", candidate_id=uid())
        reviewer = self.finish(self.call("final_review", candidate_id=frozen))
        self.assertRaises(ex.ExecutionDenied, ex.verify_desktop, self.run, review="failed", evidence_id=uid())
        ex.verify_desktop(self.run, review="failed", evidence_id=frozen)
        self.assertRaises(ex.ExecutionDenied, ex.close, run_id=self.run, outcome="completed")
        self.assertRaises(ex.ExecutionDenied, self.call, original=writer, candidate_id=uid())
        self.assertRaises(ex.ExecutionDenied, self.call, candidate_id=frozen)
        self.finish(self.call(original=writer, candidate_id=frozen))
        self.assertRaises(ex.ExecutionDenied, ex.verify_desktop, self.run, engineering="passed", evidence_id=frozen)
        candidate = self.freeze()
        self.assertRaises(ex.ExecutionDenied, self.call, "final_review", candidate_id=candidate)
        def recheck(_):
            try:
                return self.call("final_review", reviewer, candidate_id=candidate)
            except ex.ExecutionDenied:
                return None
        with ThreadPoolExecutor(2) as workers:
            winners = list(filter(None, workers.map(recheck, range(2))))
        self.assertEqual(len(winners), 1)
        self.finish(winners[0])
        result = ex.verify_desktop(self.run, review="failed", evidence_id=candidate)
        self.assertEqual((result["next_action"], result["remaining_calls"]), ("checkpoint", 0))
        self.assertRaises(ex.ExecutionDenied, ex.close, run_id=self.run, outcome="completed")

    def test_light_early_success_and_stopping_conditions(self):
        for outcome in ("success", "failure", "unknown", "cancelled"):
            self.begin(light=True)
            writer = self.finish(self.call())
            candidate = self.freeze()
            self.finish(self.call("final_review", candidate_id=candidate), outcome)
            if outcome == "success":
                ex.verify_desktop(self.run, review="passed", evidence_id=candidate)
                self.assertEqual(ex.close(run_id=self.run, outcome="completed")["consumed"], 2)
            else:
                self.assertRaises(ex.ExecutionDenied, ex.verify_desktop, self.run, review="failed", evidence_id=candidate)
            self.assertRaises(ex.ExecutionDenied, self.call, original=writer, candidate_id=candidate)

    def test_recovery_contract_fixed_across_restart_and_legacy_runs(self):
        for change in (dict(review_rework="parent"), dict(engineering_rework=True), dict(call_limit=7),
                       dict(light_review_rework=True), dict(resume_consumed=0)):
            self.assertRaises(ex.ExecutionDenied, self.begin, **change)
        for change in (dict(self_review=True), dict(task_level="L0"), dict(worst_calls=3), dict(reserve_calls=2)):
            self.assertRaises(ex.ExecutionDenied, self.begin, light=True, **change)
        with patch("codex_copilot.execution.cached_quota", return_value=replace(self.yellow, source="cache")):
            self.assertRaises(ex.ExecutionDenied, self.begin, light=True)
        self.begin(light=True, worst_calls=2, call_limit=2, light_review_rework=False)
        self.assertRaises(ex.ExecutionDenied, ex.begin, **self.options)
        self.assertRaises(ex.ExecutionDenied, self.finish, self.call(), "failure", no_candidate=True)
        self.begin(light=True)
        writer = self.finish(self.call())
        frozen = self.freeze()
        self.review(frozen)
        self.assertRaises(ex.ExecutionDenied, ex.reclassify, self.run, "L3", "heavy")
        ex.close(run_id=self.run, outcome="paused")
        self.assertRaises(ex.ExecutionDenied, ex.begin, **self.options, resume_consumed=0)
        self.assertEqual(ex.begin(**self.options, resume_consumed=2)["remaining_calls"], 2)
        with patch.dict(os.environ, CODEX_THREAD_ID=uid()):
            self.assertRaises(ex.ExecutionDenied, self.call, original=writer, candidate_id=frozen)
        self.assertRaises(ex.ExecutionDenied, self.call, original=writer, snapshot=self.yellow, candidate_id=frozen)
        self.assertEqual(ex.status(self.run)["eligibility"], "green_required")
        self.assertRaises(ex.ExecutionDenied, self.call, original=writer, candidate_id=frozen)
        with closing(sqlite3.connect(self.directory / "execution.sqlite3")) as db, db:
            data = json.loads(db.execute("SELECT payload FROM runs WHERE run_id=?", (self.run,)).fetchone()[0])
            self.assertEqual(data["schema"], 2)
            data["policy"]["call_limit"] += 1
            db.execute("UPDATE runs SET payload=? WHERE run_id=?", (json.dumps(data), self.run))
        self.assertRaises(ex.ExecutionDenied, ex.status, self.run)

    def test_policy_dependency_direction(self):
        for mod in (ex, role_policy):
            tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [getattr(node, "module", "") or "", *(n.name for n in node.names)]
                    self.assertFalse(any("delegation" in name for name in names))
                    if mod is role_policy:
                        self.assertIn(node.module, {"__future__", "typing", "model_policy", "routing"})

    def test_plan_labels_do_not_change_capacity_or_preference(self):
        from codex_copilot.cli import _advice, _parser
        from codex_copilot.quota import snapshot_from_result
        from codex_copilot.routing import Profile, TaskLevel, QuotaBand, route_for
        args = _parser().parse_args(["status", "--task-shape", "multi-stage", "--task-level", "L3",
                                     "--ready", "--desktop-persistent-available"])
        self.enterContext(patch("codex_copilot.cli.active_profile", return_value=Profile.BALANCED))
        self.enterContext(patch("codex_copilot.cli.require_dispatch_config"))
        self.enterContext(patch("codex_copilot.delegation.dispatch_spec", return_value=type(
            "Spec", (), dict(model="gpt-6.2-sol", effort="high"))()))
        catalog = self.enterContext(patch("codex_copilot.model_policy.catalog",
            return_value={("gpt-6.3-astra", "persistent"), ("gpt-6.2-sol", "high")}))
        for remaining in (95, 50, 20, 5, None):
            decisions = []
            for plan in ("plus", "pro", "prolite", "business", "enterprise", "edu", "future"):
                raw = observation()
                raw["rateLimits"]["planType"] = plan
                if remaining is None:
                    raw["rateLimits"].pop("primary")
                    raw["rateLimits"]["credits"] = {"balance": "999"}
                else:
                    raw["rateLimits"]["primary"]["usedPercent"] = 100 - remaining
                snapshot = snapshot_from_result(raw)
                advice = _advice(args, snapshot)
                self.assertEqual(advice["profile"], "balanced")
                self.assertEqual(advice["mode"] == "offer_persistent", remaining == 95)
                decisions.append((advice, route_for(QuotaBand(snapshot.band), TaskLevel.L3)))
            self.assertTrue(all(d == decisions[0] for d in decisions))
        self.assertEqual(_advice(args, self.yellow)["mode"], "pause")
        args.desktop_persistent_available = False
        self.assertEqual(_advice(args, self.live)["reason"], "desktop_access_unverified")
        args.desktop_persistent_available = True
        args.task_shape = "iteration"
        self.assertEqual(_advice(args, self.live)["mode"], "offer_persistent")
        for change in (dict(source="cache"), dict(permission="legacy"), dict(scope=None), dict(fetched_at=10)):
            self.assertEqual(_advice(args, replace(self.live, **change))["mode"], "ordinary")
        for capability in (None, set(), {("gpt-6.3-astra", "persistent")}):
            catalog.return_value = capability
            self.assertEqual(_advice(args, self.live)["mode"], "ordinary")
        args.ready = False
        self.assertEqual(_advice(args, self.live)["mode"], "pause")
        args.ready = True
        args.task_shape = "single"
        self.assertEqual(_advice(args, self.live)["mode"], "ordinary")
        args.task_shape = "blocked"
        self.assertEqual(_advice(args, self.live)["mode"], "pause")
        self.assertEqual(_advice(args, replace(self.live, permission="denied"))["reason"], "denied")

    def test_advice_uses_only_one_status_read_and_never_writes_preferences(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from codex_copilot.cli import main
        out = StringIO()
        with patch("codex_copilot.cli.get_quota", return_value=self.live) as read, redirect_stdout(out), patch(
                "codex_copilot.cli.set_profile") as write, patch("codex_copilot.model_policy.catalog") as catalog:
            self.assertEqual(main(["status", "--task-shape", "single", "--ready", "--json"]), 0)
            read.assert_called_once()
            write.assert_not_called()
            catalog.assert_not_called()
        self.assertEqual(json.loads(out.getvalue())["advice"]["mode"], "ordinary")
