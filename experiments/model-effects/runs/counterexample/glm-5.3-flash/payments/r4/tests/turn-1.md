<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 558, "completion_tokens": 5738, "total_tokens": 6296, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 3708}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00348887, "allowance": 0.00209332, "tokens": {"input": 302, "output": 5738, "reasoning": 3708, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def _assert_balances(self, actual, expected):
        self.assertEqual(set(actual.keys()), set(expected.keys()))
        for account, value in expected.items():
            self.assertAlmostEqual(float(actual[account]), float(value), places=7)

    def test_successful_payment(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 89.5, "B": 10.5})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "done", "reason": None}],
        )

    def test_payments_and_results_keep_order(self):
        data = {
            "accounts": {"A": 300.0, "B": 0.0, "C": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 100.0},
                {"id": "p2", "from": "B", "to": "C", "amount": 40.0},
                {"id": "p3", "from": "A", "to": "C", "amount": 250.0},
            ],
        }

        result = solve(data)

        self._assert_balances(
            result["balances"],
            {"A": 200.0, "B": 60.0, "C": 40.0},
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p2", "status": "done", "reason": None},
                {"id": "p3", "status": "rejected", "reason": "funds"},
            ],
        )

    def test_duplicate_after_completed_payment(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 25.0},
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 90.0, "B": 10.0})
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )

    def test_duplicate_after_rejected_payment(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "MISSING", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 100.0, "B": 0.0})
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "no_account"},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )

    def test_duplicate_checked_before_other_rejections(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "MISSING", "to": "OTHER", "amount": 2000.0},
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 90.0, "B": 10.0})
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )

    def test_missing_source_account(self):
        data = {
            "accounts": {"B": 100.0},
            "payments": [
                {"id": "p1", "from": "MISSING", "to": "B", "amount": 10.0}
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"B": 100.0})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "no_account"}],
        )

    def test_missing_destination_account_has_priority(self):
        data = {
            "accounts": {"A": 0.0, "B": 100.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "MISSING", "amount": 2000.0}
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 0.0, "B": 100.0})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "no_account"}],
        )

    def test_payment_over_limit_is_rejected(self):
        data = {
            "accounts": {"A": 5000.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.01}
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 5000.0, "B": 0.0})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "limit"}],
        )

    def test_limit_checked_before_funds(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1500.0}
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 100.0, "B": 0.0})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "limit"}],
        )

    def test_exact_limit_is_allowed(self):
        data = {
            "accounts": {"A": 1500.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.0}
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 500.0, "B": 1000.0})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "done", "reason": None}],
        )

    def test_insufficient_funds(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 100.01}
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 100.0, "B": 0.0})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "funds"}],
        )

    def test_entire_balance_can_be_spent(self):
        data = {
            "accounts": {"A": 75.5, "B": 10.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 75.5}
            ],
        }

        result = solve(data)

        self._assert_balances(result["balances"], {"A": 0.0, "B": 85.5})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "done", "reason": None}],
        )
<<<EOF
>>>
