import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core import classify_error, decide, evaluate, has_misdiagnosis_risk
from src.cli import main as cli_main


class ClassifyTests(unittest.TestCase):
    def test_account_banned(self):
        self.assertEqual(
            classify_error("Your account has been banned"), "account_banned")

    def test_banned_error_code(self):
        self.assertEqual(
            classify_error("request failed", error_code="ACCOUNT_BANNED"),
            "account_banned")

    def test_device_rejected(self):
        self.assertEqual(
            classify_error("Unrecognized device, verification required"),
            "device_rejected")

    def test_network_blocked(self):
        self.assertEqual(
            classify_error("Proxy detected, access denied"), "network_blocked")

    def test_quota_exhausted(self):
        self.assertEqual(
            classify_error("Insufficient credits"), "quota_exhausted")

    def test_auth_failed(self):
        self.assertEqual(
            classify_error("Session expired, please sign in"), "auth_failed")

    def test_unknown(self):
        self.assertEqual(classify_error("something went wrong"), "unknown")

    def test_ban_beats_device_words(self):
        message = "Account banned. Device signature could not be verified."
        self.assertEqual(classify_error(message), "account_banned")

    def test_ban_beats_network_words(self):
        message = "Account suspended; suspicious network activity noted."
        self.assertEqual(classify_error(message), "account_banned")


class RiskTests(unittest.TestCase):
    def test_risk_true_ban_plus_device(self):
        self.assertTrue(has_misdiagnosis_risk(
            "Account banned, unrecognized device"))

    def test_risk_false_ban_only(self):
        self.assertFalse(has_misdiagnosis_risk("Account banned"))

    def test_risk_false_device_only(self):
        self.assertFalse(has_misdiagnosis_risk("Unrecognized device"))


class DecideTests(unittest.TestCase):
    def test_banned_forbids_device_clearing(self):
        result = decide("account_banned")
        self.assertIn("ask_user_clear_device", result["forbidden_actions"])
        self.assertFalse(result["retry_allowed"])
        self.assertEqual(result["next_action"], "stop_retry_appeal_or_drop")

    def test_unknown_investigates(self):
        result = decide("unknown")
        self.assertEqual(result["next_action"], "investigate_before_acting")
        self.assertFalse(result["retry_allowed"])

    def test_evaluate_shape(self):
        result = evaluate({"message": "Account banned, unrecognized device",
                           "http_status": 403})
        self.assertEqual(result["category"], "account_banned")
        self.assertTrue(result["misdiagnosis_risk"])


class CliTests(unittest.TestCase):
    def _run(self, record):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".json", delete=False) as fh:
            json.dump(record, fh)
            path = fh.name
        try:
            return cli_main([path])
        finally:
            os.unlink(path)

    def test_cli_banned_exit_2(self):
        self.assertEqual(self._run({"message": "Account banned"}), 2)

    def test_cli_unknown_exit_1(self):
        self.assertEqual(self._run({"message": "oops"}), 1)

    def test_cli_known_exit_0(self):
        self.assertEqual(self._run({"message": "Rate limit exceeded"}), 0)


if __name__ == "__main__":
    unittest.main()
