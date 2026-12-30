<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 558, "completion_tokens": 5533, "total_tokens": 6091, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 3061}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0034035, "allowance": 0.0020421, "tokens": {"input": 558, "output": 5533, "reasoning": 3061, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def assertBalancesAlmostEqual(self, actual, expected):
        self.assertEqual(set(actual.keys()), set(expected.keys()))
        for account, value in expected.items():
            self.assertAlmostEqual(actual[account], value, places=6)

    def test_example_and_output_shape(self):
        result = solve({
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 89.5, "B": 10.5}
        )
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "done", "reason": None}],
        )

    def test_payments_are_processed_in_order(self):
        result = solve({
            "accounts": {"A": 100, "B": 0, "C": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 60},
                {"id": "p2", "from": "B", "to": "C", "amount": 50},
                {"id": "p3", "from": "B", "to": "C", "amount": 20},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 40, "B": 10, "C": 50}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p2", "status": "done", "reason": None},
                {"id": "p3", "status": "rejected", "reason": "funds"},
            ],
        )

    def test_missing_source_or_destination_is_no_account(self):
        result = solve({
            "accounts": {"A": 100, "B": 0},
            "payments": [
                {"id": "p1", "from": "X", "to": "B", "amount": 10},
                {"id": "p2", "from": "A", "to": "Y", "amount": 10},
                {"id": "p3", "from": "A", "to": "B", "amount": 10},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 90, "B": 10}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "no_account"},
                {"id": "p2", "status": "rejected", "reason": "no_account"},
                {"id": "p3", "status": "done", "reason": None},
            ],
        )

    def test_limit_allows_exactly_1000_and_rejects_more(self):
        result = solve({
            "accounts": {"A": 2000, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000},
                {"id": "p2", "from": "A", "to": "B", "amount": 1000.01},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 1000, "B": 1000}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p2", "status": "rejected", "reason": "limit"},
            ],
        )

    def test_limit_takes_priority_over_insufficient_funds(self):
        result = solve({
            "accounts": {"A": 1000, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.01}
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 1000, "B": 0}
        )
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "limit"}],
        )

    def test_funds_allows_spending_to_zero_and_rejects_shortage(self):
        result = solve({
            "accounts": {"A": 50, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 50},
                {"id": "p2", "from": "A", "to": "B", "amount": 1},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 0, "B": 50}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p2", "status": "rejected", "reason": "funds"},
            ],
        )

    def test_rejected_payments_do_not_change_balances(self):
        result = solve({
            "accounts": {"A": 100, "B": 0, "C": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 30},
                {"id": "p2", "from": "A", "to": "B", "amount": 71},
                {"id": "p3", "from": "A", "to": "C", "amount": 1001},
                {"id": "p4", "from": "X", "to": "C", "amount": 5},
                {"id": "p5", "from": "A", "to": "C", "amount": 20},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 50, "B": 30, "C": 20}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p2", "status": "rejected", "reason": "funds"},
                {"id": "p3", "status": "rejected", "reason": "limit"},
                {"id": "p4", "status": "rejected", "reason": "no_account"},
                {"id": "p5", "status": "done", "reason": None},
            ],
        )

    def test_no_account_takes_priority_over_limit_and_funds(self):
        result = solve({
            "accounts": {"A": 1, "B": 0},
            "payments": [
                {"id": "p1", "from": "X", "to": "B", "amount": 5000},
                {"id": "p2", "from": "A", "to": "Y", "amount": 5000},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 1, "B": 0}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "no_account"},
                {"id": "p2", "status": "rejected", "reason": "no_account"},
            ],
        )

    def test_duplicate_after_success_does_not_change_balances(self):
        result = solve({
            "accounts": {"A": 100, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
                {"id": "p1", "from": "A", "to": "B", "amount": 20},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 90, "B": 10}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )

    def test_duplicate_after_rejected_payment_does_not_execute(self):
        result = solve({
            "accounts": {"A": 50, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 100},
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 50, "B": 0}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "funds"},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )

    def test_duplicate_of_no_account_rejection_is_still_duplicate(self):
        result = solve({
            "accounts": {"A": 100, "B": 0},
            "payments": [
                {"id": "p1", "from": "X", "to": "B", "amount": 10},
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 100, "B": 0}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "no_account"},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )

    def test_duplicate_takes_precedence_over_other_checks(self):
        result = solve({
            "accounts": {"A": 100, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
                {
                    "id": "p1",
                    "from": "MISSING",
                    "to": "ALSO_MISSING",
                    "amount": 5000,
                },
            ],
        })

        self.assertBalancesAlmostEqual(
            result["balances"], {"A": 90, "B": 10}
        )
        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )


if __name__ == "__main__":
    unittest.main()
>>>
