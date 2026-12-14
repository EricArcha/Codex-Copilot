import json
import os
import tempfile
import time
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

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

    def test_healthy_primary_and_weekly_windows_allow_standard_capacity(self):
        snapshot = snapshot_from_result(
            {"rateLimits": {"primary": {"usedPercent": 14}, "secondary": {"usedPercent": 54}}}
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
            snapshot = get_quota()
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

    def test_refresh_failure_uses_recent_successful_cache(self):
        fixture = Path(__file__).parent / "fixtures" / "quota-green.json"
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch(
                    "codex_copilot.quota._read_rpc_result", return_value=json.loads(fixture.read_text())["result"]):
                get_quota(refresh=True)
            with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}, clear=False), patch(
                "codex_copilot.quota._read_rpc_result", side_effect=TimeoutError("timed out")
            ):
                snapshot = get_quota(refresh=True)
        self.assertEqual(snapshot.band, "green")
        self.assertEqual(snapshot.source, "cache-fallback")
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

    def test_non_refresh_cache_is_labeled_as_cached(self):
        fixture = Path(__file__).parent / "fixtures" / "quota-green.json"
        with tempfile.TemporaryDirectory() as temp:
            with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}), patch(
                    "codex_copilot.quota._read_rpc_result", return_value=json.loads(fixture.read_text())["result"]):
                get_quota(refresh=True)
            with patch.dict(os.environ, {"CODEX_COPILOT_STATE_DIR": temp}, clear=False), patch(
                "codex_copilot.quota._read_rpc_result", side_effect=AssertionError("must not refresh")
            ):
                snapshot = get_quota()
        self.assertEqual(snapshot.source, "cache")


class OrdinaryUsageTests(unittest.TestCase):
    def result(self, permission=True, account="synthetic-A"):
        return dict(ordinaryUsageAllowed=permission, accountId=account, rateLimits=dict(
            limitId="codex", planType="pro", primary=dict(usedPercent=5, windowDurationMins=300, resetsAt=int(time.time())+300),
            secondary=dict(usedPercent=6, windowDurationMins=10080, resetsAt=int(time.time())+3600)))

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


if __name__ == "__main__":
    unittest.main()
