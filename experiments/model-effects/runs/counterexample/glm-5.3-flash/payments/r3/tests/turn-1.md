<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 558, "completion_tokens": 7589, "total_tokens": 8147, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 384, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 4984, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00458065, "allowance": 0.00274839, "tokens": {"input": 174, "output": 7589, "reasoning": 4984, "cache_read": 384, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_successful_payment_output(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 89.5, "B": 10.5},
                "results": [{"id": "p1", "status": "done", "reason": None}],
            },
        )

    def test_payments_are_processed_in_order_using_updated_balances(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0, "C": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 60.0},
                {"id": "p2", "from": "B", "to": "C", "amount": 50.0},
                {"id": "p3", "from": "A", "to": "C", "amount": 50.0},
                {"id": "p4", "from": "A", "to": "C", "amount": 40.0},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "balances": {"A": 0.0, "B": 10.0, "C": 90.0},
                "results": [
                    {"id": "p1", "status": "done", "reason": None},
                    {"id": "p2", "status": "done", "reason": None},
                    {"id": "p3", "status": "rejected", "reason": "funds"},
                    {"id": "p4", "status": "done", "reason": None},
                ],
            },
        )

    def test_no_payments(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 100.0, "B": 0},
                "results": [],
            },
        )

    def test_duplicate_of_done_payment_is_not_applied(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 20.0},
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

    def test_duplicate_after_rejected_payment_is_still_duplicate(self):
        cases = [
            ("no_account", {"id": "same", "from": "X", "to": "B", "amount": 10.0}),
            ("limit", {"id": "same", "from": "A", "to": "B", "amount": 1000.5}),
            ("funds", {"id": "same", "from": "A", "to": "B", "amount": 150.0}),
        ]

        for first_reason, first_payment in cases:
            with self.subTest(rejected_reason=first_reason):
                data = {
                    "accounts": {"A": 100.0, "B": 0.0},
                    "payments": [
                        first_payment,
                        {"id": "same", "from": "A", "to": "B", "amount": 10.0},
                    ],
                }

                result = solve(data)

                self.assertEqual(
                    result,
                    {
                        "balances": {"A": 100.0, "B": 0.0},
                        "results": [
                            {
                                "id": "same",
                                "status": "rejected",
                                "reason": first_reason,
                            },
                            {"id": "same", "status": "duplicate", "reason": None},
                        ],
                    },
                )

    def test_duplicate_takes_precedence_over_other_validation(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "X", "to": "Y", "amount": 5000.0},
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

    def test_missing_source_account_is_rejected(self):
        data = {
            "accounts": {"B": 50.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0}
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"B": 50.0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "no_account"}
                ],
            },
        )

    def test_missing_destination_account_is_rejected(self):
        data = {
            "accounts": {"A": 50.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0}
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 50.0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "no_account"}
                ],
            },
        )

    def test_no_account_takes_precedence_over_limit_and_funds(self):
        data = {
            "accounts": {"A": 0.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "X", "amount": 2000.0}
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 0.0, "B": 0.0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "no_account"}
                ],
            },
        )

    def test_amount_exactly_1000_is_allowed_and_can_empty_account(self):
        data = {
            "accounts": {"A": 1000.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.0}
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 0.0, "B": 1000.0},
                "results": [{"id": "p1", "status": "done", "reason": None}],
            },
        )

    def test_amount_over_1000_is_rejected(self):
        data = {
            "accounts": {"A": 5000.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.5}
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 5000.0, "B": 0.0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "limit"}
                ],
            },
        )

    def test_limit_takes_precedence_over_funds(self):
        data = {
            "accounts": {"A": 0.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.5}
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 0.0, "B": 0.0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "limit"}
                ],
            },
        )

    def test_insufficient_funds_is_rejected_and_balance_is_unchanged(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 100.5}
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 100.0, "B": 0.0},
                "results": [
                    {"id": "p1", "status": "rejected", "reason": "funds"}
                ],
            },
        )

    def test_self_transfer_with_sufficient_balance_is_done(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "A", "amount": 100.0}
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 100.0, "B": 0.0},
                "results": [{"id": "p1", "status": "done", "reason": None}],
            },
        )

    def test_separate_calls_do_not_share_duplicate_ids(self):
        first = solve(
            {
                "accounts": {"A": 100.0, "B": 0.0},
                "payments": [
                    {"id": "p1", "from": "A", "to": "B", "amount": 10.0}
                ],
            }
        )
        second = solve(
            {
                "accounts": {"A": 200.0, "B": 0.0},
                "payments": [
                    {"id": "p1", "from": "A", "to": "B", "amount": 20.0}
                ],
            }
        )

        self.assertEqual(
            first,
            {
                "balances": {"A": 90.0, "B": 10.0},
                "results": [{"id": "p1", "status": "done", "reason": None}],
            },
        )
        self.assertEqual(
            second,
            {
                "balances": {"A": 180.0, "B": 20.0},
                "results": [{"id": "p1", "status": "done", "reason": None}],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
