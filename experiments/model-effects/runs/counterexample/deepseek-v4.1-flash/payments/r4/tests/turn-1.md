<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 507, "completion_tokens": 2172, "total_tokens": 2679, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00116205, "allowance": 0.00116205, "tokens": {"input": 507, "output": 2172, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasicPayment(unittest.TestCase):
    def test_example_from_task(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.5}],
        }
        self.assertEqual(
            solve(data),
            {
                "balances": {"A": 89.5, "B": 10.5},
                "results": [{"id": "p1", "status": "done", "reason": None}],
            },
        )

    def test_empty_payments(self):
        data = {"accounts": {"A": 100.0}, "payments": []}
        self.assertEqual(solve(data), {"balances": {"A": 100.0}, "results": []})

    def test_empty_accounts(self):
        data = {"accounts": {}, "payments": []}
        self.assertEqual(solve(data), {"balances": {}, "results": []})


class TestNoAccount(unittest.TestCase):
    def test_missing_from(self):
        data = {
            "accounts": {"B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][0]["reason"], "no_account")
        self.assertEqual(result["balances"], {"B": 0})

    def test_missing_to(self):
        data = {
            "accounts": {"A": 100.0},
            "payments": [{"id": "p1", "from": "A", "to": "C", "amount": 1.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][0]["reason"], "no_account")
        self.assertEqual(result["balances"], {"A": 100.0})

    def test_no_account_checked_before_limit(self):
        data = {
            "accounts": {"A": 100.0},
            "payments": [{"id": "p1", "from": "X", "to": "C", "amount": 5000.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][0]["reason"], "no_account")

    def test_no_account_checked_before_funds(self):
        data = {
            "accounts": {"A": 1.0},
            "payments": [{"id": "p1", "from": "X", "to": "A", "amount": 100.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][0]["reason"], "no_account")


class TestLimit(unittest.TestCase):
    def test_exactly_1000_allowed(self):
        data = {
            "accounts": {"A": 1000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "done")
        self.assertEqual(result["balances"], {"A": 0, "B": 1000.0})

    def test_over_1000_rejected(self):
        data = {
            "accounts": {"A": 100000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000.01}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][0]["reason"], "limit")
        self.assertEqual(result["balances"], {"A": 100000.0, "B": 0})

    def test_limit_checked_before_funds(self):
        data = {
            "accounts": {"A": 1.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 2000.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][0]["reason"], "limit")


class TestFunds(unittest.TestCase):
    def test_exact_balance_allowed(self):
        data = {
            "accounts": {"A": 50.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 50.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "done")
        self.assertEqual(result["balances"], {"A": 0, "B": 50.0})

    def test_insufficient_funds(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 5.01}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][0]["reason"], "funds")
        self.assertEqual(result["balances"], {"A": 5.0, "B": 0})


class TestDuplicate(unittest.TestCase):
    def test_duplicate_after_done(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }
        result = solve(data)
        self.assertEqual(result["results"][1]["status"], "duplicate")
        self.assertIsNone(result["results"][1]["reason"])
        self.assertEqual(result["balances"], {"A": 90.0, "B": 10.0})

    def test_duplicate_after_rejected_does_not_change_balances(self):
        data = {
            "accounts": {"A": 1.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 100.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 1.0},
            ],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][1]["status"], "duplicate")
        self.assertEqual(result["balances"], {"A": 1.0, "B": 0})

    def test_duplicate_checked_before_other_checks(self):
        data = {
            "accounts": {"A": 1.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "X", "to": "Y", "amount": 5000.0},
            ],
        }
        result = solve(data)
        self.assertEqual(result["results"][1]["status"], "duplicate")
        self.assertIsNone(result["results"][1]["reason"])


class TestOrderAndMultiple(unittest.TestCase):
    def test_sequential_payments_order_matters(self):
        data = {
            "accounts": {"A": 10.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 6.0},
                {"id": "p2", "from": "A", "to": "B", "amount": 6.0},
            ],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "done")
        self.assertEqual(result["results"][1]["status"], "rejected")
        self.assertEqual(result["results"][1]["reason"], "funds")
        self.assertEqual(result["balances"], {"A": 4.0, "B": 6.0})

    def test_results_same_order_as_payments(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 1.0},
                {"id": "p2", "from": "A", "to": "X", "amount": 1.0},
                {"id": "p3", "from": "A", "to": "B", "amount": 2000.0},
                {"id": "p4", "from": "A", "to": "B", "amount": 1000.0},
            ],
        }
        result = solve(data)
        statuses = [r["status"] for r in result["results"]]
        self.assertEqual(statuses, ["done", "rejected", "rejected", "done"])
        self.assertEqual([r["id"] for r in result["results"]], ["p1", "p2", "p3", "p4"])
        self.assertEqual(result["balances"], {"A": 99.0, "B": 1.0})

    def test_self_transfer(self):
        data = {
            "accounts": {"A": 10.0},
            "payments": [{"id": "p1", "from": "A", "to": "A", "amount": 5.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "done")
        self.assertEqual(result["balances"], {"A": 10.0})


if __name__ == "__main__":
    unittest.main()
>>>
```
