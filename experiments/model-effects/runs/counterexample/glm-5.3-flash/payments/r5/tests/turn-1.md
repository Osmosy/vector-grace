<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 558, "completion_tokens": 4767, "total_tokens": 5325, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2855, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0029439, "allowance": 0.00176634, "tokens": {"input": 558, "output": 4767, "reasoning": 2855, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_basic_transfer(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 89.5, "B": 10.5},
                "results": [
                    {"id": "p1", "status": "done", "reason": None}
                ],
            },
        )

    def test_empty_payments(self):
        data = {
            "accounts": {"A": 100.0, "B": 25.0},
            "payments": [],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 100.0, "B": 25.0},
                "results": [],
            },
        )

    def test_results_preserve_payment_order(self):
        data = {
            "accounts": {"A": 200.0, "B": 0},
            "payments": [
                {"id": "p3", "from": "A", "to": "B", "amount": 25},
                {"id": "p1", "from": "B", "to": "A", "amount": 100},
                {"id": "p2", "from": "A", "to": "Missing", "amount": 10},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 175.0, "B": 25.0},
                "results": [
                    {"id": "p3", "status": "done", "reason": None},
                    {"id": "p1", "status": "rejected", "reason": "funds"},
                    {"id": "p2", "status": "rejected", "reason": "no_account"},
                ],
            },
        )

    def test_duplicate_after_successful_payment(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
                {"id": "p1", "from": "A", "to": "B", "amount": 20},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 90.0, "B": 10.0},
                "results": [
                    {"id": "p1", "status": "done", "reason": None},
                    {"id": "p1", "status": "duplicate", "reason": None},
                ],
            },
        )

    def test_duplicate_after_rejected_payment_even_when_now_affordable(self):
        data = {
            "accounts": {"A": 10.0, "B": 0, "C": 100.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 50},
                {"id": "p2", "from": "C", "to": "A", "amount": 50},
                {"id": "p1", "from": "A", "to": "B", "amount": 50},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 60.0, "B": 0, "C": 50.0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "funds"},
                    {"id": "p2", "status": "done", "reason": None},
                    {"id": "p1", "status": "duplicate", "reason": None},
                ],
            },
        )

    def test_duplicate_has_priority_over_other_rejection_reasons(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
                {"id": "p1", "from": "Missing", "to": "B", "amount": 5000},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 90.0, "B": 10.0},
                "results": [
                    {"id": "p1", "status": "done", "reason": None},
                    {"id": "p1", "status": "duplicate", "reason": None},
                ],
            },
        )

    def test_missing_source_or_destination_account(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "Missing", "to": "B", "amount": 10},
                {"id": "p2", "from": "A", "to": "Missing", "amount": 10},
                {"id": "p3", "from": "A", "to": "Missing", "amount": 2000},
                {"id": "p4", "from": "Missing", "to": "Missing", "amount": 2000},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 100.0, "B": 0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "no_account"},
                    {"id": "p2", "status": "rejected", "reason": "no_account"},
                    {"id": "p3", "status": "rejected", "reason": "no_account"},
                    {"id": "p4", "status": "rejected", "reason": "no_account"},
                ],
            },
        )

    def test_limit_boundary(self):
        data = {
            "accounts": {"A": 5000.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000},
                {"id": "p2", "from": "A", "to": "B", "amount": 1000.01},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 4000.0, "B": 1000.0},
                "results": [
                    {"id": "p1", "status": "done", "reason": None},
                    {"id": "p2", "status": "rejected", "reason": "limit"},
                ],
            },
        )

    def test_limit_is_checked_before_funds(self):
        data = {
            "accounts": {"A": 0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.01}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 0, "B": 0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "limit"}
                ],
            },
        )

    def test_exact_balance_can_be_spent_and_insufficient_funds_rejected(self):
        data = {
            "accounts": {"A": 50.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 50},
                {"id": "p2", "from": "A", "to": "B", "amount": 0.01},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 0.0, "B": 50.0},
                "results": [
                    {"id": "p1", "status": "done", "reason": None},
                    {"id": "p2", "status": "rejected", "reason": "funds"},
                ],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
