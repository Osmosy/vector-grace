<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 558, "completion_tokens": 5783, "total_tokens": 6341, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2698, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0035535, "allowance": 0.0021321, "tokens": {"input": 558, "output": 5783, "reasoning": 2698, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasics(unittest.TestCase):
    def test_example_payment(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.5}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "done", "reason": None}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 89.5)
        self.assertAlmostEqual(result["balances"]["B"], 10.5)

    def test_payments_are_processed_in_given_order(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0, "C": 50.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p2", "from": "B", "to": "C", "amount": 4.0},
                {"id": "p3", "from": "A", "to": "C", "amount": 20.5},
                {"id": "p4", "from": "B", "to": "A", "amount": 3.5},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p2", "status": "done", "reason": None},
                {"id": "p3", "status": "done", "reason": None},
                {"id": "p4", "status": "done", "reason": None},
            ],
        )
        self.assertAlmostEqual(result["balances"]["A"], 73.0)
        self.assertAlmostEqual(result["balances"]["B"], 2.5)
        self.assertAlmostEqual(result["balances"]["C"], 74.5)


class TestDuplicateRequirement(unittest.TestCase):
    def test_duplicate_after_success_does_not_change_balances(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 25.0},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )
        self.assertAlmostEqual(result["balances"]["A"], 90.0)
        self.assertAlmostEqual(result["balances"]["B"], 10.0)

    def test_duplicate_of_rejected_payment_is_still_duplicate(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "MISSING", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "no_account"},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )
        self.assertAlmostEqual(result["balances"]["A"], 100.0)
        self.assertAlmostEqual(result["balances"]["B"], 0.0)

    def test_duplicate_is_detected_before_other_validation(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "X", "to": "Y", "amount": 5000.0},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )
        self.assertAlmostEqual(result["balances"]["A"], 90.0)
        self.assertAlmostEqual(result["balances"]["B"], 10.0)

    def test_all_repeated_ids_are_duplicates(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }

        result = solve(data)

        self.assertEqual(
            [item["status"] for item in result["results"]],
            ["done", "duplicate", "duplicate"],
        )
        self.assertAlmostEqual(result["balances"]["A"], 90.0)
        self.assertAlmostEqual(result["balances"]["B"], 10.0)


class TestNoAccountRequirement(unittest.TestCase):
    def test_missing_source_account(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "MISSING", "to": "B", "amount": 10.0}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "no_account"}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 100.0)
        self.assertAlmostEqual(result["balances"]["B"], 0.0)

    def test_missing_destination_account(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "MISSING", "amount": 10.0}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "no_account"}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 100.0)
        self.assertAlmostEqual(result["balances"]["B"], 0.0)

    def test_no_account_has_priority_over_limit_and_funds(self):
        data = {
            "accounts": {"A": 50.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "MISSING", "amount": 2000.0}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "no_account"}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 50.0)
        self.assertAlmostEqual(result["balances"]["B"], 0.0)


class TestLimitRequirement(unittest.TestCase):
    def test_amount_over_limit_is_rejected(self):
        data = {
            "accounts": {"A": 2000.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.01}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "limit"}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 2000.0)
        self.assertAlmostEqual(result["balances"]["B"], 0.0)

    def test_amount_equal_to_limit_is_allowed(self):
        data = {
            "accounts": {"A": 1000.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.0}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "done", "reason": None}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 0.0)
        self.assertAlmostEqual(result["balances"]["B"], 1000.0)

    def test_limit_has_priority_over_funds(self):
        data = {
            "accounts": {"A": 50.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1500.0}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "limit"}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 50.0)
        self.assertAlmostEqual(result["balances"]["B"], 0.0)


class TestFundsRequirement(unittest.TestCase):
    def test_insufficient_funds_is_rejected(self):
        data = {
            "accounts": {"A": 5.0, "B": 10.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 5.5}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "funds"}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 5.0)
        self.assertAlmostEqual(result["balances"]["B"], 10.0)

    def test_spending_exact_balance_is_allowed(self):
        data = {
            "accounts": {"A": 10.0, "B": 5.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "done", "reason": None}],
        )
        self.assertAlmostEqual(result["balances"]["A"], 0.0)
        self.assertAlmostEqual(result["balances"]["B"], 15.0)

    def test_balance_available_depends_on_previous_payments(self):
        data = {
            "accounts": {"A": 100.0, "B": 0.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 60.0},
                {"id": "p2", "from": "A", "to": "B", "amount": 50.0},
                {"id": "p3", "from": "A", "to": "B", "amount": 40.0},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p2", "status": "rejected", "reason": "funds"},
                {"id": "p3", "status": "done", "reason": None},
            ],
        )
        self.assertAlmostEqual(result["balances"]["A"], 0.0)
        self.assertAlmostEqual(result["balances"]["B"], 100.0)


class TestRejectedPaymentsRequirement(unittest.TestCase):
    def test_rejected_payments_do_not_change_balances(self):
        data = {
            "accounts": {"A": 100.0, "B": 20.0},
            "payments": [
                {"id": "p1", "from": "MISSING", "to": "B", "amount": 10.0},
                {"id": "p2", "from": "A", "to": "B", "amount": 1000.01},
                {"id": "p3", "from": "B", "to": "A", "amount": 20.5},
                {"id": "p4", "from": "A", "to": "B", "amount": 10.5},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "no_account"},
                {"id": "p2", "status": "rejected", "reason": "limit"},
                {"id": "p3", "status": "rejected", "reason": "funds"},
                {"id": "p4", "status": "done", "reason": None},
            ],
        )
        self.assertAlmostEqual(result["balances"]["A"], 89.5)
        self.assertAlmostEqual(result["balances"]["B"], 30.5)


if __name__ == "__main__":
    unittest.main()
>>>
