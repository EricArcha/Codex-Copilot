import json
import os
import shutil
import tempfile
import unittest
import uuid
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from codex_copilot.cli import main, _parser
from codex_copilot import execution
from codex_copilot.config_edit import apply_updates
from codex_copilot.config_policy import REQUIRED_CONFIG
from codex_copilot.quota import unknown_snapshot
from codex_copilot.release_identity import check


def uid():
    return str(uuid.uuid4())


class ExecutionCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": self.tmp.name, "CODEX_THREAD_ID": uid()})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.run = uid()

    def invoke(self, args):
        output, error = StringIO(), StringIO()
        with redirect_stdout(output), redirect_stderr(error):
            code = main(args)
        return code, json.loads(output.getvalue()) if output.getvalue() else None, error.getvalue()

    def test_recovery_options_and_candidate_through_cli(self):
        from tests.test_recovery import observation
        from codex_copilot.quota import get_quota
        root = Path(self.tmp.name) / "codex"
        shutil.copytree(Path(__file__).resolve().parents[1] / "agents", root / "agents")
        (root / "config.toml").write_text(apply_updates("", REQUIRED_CONFIG)[0], encoding="utf-8")
        self.enterContext(patch.dict(os.environ, CODEX_HOME=str(root)))
        self.enterContext(patch("codex_copilot.model_policy.catalog",
                                return_value=set(execution.ROLE_CONFIGURATION.values())))
        self.enterContext(patch("codex_copilot.quota._read_rpc_result", return_value=observation()))
        get_quota(refresh=True)
        def invoke(*args):
            code, result, error = self.invoke([*args, "--run-id", self.run])
            self.assertEqual(code, 0, error)
            return result

        begin = ["run", "begin", "--profile", "balanced", "--reserve-calls", "1"]
        invoke(*begin, "--workflow", "light", "--task-level", "L1", "--normal-calls", "2",
               "--worst-calls", "4", "--call-limit", "4", "--light-review-rework")
        self.assertEqual(self.invoke(["run", "status", "--run-id", self.run, "--pre-review-recovery"])[0], 1)
        self.run = uid()
        invoke(*begin, "--workflow", "heavy", "--task-level", "L3", "--normal-calls", "3",
               "--worst-calls", "6", "--call-limit", "6", "--review-rework", "terra", "--pre-review-recovery")
        dispatch = ["_delegate", "dispatch", "--profile", "balanced", "--task-level", "L3"]
        complete = ["_delegate", "complete", "--outcome", "success"]
        invoke(*dispatch, "--role", "copilot_planner", "--phase", "planning", "--request-id", uid())
        invoke(*complete, "--ordinal", "1", "--session-id", uid())
        invoke("run", "accept-plan", "--evidence-id", uid())
        writer = [*dispatch, "--role", "copilot_terra_worker", "--phase", "implementation"]
        request, session, candidate = uid(), uid(), uid()
        invoke(*writer, "--request-id", request)
        invoke("_delegate", "complete", "--outcome", "failure", "--ordinal", "2",
               "--no-candidate", "--session-id", session)
        retry = invoke(*writer, "--request-id", uid(), "--followup-id", request, "--recovery-evidence-id", uid())
        self.assertEqual(retry["session_id"], session)
        invoke(*complete, "--ordinal", "3", "--session-id", session)
        invoke("run", "verify", "--engineering", "passed", "--evidence-id", candidate)
        invoke(*dispatch, "--role", "copilot_final_reviewer", "--phase", "final_review",
               "--request-id", uid(), "--candidate-id", candidate)
        invoke(*complete, "--ordinal", "4", "--session-id", uid())
        self.assertEqual(invoke("run", "verify", "--review", "passed", "--evidence-id", candidate)["next_action"],
                         "complete")

    def test_lifecycle_and_bounded_user_grant(self):
        code, state, _ = self.invoke(["run", "begin", "--run-id", self.run, "--normal-calls", "1", "--worst-calls", "2", "--call-limit", "2", "--reserve-calls", "1"])
        self.assertEqual(code, 0)
        self.assertEqual(state["consumed"], 0)
        grant = uid()
        args = ["grant", "--run-id", self.run, "--grant-id", grant, "--phase", "final_review", "--category", "review"]
        self.assertEqual(self.invoke(args)[0], 1)
        self.assertEqual(self.invoke(args + ["--user-authorized"])[1]["remaining"], 1)
        self.assertEqual(self.invoke(["run", "checkpoint", "--run-id", self.run, "--stage", "offline", "--outcome", "success", "--evidence-id", uid(), "--engineering", "passed", "--review", "passed"])[0], 0)
        self.assertEqual(self.invoke(["run", "close", "--run-id", self.run, "--outcome", "completed"])[0], 0)

    def test_model_command_rejects_arbitrary_overrides(self):
        args = ["model", "exec", "--run-id", self.run, "--request-id", uid(), "--category", "generation"]
        for extra in (["--model", "other"], ["-c", "anything=true"], ["--sandbox", "danger-full-access"]):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                _parser().parse_args(args + extra)

    def test_desktop_cli_keeps_self_review_separate_from_independent_review(self):
        arguments = ["--run-id", self.run]
        result = self.invoke(["run", "begin", *arguments, "--workflow", "light", "--task-level", "L1",
                             "--profile", "balanced", "--normal-calls", "1", "--worst-calls", "2",
                             "--call-limit", "2", "--reserve-calls", "1", "--self-review"])
        self.assertEqual(result[0], 0, result[2])
        self.assertFalse(result[1]["independent_review"])
        with patch("codex_copilot.delegation.get_quota", return_value=unknown_snapshot("test")):
            self.assertEqual(self.invoke(["run", "authorize-write", *arguments])[0], 0)
        verdict = self.invoke(["run", "verify", *arguments, "--engineering", "passed", "--review", "self_passed"])
        self.assertEqual(verdict[1]["review"], "self_passed")
        self.assertTrue(self.invoke(["run", "reclassify", *arguments])[1]["independent_review"])
        self.assertEqual(self.invoke(["run", "close", *arguments, "--outcome", "completed"])[0], 1)

    @patch("codex_copilot.model_policy.catalog", return_value={("gpt-6.3-astra", "high"), ("gpt-6.2-sol", "high"), ("gpt-6.1-terra", "high")})
    def test_desktop_heavy_rework_uses_the_native_dispatch_cli_for_both_writers(self, catalog):
        home = Path(self.tmp.name) / "codex"
        shutil.copytree(Path(__file__).resolve().parents[1] / "agents", home / "agents")
        (home / "config.toml").write_text(apply_updates("", REQUIRED_CONFIG)[0], encoding="utf-8")
        green = replace(unknown_snapshot("test"), band="green", source="app-server")
        with patch.dict(os.environ, {"CODEX_HOME": str(home)}), patch(
                "codex_copilot.delegation.get_quota", return_value=green) as get_quota:
            for writer, normal, limit, engineering in (
                ("terra", 3, 5, False), ("parent", 2, 3, False),
                ("terra", 3, 6, True), ("parent", 2, 3, True),
            ):
                with self.subTest(writer=writer, engineering=engineering):
                    self.run = uid()

                    def run(command, action, *args):
                        code, result, error = self.invoke([command, action, "--run-id", self.run, *args])
                        self.assertEqual(code, 0, error)
                        return result

                    def dispatch(role, phase, original=None):
                        followup = ("--followup-id", original["request_id"]) if original else ()
                        receipt = run("_delegate", "dispatch", "--task-level", "L3", "--profile", "balanced",
                                      "--request-id", uid(), "--role", role, "--phase", phase, *followup)
                        self.assertFalse(receipt["replayed"])
                        session_id = original["session_id"] if original else uid()
                        if original:
                            self.assertEqual(receipt["session_id"], session_id)
                        run("_delegate", "complete", "--ordinal", str(receipt["subagent_ordinal"]),
                            "--outcome", "success", "--session-id", session_id)
                        return dict(receipt, session_id=session_id)

                    run("run", "begin", "--workflow", "heavy", "--task-level", "L3", "--profile", "balanced",
                        "--review-rework", writer, "--normal-calls", str(normal), "--worst-calls", str(limit),
                        "--call-limit", str(limit), "--reserve-calls", "1",
                        *(["--engineering-rework"] if engineering else []))
                    dispatch("copilot_planner", "planning")
                    run("run", "accept-plan", "--evidence-id", uid())
                    implementation = None
                    if writer == "terra":
                        implementation = dispatch("copilot_terra_worker", "implementation")
                    else:
                        run("run", "authorize-write")
                    if engineering:
                        run("run", "verify", "--engineering", "failed")
                        if implementation:
                            dispatch("copilot_terra_worker", "implementation", implementation)
                        else:
                            run("run", "authorize-write")
                        state = run("run", "status")
                        self.assertTrue(state["engineering_rework_used"])
                        self.assertEqual((state["engineering"], state["review"]), ("pending", "pending"))
                    run("run", "verify", "--engineering", "passed")
                    reviewer = dispatch("copilot_final_reviewer", "final_review")
                    run("run", "verify", "--review", "failed")
                    before = run("run", "status")
                    if implementation:
                        dispatch("copilot_terra_worker", "implementation", implementation)
                    else:
                        run("run", "authorize-write")
                    run("run", "verify", "--engineering", "passed")
                    dispatch("copilot_final_reviewer", "final_review", reviewer)
                    run("run", "verify", "--review", "passed")
                    closed = run("run", "close", "--outcome", "completed")
                    self.assertEqual((closed["consumed"], closed["calls"][:before["consumed"]]), (limit, before["calls"]))
                    self.assertTrue(closed["publication_eligible"])
            self.assertTrue(all(call.kwargs == {"refresh": True} for call in get_quota.call_args_list))

    def test_uuid_errors_never_persist_user_content(self):
        self.assertEqual(self.invoke(["run", "begin", "--run-id", "user private task"])[0], 1)
        self.assertFalse((Path(self.tmp.name)/"execution.sqlite3").exists())

    def test_project_identity_does_not_fall_back_to_global_values_or_change_config(self):
        with patch("codex_copilot.release_identity.subprocess.run") as run:
            run.return_value.returncode = 1
            run.return_value.stdout = ""
            self.assertFalse(check()["ready"])
            self.assertEqual(run.call_count, 2)
            for call in run.call_args_list:
                self.assertIn("--local", call.args[0])
                self.assertNotIn("--global", call.args[0])

    def test_project_identity_checks_effective_author_and_committer_without_exposing_them(self):
        from types import SimpleNamespace
        responses = ["Project", "project@example.invalid", "Project <project@example.invalid> 1 +0000", "Other <private@example.invalid> 1 +0000"]
        with patch("codex_copilot.release_identity.subprocess.run", side_effect=[SimpleNamespace(returncode=0, stdout=x) for x in responses]):
            result = check()
        self.assertFalse(result["ready"])
        self.assertNotIn("private@example", json.dumps(result))
