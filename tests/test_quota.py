import copy
import json
import os
import sqlite3
import tempfile
import time
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from codex_copilot import quota as q
from codex_copilot.quota import _atomic_json, get_quota, snapshot_from_result


class QuotaTests(unittest.TestCase):
    def test_overlapping_cache_writes_use_independent_temporary_files(self):
        barrier = threading.Barrier(2, timeout=5)
        replace_lock = threading.Lock()
        real_replace = os.replace

        def replace_when_both_writers_are_ready(source, target):
            barrier.wait()
            with replace_lock:
                real_replace(source, target)

        with tempfile.TemporaryDirectory() as temp, patch(
            "codex_copilot.quota.os.replace", side_effect=replace_when_both_writers_are_ready
        ), ThreadPoolExecutor(max_workers=2) as pool:
            cache = Path(temp) / "quota-cache.json"
            writes = [pool.submit(_atomic_json, cache, {"snapshot": value}) for value in (1, 2)]
            for write in writes:
                write.result(timeout=6)
            self.assertIn(json.loads(cache.read_text()), ({"snapshot": 1}, {"snapshot": 2}))
            self.assertEqual(list(Path(temp).iterdir()), [cache])

    def test_uses_separate_window_capacity_thresholds(self):
        result = {
            "rateLimits": {
                "primary": {"usedPercent": 20, "windowDurationMins": 300},
                "secondary": {"usedPercent": 75, "windowDurationMins": 10080},
                "planType": "plus",
            }
        }
        snapshot = snapshot_from_result(result)
        self.assertEqual(snapshot.effective_remaining_percent, 25)
        self.assertEqual(snapshot.band, "yellow")

    def test_healthy_unknown_duration_windows_allow_standard_capacity(self):
        snapshot = snapshot_from_result(
            {"rateLimits": {"primary": {"usedPercent": 14}, "secondary": {"usedPercent": 49}}}
        )
        self.assertEqual(snapshot.band, "green")

    def test_reached_state_is_critical(self):
        result = {
            "rateLimits": {
                "primary": {"usedPercent": 1},
                "rateLimitReachedType": "weekly",
            }
        }
        self.assertEqual(snapshot_from_result(result).band, "critical")

    def test_null_windows_are_unknown(self):
        self.assertEqual(snapshot_from_result({"rateLimits": {}}).band, "unknown")

    def test_credits_and_api_key_style_empty_limits(self):
        result = {
            "rateLimits": {"primary": {"usedPercent": 5}, "planType": "plus"},
            "rateLimitResetCredits": {"availableCount": 3},
        }
        self.assertEqual(snapshot_from_result(result).reset_credits_available, 3)
        self.assertEqual(snapshot_from_result({"rateLimits": {}}).source, "app-server")

    def test_single_window_plan_keeps_its_existing_capacity_classification(self):
        snapshot = snapshot_from_result({"rateLimits": {"primary": {"usedPercent": 5}}})
        self.assertEqual(snapshot.band, "green")

    def test_five_hour_only_window_uses_five_hour_thresholds(self):
        cases = [(55, "green"), (50, "green"), (49, "yellow"), (30, "yellow"),
                 (29, "red"), (10, "red"), (9, "critical")]
        for remaining, expected in cases:
            with self.subTest(remaining=remaining):
                snapshot = snapshot_from_result({"rateLimits": {
                    "primary": {"usedPercent": 100 - remaining, "windowDurationMins": 300}}})
                self.assertEqual(snapshot.band, expected)

    def test_timeout_login_failure_and_unavailable_are_unknown(self):
        failures = [
            TimeoutError("timed out"),
            RuntimeError("not logged in"),
            FileNotFoundError("codex missing"),
        ]
        for failure in failures:
            with self.subTest(failure=type(failure).__name__), tempfile.TemporaryDirectory() as temp:
                with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}, clear=False), patch(
                    "codex_copilot.quota._read_rpc_result", side_effect=failure
                ):
                    snapshot = get_quota(refresh=True)
                    self.assertEqual(snapshot.band, "unknown")
                    self.assertIsNotNone(snapshot.error_category)
                    self.assertNotIn("secret-token", snapshot.error)

    def test_cache_write_failure_preserves_live_quota_and_sanitizes_error(self):
        fixture = json.loads((Path(__file__).parent / "fixtures" / "quota-green.json").read_text())["result"]
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch(
            "codex_copilot.quota._read_rpc_result", return_value=fixture
        ), patch("codex_copilot.quota._atomic_json", side_effect=PermissionError("secret/path")):
            snapshot = get_quota(refresh=True)
        self.assertEqual(snapshot.band, "green")
        self.assertEqual(snapshot.source, "app-server")
        self.assertEqual(snapshot.error_category, "state_write_failed")
        self.assertTrue(snapshot.retryable)
        self.assertNotIn("secret", json.dumps(snapshot.to_dict()))

    def test_denied_cache_reads_never_escape_or_leak_paths(self):
        for refresh in (False, True):
            with self.subTest(refresh=refresh), tempfile.TemporaryDirectory() as temp, patch.dict(
                os.environ, {"CODEX_COPILOT_STATE_DIR": temp}
            ), patch("codex_copilot.quota.Path.read_text", side_effect=PermissionError("/secret/quota-cache.json")), patch(
                "codex_copilot.quota._read_rpc_result", side_effect=TimeoutError("secret-token")
            ):
                snapshot = get_quota(refresh=refresh)
            self.assertEqual(snapshot.band, "unknown")
            self.assertEqual(snapshot.error_category, "timeout")
            self.assertNotIn("secret", json.dumps(snapshot.to_dict()))

    def test_old_cache_without_diagnostics_is_readable(self):
        fixture = json.loads((Path(__file__).parent / "fixtures" / "quota-green.json").read_text())["result"]
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch(
            "codex_copilot.quota._read_rpc_result", return_value=fixture
        ):
            get_quota(refresh=True)
            path = Path(temp) / "quota-cache.json"
            raw = json.loads(path.read_text())
            raw.pop("error_category"); raw.pop("retryable")
            path.write_text(json.dumps(raw))
            snapshot = q.cached_quota()
        self.assertEqual(snapshot.source, "cache")
        self.assertIsNone(snapshot.error_category)

    def test_rpc_authentication_error_is_sanitized(self):
        from codex_copilot.quota import QuotaReadError
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch(
            "codex_copilot.quota._read_rpc_result", side_effect=QuotaReadError("authentication_failed")
        ):
            snapshot = get_quota(refresh=True)
        self.assertEqual(snapshot.band, "unknown")
        self.assertFalse(snapshot.retryable)
        self.assertEqual(snapshot.error_category, "authentication_failed")

    def test_fixture_and_cache(self):
        root = Path(__file__).parent
        fixture = root / "fixtures" / "quota-green.json"
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch(
                    "codex_copilot.quota._read_rpc_result", return_value=json.loads(fixture.read_text())["result"]):
                snapshot = get_quota(refresh=True)
                self.assertEqual(snapshot.band, "green")
                self.assertEqual(snapshot.reset_credits_available, 2)
                self.assertTrue((Path(temp) / "quota-cache.json").exists())

    def test_refresh_failure_cannot_reuse_recent_success(self):
        fixture = Path(__file__).parent / "fixtures" / "quota-green.json"
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch(
                    "codex_copilot.quota._read_rpc_result", return_value=json.loads(fixture.read_text())["result"]):
                get_quota(refresh=True)
            with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}, clear=False), patch(
                "codex_copilot.quota._read_rpc_result", side_effect=TimeoutError("timed out")
            ):
                snapshot = get_quota(refresh=True)
        self.assertEqual(snapshot.band, "unknown")
        self.assertEqual(snapshot.source, "unavailable")
        self.assertEqual(snapshot.error_category, "timeout")

    def test_refresh_failure_rejects_stale_or_non_successful_cache(self):
        fixture = Path(__file__).parent / "fixtures" / "quota-green.json"
        for mutation in (
            lambda raw: raw.update(fetched_at=0),
            lambda raw: raw.update(source="unavailable"),
            lambda raw: raw.update(permission="allowed", scope="fake"),
        ):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temp:
                with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch(
                        "codex_copilot.quota._read_rpc_result", return_value=json.loads(fixture.read_text())["result"]):
                    get_quota(refresh=True)
                cache = Path(temp) / "quota-cache.json"
                raw = json.loads(cache.read_text())
                mutation(raw)
                cache.write_text(json.dumps(raw))
                with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}, clear=False), patch(
                    "codex_copilot.quota._read_rpc_result", side_effect=TimeoutError("timed out")
                ):
                    snapshot = get_quota(refresh=True)
                self.assertEqual(snapshot.band, "unknown")
                self.assertEqual(snapshot.source, "unavailable")


class OrdinaryUsageTests(unittest.TestCase):
    def result(self, permission=True, account="synthetic-A"):
        return dict(ordinaryUsageAllowed=permission, accountId=account, rateLimits=dict(
            limitId="codex", planType="pro", primary=dict(usedPercent=5, windowDurationMins=300, resetsAt=int(time.time())+300),
            secondary=dict(usedPercent=6, windowDurationMins=10080, resetsAt=int(time.time())+3600)))

    def test_switch_during_cache_lifetime_and_offline_return(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, CODEX_COPILOT_STATE_DIR=td), patch(
                "codex_copilot.quota._read_rpc_result") as rpc:
            rpc.return_value = self.result()
            self.assertFalse(get_quota().blocked)
            rpc.side_effect = TimeoutError()
            offline = get_quota(refresh=True)
            self.assertIsNone(offline.scope)
            self.assertIsNone(offline.plan_type)
            self.assertIsNone(offline.primary)
            rpc.side_effect = None
            rpc.return_value = self.result(False, "B")
            rpc.return_value["rateLimits"]["planType"] = "plus"
            denied = get_quota()
            self.assertTrue(denied.blocked)
            self.assertEqual(denied.plan_type, "plus")
            rpc.return_value = self.result()
            self.assertFalse(get_quota().blocked)
            rpc.side_effect = TimeoutError()
            self.assertTrue(get_quota().blocked)
            rpc.side_effect = None
            rpc.return_value = self.result(True, "B")
            self.assertFalse(get_quota().blocked)

    def test_permission_and_limits_precede_percentage(self):
        for value, band in [(False, "critical"), (True, "green"), (None, "unknown"),
                            ("false", "unknown"), (1, "unknown")]:
            with self.subTest(value=value):
                snapshot = snapshot_from_result(self.result(value))
                self.assertEqual(snapshot.band, band)
                self.assertEqual(snapshot.blocked, value is not True)
                self.assertNotIn("synthetic-A", json.dumps(snapshot.to_dict()))
        legacy = self.result()
        del legacy["ordinaryUsageAllowed"]
        self.assertEqual(snapshot_from_result(legacy).band, "green")
        for rule in (dict(rateLimitReachedType="workspace_member_usage_limit_reached"),
                     dict(spendControlReached=True), dict(individualLimit=dict(limit="5", remainingPercent=0)),
                     dict(limitId="other"), dict(secondary=dict(usedPercent=1, windowDurationMins=300))):
            raw = self.result()
            raw["rateLimits"].update(rule)
            self.assertTrue(snapshot_from_result(raw).blocked)
        multi = self.result()
        multi["rateLimitsByLimitId"] = {"other": multi["rateLimits"]}
        self.assertTrue(snapshot_from_result(multi).blocked)

    def test_denial_survives_malformed_cache_legacy_and_offline_reads(self):
        from codex_copilot.quota import cached_quota
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": td}), patch(
                "codex_copilot.quota._read_rpc_result") as rpc:
            path = Path(td) / "quota-cache.json"
            rpc.return_value = self.result()
            self.assertFalse(get_quota(refresh=True).blocked)
            old = path.read_bytes()
            rpc.return_value = self.result(False)
            rpc.return_value["rateLimits"]["primary"] = []
            self.assertTrue(get_quota(refresh=True).blocked)
            path.write_bytes(old)
            self.assertTrue(cached_quota().blocked)
            rpc.side_effect = TimeoutError()
            self.assertTrue(get_quota(refresh=True).blocked)
            rpc.side_effect = None
            rpc.return_value = self.result()
            del rpc.return_value["ordinaryUsageAllowed"]
            self.assertTrue(get_quota(refresh=True).blocked)
            rpc.return_value = self.result(None)
            self.assertTrue(get_quota(refresh=True).blocked)
            rpc.return_value = self.result()
            self.assertFalse(get_quota(refresh=True).blocked)
            self.assertNotIn("synthetic-A", path.read_text())

    def test_account_change_does_not_erase_restrictions_or_borrow_other_windows(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, CODEX_COPILOT_STATE_DIR=td), patch(
                "codex_copilot.quota._read_rpc_result") as rpc:
            rpc.return_value = self.result(False)
            rpc.return_value["rateLimits"]["spendControlReached"] = True
            self.assertTrue(get_quota(refresh=True).blocked)
            rpc.return_value = self.result(account="synthetic-B")
            self.assertFalse(get_quota(refresh=True).blocked)
            rpc.return_value = self.result()
            self.assertTrue(get_quota(refresh=True).blocked)
            rpc.return_value["rateLimits"]["spendControlReached"] = False
            secondary = rpc.return_value["rateLimits"].pop("secondary")
            self.assertTrue(get_quota(refresh=True).blocked)
            rpc.return_value["rateLimits"]["secondary"] = secondary
            self.assertFalse(get_quota(refresh=True).blocked)

    def test_late_denial_retains_hold_without_selecting_the_old_account(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, CODEX_COPILOT_STATE_DIR=td):
            q._record_access(snapshot_from_result(self.result(account="B")), 20)
            late = q._record_access(snapshot_from_result(self.result(False)), 10)
            self.assertTrue(late.blocked)
            self.assertIsNone(late.scope)
            self.assertTrue(q.cached_quota().blocked)
            self.assertFalse(q._record_access(snapshot_from_result(self.result()), 30).blocked)

    def test_late_observation_during_access_write_failure(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, CODEX_COPILOT_STATE_DIR=td):
            q._record_access(snapshot_from_result(self.result(account="B")), 20)
            for allowed in (True, False):
                with self.subTest(allowed=allowed), patch.object(q.time, "time_ns", return_value=10), patch.object(
                        q, "_read_rpc_result", return_value=self.result(allowed)), patch.object(
                        q, "_record_access", side_effect=sqlite3.OperationalError("locked")):
                    late = get_quota()
                    self.assertEqual(late.error_category, "state_write_failed")
                    self.assertTrue(late.blocked)
                    self.assertIsNone(late.scope)
                    self.assertIsNone(late.plan_type)
                    self.assertIsNone(late.primary)
                    self.assertIsNone(late.secondary)
                    if not allowed:
                        self.assertEqual(late.restriction, "ordinary_denied")

    def test_ordered_access_ignores_old_success_and_rejects_unknown_state(self):
        from codex_copilot.quota import _record_access, cached_quota
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, CODEX_COPILOT_STATE_DIR=td):
            self.assertTrue(_record_access(snapshot_from_result(self.result(False)), 100).blocked)
            self.assertTrue(_record_access(snapshot_from_result(self.result()), 99).blocked)
            self.assertTrue(cached_quota().blocked)
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, CODEX_COPILOT_STATE_DIR=td), patch(
                "codex_copilot.quota._read_rpc_result", return_value=self.result()):
            path = Path(td) / "quota-access.sqlite3"
            path.write_bytes(b"unrelated")
            self.assertTrue(get_quota(refresh=True).blocked)
            self.assertEqual(path.read_bytes(), b"unrelated")


def account(allowed=True, identity="one"):
    now = int(time.time())
    return dict(accountId=identity, ordinaryUsageAllowed=allowed, rateLimits=dict(
        limitId="codex", primary=dict(usedPercent=5, windowDurationMins=300, resetsAt=now+120),
        secondary=dict(usedPercent=10, windowDurationMins=10080, resetsAt=now+3600)))


class AccessRecordTests(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, CODEX_COPILOT_STATE_DIR=root))
        self.rpc = self.enterContext(patch.object(q, "_read_rpc_result"))

    def read(self, data):
        self.rpc.return_value = data
        return q.get_quota(refresh=True)

    def test_same_bucket_cannot_drop_weekly_exhaustion(self):
        raw = account()
        other = copy.deepcopy(raw["rateLimits"])
        raw["rateLimits"]["secondary"]["usedPercent"] = 100
        del other["secondary"]
        raw["rateLimitsByLimitId"] = {"codex": other}
        self.assertNotEqual(self.read(raw).band, "green")

    def test_independent_limits_and_omitted_fields(self):
        for rule in (dict(spendControlReached=True), dict(rateLimitReachedType="member"),
                     dict(individualLimit={"limit": "5", "remainingPercent": 0})):
            raw = account()
            raw["rateLimits"].update(rule)
            self.assertTrue(snapshot_from_result(raw).blocked)
        self.assertTrue(snapshot_from_result(account(False)).blocked)
        for rule, cleared in (
                (dict(spendControlReached=True), dict(spendControlReached=False)),
                (dict(rateLimitReachedType="member"), dict(rateLimitReachedType=None)),
                (dict(individualLimit={"limit": "5", "remainingPercent": 0}),
                 dict(individualLimit={"limit": "5", "remainingPercent": 20}))):
            with self.subTest(rule=rule):
                blocked = account()
                blocked["rateLimits"].update(rule)
                self.assertTrue(self.read(blocked).blocked)
                self.assertTrue(self.read(account()).blocked)
                cleared_raw = account()
                cleared_raw["rateLimits"].update(cleared)
                self.assertFalse(self.read(cleared_raw).blocked)

    def test_capacity_and_weekly_only_across_labels(self):
        cases = [(50, 35, "green"), (49, 60, "yellow"), (30, 20, "yellow"), (85, 19, "red"),
                 (10, 10, "red"), (10, 9, "critical"),
                 (55, None, "green"), (50, None, "green"), (49, None, "yellow"),
                 (30, None, "yellow"), (29, None, "red"), (10, None, "red"),
                 (9, None, "critical")]
        for label in ("plus", "pro", "pro_lite", "pro_max", "team", "business", "enterprise", "edu", "future", None):
            for primary, secondary, expected in cases:
                raw = account()
                limits = raw["rateLimits"]
                limits["planType"] = label
                limits["primary"]["usedPercent"] = 100 - primary
                if secondary is None:
                    del limits["secondary"]
                else:
                    limits["secondary"]["usedPercent"] = 100 - secondary
                self.assertEqual(q.snapshot_from_result(raw).band, expected)
        for name in ("primary", "secondary"):
            raw = account()
            raw["rateLimits"] = {name: raw["rateLimits"]["secondary"]}
            self.assertEqual(q.snapshot_from_result(raw).verified_shape(), (10080,))

    def test_weekly_only_uses_weekly_thresholds(self):
        cases = [(50, "green"), (35, "green"), (34, "yellow"), (30, "yellow"),
                 (20, "yellow"), (15, "red"), (10, "red"), (5, "critical")]
        for remaining, expected in cases:
            with self.subTest(remaining=remaining):
                raw = account()
                weekly = raw["rateLimits"]["secondary"]
                weekly["usedPercent"] = 100 - remaining
                raw["rateLimits"] = {"secondary": weekly}
                snapshot = q.snapshot_from_result(raw)
                self.assertEqual(snapshot.verified_shape(), (10080,))
                self.assertEqual(snapshot.band, expected)

    def test_status_exit_does_not_authorize_or_leak(self):
        from codex_copilot.cli import main
        from contextlib import redirect_stdout
        from io import StringIO
        for permission in (True, False, None, "true", "omitted"):
            raw = account(permission)
            if permission == "omitted":
                del raw["ordinaryUsageAllowed"]
            self.rpc.return_value = raw
            buf = StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["status", "--json", "--refresh"]), 0)
            output = json.loads(buf.getvalue())
            self.assertNotIn("scope", output)
            self.assertNotIn("observation", output)
            if permission is not True:
                self.assertTrue(output["ordinary_usage_blocked"])

    def test_status_reports_the_band_label_in_json_and_text(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from codex_copilot.cli import main
        yellow = account()
        yellow["rateLimits"]["secondary"]["usedPercent"] = 75
        critical = account()
        critical["rateLimits"]["spendControlReached"] = True
        for raw, band, label, word in (
                (account(), "green", "enough", "够"),
                (yellow, "yellow", "tight", "紧"),
                (critical, "critical", "stop", "停"),
                ({"rateLimits": {}}, "unknown", "unknown", "未知")):
            with self.subTest(band=band):
                self.rpc.return_value = raw
                output = StringIO()
                with redirect_stdout(output):
                    main(["status", "--json", "--refresh"])
                result = json.loads(output.getvalue())
                self.assertEqual((result["band"], result["band_label"]), (band, label))
                output = StringIO()
                with redirect_stdout(output):
                    main(["status", "--refresh"])
                self.assertIn(f"Quota band: {band} ({word})", output.getvalue())

    def test_missing_duration_only_defaults_for_banding(self):
        for permission in (True, "legacy"):
            for remaining, band in ((25, "red"), (40, "yellow"), (9, "critical")):
                raw = account()
                if permission == "legacy":
                    del raw["ordinaryUsageAllowed"]
                raw["rateLimits"]["secondary"] = {"usedPercent": 100 - remaining, "resetsAt": int(time.time())+20}
                snap = snapshot_from_result(raw)
                self.assertEqual(snap.band, band)
                self.assertFalse(snap.verified_shape())
        self.assertTrue(self.read(account(False)).blocked)
        self.assertTrue(self.read(raw).blocked)

    def test_overlap_partial_release_restart_and_stale_observation(self):
        def observe(**changes):
            raw = account()
            raw["rateLimits"].update(changes)
            return self.read(raw)
        for first, last in ((dict(spendControlReached=False), dict(rateLimitReachedType=None)),
                            (dict(rateLimitReachedType=None), dict(spendControlReached=False))):
            denied = observe(spendControlReached=True, rateLimitReachedType="member")
            self.assertEqual(len(denied.limits), 2)
            self.assertEqual(observe(**first).band, "critical")
            self.assertTrue(q.cached_quota().blocked)
            self.assertFalse(self.read(account(identity="two")).blocked)
            self.assertTrue(observe().blocked)
            stale = account()
            stale["rateLimits"].update(last, individualLimit={"limit": "5", "remainingPercent": 0})
            q._record_access(snapshot_from_result(stale), 1)
            self.assertTrue(observe(individualLimit={"limit": "5", "remainingPercent": 50}).blocked)
            self.assertFalse(observe(**last).blocked)
        self.assertTrue(self.read(account(False)).blocked)
        self.assertTrue(observe(spendControlReached=True).blocked)
        self.assertEqual(observe().restriction, "spend_control")
        self.assertFalse(observe(spendControlReached=False).blocked)

    def test_repeat_denial_retains_both_windows_even_out_of_order(self):
        for reverse in (False, True):
            single = account()
            single["rateLimits"].pop("secondary")
            single["rateLimits"]["spendControlReached"] = True
            both = account()
            both["rateLimits"]["spendControlReached"] = True
            self.assertTrue(self.read(single).blocked)
            self.assertTrue(self.read(both).blocked)
            if reverse:
                q._record_access(snapshot_from_result(single), 1)
            single["rateLimits"]["spendControlReached"] = False
            self.assertEqual(self.read(single).restriction, "spend_control")
            both["rateLimits"]["spendControlReached"] = False
            self.assertFalse(self.read(both).blocked)

    def test_malformed_sibling_does_not_obscure_denial(self):
        for reverse in (False, True):
            with self.subTest(bucket_is_valid=reverse):
                self.check_malformed_sibling(reverse)

    def check_malformed_sibling(self, reverse):
        raw = account()
        raw["rateLimits"]["spendControlReached"] = True
        if reverse:
            raw["rateLimitsByLimitId"] = {"codex": raw.pop("rateLimits")}
            raw["rateLimits"] = []
        else:
            raw["rateLimitsByLimitId"] = []
        denial = self.read(raw)
        self.assertEqual(denial.band, "critical")
        self.assertFalse(denial.verified_shape())
        self.assertNotIn("denial_windows", denial.to_dict())
        with closing(sqlite3.connect(q._access_path())) as db:
            self.assertEqual(db.execute("SELECT windows FROM restrictions WHERE hold='spend_control'").fetchall(),
                             [(2,)])
        self.assertEqual(self.read(account()).restriction, "spend_control")
        clear = account()
        clear["rateLimits"]["spendControlReached"] = False
        partial = copy.deepcopy(clear)
        del partial["rateLimits"]["secondary"]
        rejected = self.read(partial)
        self.assertEqual((rejected.band, rejected.blocked), ("critical", True))
        self.assertFalse(self.read(clear).blocked)

    def test_malformed_mirror_preserves_weekly_denial_but_cannot_authorize_release(self):
        raw = account()
        weekly = raw["rateLimits"].pop("secondary")
        raw["rateLimits"] = {"primary": weekly, "rateLimitReachedType": "weekly"}
        raw["rateLimitsByLimitId"] = {"codex": []}
        self.assertTrue(self.read(raw).blocked)
        raw["rateLimits"]["rateLimitReachedType"] = None
        self.assertTrue(self.read(raw).blocked)
        five_hour = account()
        del five_hour["rateLimits"]["secondary"]
        five_hour["rateLimits"]["rateLimitReachedType"] = None
        self.assertEqual(self.read(five_hour).restriction, "limit_reached")
        del raw["rateLimitsByLimitId"]
        self.assertFalse(self.read(raw).blocked)

    def test_conflicting_views_and_untrusted_windows_do_not_unlock(self):
        raw = account()
        raw["rateLimits"]["spendControlReached"] = True
        raw["rateLimitsByLimitId"] = {"codex": dict(raw["rateLimits"], spendControlReached=False)}
        self.assertTrue(self.read(raw).blocked)
        good = account()
        good["rateLimits"]["spendControlReached"] = False
        for malformed in ({"windowDurationMins": None}, {"resetsAt": 1}):
            partial = copy.deepcopy(good)
            partial["rateLimits"]["secondary"].update(malformed)
            self.assertTrue(self.read(partial).blocked)
        self.assertFalse(self.read(good).blocked)

    def legacy_database(self, empty=False):
        with closing(sqlite3.connect(q._access_path())) as db, db:
            db.execute(f"PRAGMA application_id={q.ACCESS_ID}")
            db.execute("CREATE TABLE access (id INTEGER PRIMARY KEY, observed INTEGER, hold TEXT, digest TEXT NOT NULL)")
            db.execute("CREATE TABLE restrictions (scope TEXT PRIMARY KEY, hold TEXT NOT NULL, windows INTEGER)")
            if not empty:
                db.execute("INSERT INTO access VALUES (1,1,'spend_control','legacy')")
                db.execute("INSERT INTO restrictions VALUES (?,'spend_control',2)", (snapshot_from_result(account()).scope,))

    def test_migrate_and_reopen_v0_without_losing_existing_hold(self):
        self.legacy_database()
        self.assertEqual(self.read(account()).restriction, "spend_control")
        self.assertTrue(self.read(account()).blocked)
        with closing(sqlite3.connect(q._access_path())) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT hold,windows FROM restrictions").fetchall(), [("spend_control",2)])
        good = account()
        good["rateLimits"]["spendControlReached"] = False
        self.assertFalse(self.read(good).blocked)

    def test_empty_v0_migrates(self):
        self.legacy_database(empty=True)
        self.assertFalse(self.read(account()).blocked)
        self.assertEqual(q.cached_quota().source, "cache")

    def test_migration_failure_rolls_back_ddl_and_keeps_original(self):
        self.legacy_database()
        before = q._access_path().read_bytes()
        with patch.object(q, "_fingerprint", side_effect=OSError("interrupted")):
            self.assertTrue(self.read(account()).blocked)
        self.assertEqual(q._access_path().read_bytes(), before)
        self.assertEqual(self.read(account()).restriction, "spend_control")

    def test_unrecognized_v0_not_migrated(self):
        self.legacy_database()
        with closing(sqlite3.connect(q._access_path())) as db, db:
            db.execute("ALTER TABLE restrictions ADD COLUMN unrelated TEXT")
        before = q._access_path().read_bytes()
        self.assertTrue(self.read(account()).blocked)
        self.assertEqual(q._access_path().read_bytes(), before)

    def test_v1_access_file_is_restricted_and_not_rewritten(self):
        path = q._access_path()
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(f"PRAGMA application_id={q.ACCESS_ID}")
            db.execute("CREATE TABLE access (id INTEGER PRIMARY KEY, observed INTEGER, hold TEXT, digest TEXT NOT NULL)")
            db.execute("CREATE TABLE restrictions (scope TEXT, hold TEXT, windows INTEGER, PRIMARY KEY(scope, hold))")
            db.execute("CREATE TABLE control(seq INTEGER, pending INTEGER, seal TEXT)")
            db.execute("INSERT INTO access VALUES (1,0,NULL,'')")
            db.execute("INSERT INTO control VALUES (0,0,'')")
            db.execute("PRAGMA user_version=1")
        before = path.read_bytes()
        snapshot = self.read(account())
        self.assertTrue(snapshot.blocked)
        self.assertEqual(snapshot.restriction, "access_unavailable")
        self.assertEqual(path.read_bytes(), before)
        self.assertTrue(q.cached_quota().blocked)


if __name__ == "__main__":
    unittest.main()
