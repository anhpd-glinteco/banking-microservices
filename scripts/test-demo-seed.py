import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

spec = importlib.util.spec_from_file_location("seed", Path(__file__).with_name("demo-seed.py"))
seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seed)


def web_ok(role):
    return SimpleNamespace(status=200, body={"accessToken": "fixture", "account": {
        "id": 11 if role == "alice" else 12, "accountNumber": role.upper(),
    }})


class DemoSeedTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "demo-users.json"
        self.run = Mock()
        self.run.frontend = "http://127.0.0.1:25173"
        self.run._mysql.return_value = "50000000.00"

    def test_first_run_and_restart_reuse_credentials_without_funding_again(self):
        self.run._request.side_effect = (
            SimpleNamespace(status=401), SimpleNamespace(status=200), SimpleNamespace(status=200), web_ok("alice"),
            SimpleNamespace(status=401), SimpleNamespace(status=200), SimpleNamespace(status=200), web_ok("bob"),
            web_ok("alice"), web_ok("bob"),
        )
        self.run._otp_for.return_value = "123456"
        before, _ = seed.run_seed(self.run, self.path)
        after, _ = seed.run_seed(self.run, self.path)
        self.assertEqual(before, after)
        self.assertEqual(self.run._otp_for.call_count, 2)
        self.assertEqual(self.run._mysql.call_count, 2)
        self.assertTrue(json.loads(self.path.read_text())["prepared"])
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_bad_state_cannot_create_or_fund_accounts(self):
        self.path.write_text('{"prepared": true, "users": {}}')
        with self.assertRaises(seed.DemoError):
            seed.run_seed(self.run, self.path)
        self.run._request.assert_not_called()
        self.run._mysql.assert_not_called()

    def test_prepared_accounts_missing_does_not_recreate_or_fund(self):
        seed.save_state(self.path, {"prepared": True, "users": seed.credentials()})
        self.run._request.return_value = SimpleNamespace(status=401)
        with self.assertRaises(seed.DemoError):
            seed.run_seed(self.run, self.path)
        self.assertEqual(self.run._request.call_count, 1)
        self.run._mysql.assert_not_called()

    def test_same_account_for_two_roles_refuses_to_fund(self):
        self.run._request.return_value = web_ok("alice")
        with self.assertRaises(seed.DemoError):
            seed.run_seed(self.run, self.path)
        self.run._mysql.assert_not_called()

    def test_interrupted_boot_can_resume_initial_funding(self):
        users = seed.credentials()
        seed.save_state(self.path, {"prepared": False, "users": users})
        self.run._request.side_effect = [web_ok("alice"), web_ok("bob")]
        current, _ = seed.run_seed(self.run, self.path)
        self.assertEqual(current, users)
        self.run._otp_for.assert_not_called()
        self.assertEqual(self.run._mysql.call_count, 2)


if __name__ == "__main__":
    unittest.main()
