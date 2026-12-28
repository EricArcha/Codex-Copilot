import unittest

from codex_copilot.routing import (
    QuotaBand,
    band_for_windows,
    band_label,
    plan_class,
    review_roles,
)


class RoutingTests(unittest.TestCase):
    def test_worker_options_are_conditional_and_never_clear_a_stop(self):
        from codex_copilot.routing import worker_policy

        for band, gate in (("green", "eligible"), ("yellow", "necessary_only"),
                           ("unknown", "refresh"), ("red", "consent"), ("critical", "critical_consent")):
            self.assertEqual(worker_policy(band, blocked=True), {"gate": "blocked"})
            policy = worker_policy(band, blocked=False)
            self.assertEqual(policy["gate"], gate)
            self.assertNotIn("model", policy)  # No task facts in status.
            if band in ("green", "yellow"):
                self.assertEqual(policy["models"]["priority"], "gpt-6.3-astra")
                self.assertEqual(policy["models"]["standard"], "gpt-6.3-astra")
                self.assertEqual(policy["models"]["low_risk_repetition"], "gpt-6.1-terra")

    def test_single_window_uses_the_threshold_for_its_duration(self):
        five_hour = [(55, QuotaBand.GREEN), (50, QuotaBand.GREEN), (49.9, QuotaBand.YELLOW),
                     (30, QuotaBand.YELLOW), (29.9, QuotaBand.RED), (10, QuotaBand.RED),
                     (9.9, QuotaBand.CRITICAL)]
        weekly = [(50, QuotaBand.GREEN), (35, QuotaBand.GREEN), (34.9, QuotaBand.YELLOW),
                  (30, QuotaBand.YELLOW), (20, QuotaBand.YELLOW), (19.9, QuotaBand.RED),
                  (15, QuotaBand.RED), (10, QuotaBand.RED), (5, QuotaBand.CRITICAL)]
        for remaining, expected in five_hour:
            with self.subTest(window="five-hour", remaining=remaining):
                self.assertEqual(band_for_windows(remaining, None), expected)
                self.assertEqual(band_for_windows(remaining, None, primary_minutes=300), expected)
        for remaining, expected in weekly:
            with self.subTest(window="weekly", remaining=remaining):
                self.assertEqual(band_for_windows(remaining, None, primary_minutes=10080), expected)
        # An unknown duration is classified as a five-hour window.
        for remaining, expected in five_hour:
            with self.subTest(window="unknown", remaining=remaining):
                self.assertEqual(band_for_windows(remaining, None, primary_minutes=None), expected)

    def test_two_windows_keep_their_own_thresholds(self):
        cases = [
            (86, 54, QuotaBand.GREEN),
            (50, 35, QuotaBand.GREEN),
            (49.9, 35, QuotaBand.YELLOW),
            (50, 34.9, QuotaBand.YELLOW),
            (49, 90, QuotaBand.YELLOW),
            (30, 20, QuotaBand.YELLOW),
            (29.9, 20, QuotaBand.RED),
            (90, 19, QuotaBand.RED),
            (50, 19.9, QuotaBand.RED),
            (10, 10, QuotaBand.RED),
            (9, 100, QuotaBand.CRITICAL),
            (100, 9, QuotaBand.CRITICAL),
        ]
        for primary, secondary, expected in cases:
            with self.subTest(primary=primary, secondary=secondary):
                self.assertEqual(band_for_windows(primary, secondary), expected)
                self.assertEqual(band_for_windows(primary, secondary, primary_minutes=300,
                                                  secondary_minutes=10080), expected)

    def test_hard_limits_and_missing_readings_keep_their_bands(self):
        self.assertEqual(band_for_windows(90, 90, reached=True), QuotaBand.CRITICAL)
        self.assertEqual(band_for_windows(90, 90, spend_control_reached=True), QuotaBand.CRITICAL)
        self.assertEqual(band_for_windows(None, 90), QuotaBand.UNKNOWN)

    def test_band_label_reports_the_three_outcomes(self):
        cases = {
            "green": "enough",
            "yellow": "tight",
            "red": "stop",
            "critical": "stop",
            "unknown": "unknown",
        }
        for band, expected in cases.items():
            with self.subTest(band=band):
                self.assertEqual(band_label(band), expected)


class PlanClassTests(unittest.TestCase):
    def test_auto_astra_plans(self):
        for plan_type in ("plus", "Plus", "Business", "pro", "Pro", "PRO", "pro_lite", "pro-lite", "prolite", "Pro_Max"):
            with self.subTest(plan_type=plan_type):
                self.assertEqual(plan_class(plan_type), "full_astra")

    def test_other_and_missing_plans_are_standard(self):
        for plan_type in ("team", "self_serve_business_usage_based", "enterprise", "free", "impro", "", None):
            with self.subTest(plan_type=plan_type):
                self.assertEqual(plan_class(plan_type), "standard")

    def test_similar_prefixes_are_not_full_astra(self):
        for plan_type in ("prompt", "proto", "Prompt", "PROTO"):
            with self.subTest(plan_type=plan_type):
                self.assertEqual(plan_class(plan_type), "standard")


class ReviewRoleTests(unittest.TestCase):
    def test_auto_uses_astra_roles_for_eligible_plans(self):
        for plan_type in ("plus", "business", "pro", "pro_lite", "pro-lite", "PRO"):
            with self.subTest(plan_type=plan_type):
                self.assertEqual(review_roles(plan_type, "auto"),
                                 {"review": "copilot_astra_reviewer",
                                  "final_review": "copilot_astra_final_reviewer"})

    def test_auto_uses_sol_reviewers_for_other_and_missing_plans(self):
        for plan_type in ("free", "team", "", None):
            with self.subTest(plan_type=plan_type):
                self.assertEqual(review_roles(plan_type, "auto"),
                                 {"review": "copilot_reviewer",
                                  "final_review": "copilot_reviewer"})

    def test_sol_uses_sol_reviewers_for_every_plan(self):
        for plan_type in ("pro", "plus", None):
            with self.subTest(plan_type=plan_type):
                self.assertEqual(review_roles(plan_type, "sol"),
                                 {"review": "copilot_reviewer",
                                  "final_review": "copilot_reviewer"})

    def test_astra_uses_astra_roles_for_every_plan(self):
        for plan_type in ("plus", "team", None):
            with self.subTest(plan_type=plan_type):
                self.assertEqual(review_roles(plan_type, "astra"),
                                 {"review": "copilot_astra_reviewer",
                                  "final_review": "copilot_astra_final_reviewer"})


if __name__ == "__main__":
    unittest.main()
