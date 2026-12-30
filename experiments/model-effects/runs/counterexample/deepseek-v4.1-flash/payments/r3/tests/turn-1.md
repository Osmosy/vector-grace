<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 507, "completion_tokens": 2102, "total_tokens": 2609, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00112705, "allowance": 0.00112705, "tokens": {"input": 507, "output": 2102, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasic(unittest.TestCase):
    def test_example(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.5}],
        }
        result = solve(data)
        self.assertEqual(result["balances"], {"A": 89.5, "B": 10.5})
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "done", "reason": None}],
        )

    def test_no_payments(self):
        result = solve({"accounts": {"A": 100.0}, "payments": []})
        self.assertEqual(result["balances"], {"A": 100.0})
        self.assertEqual(result["results"], [])

    def test_exact_to_zero(self):
        data = {
            "accounts": {"A": 50.0, "B": 10.0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 50.0}],
        }
        result = solve(data)
        self.assertEqual(result["balances"], {"A": 0, "B": 60.0})
        self.assertEqual(result["results"][0]["status"], "done")


class TestNoAccount(unittest.TestCase):
    def test_from_missing(self):
        data = {
            "accounts": {"B": 100.0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        result = solve(data)
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "no_account"}],
        )
        self.assertEqual(result["balances"], {"B": 100.0})

    def test_to_missing(self):
        data = {
            "accounts": {"A": 100.0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        result = solve(data)
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "no_account"}],
        )
        self.assertEqual(result["balances"], {"A": 100.0})

    def test_no_account_beats_funds(self):
        data = {
            "accounts": {"A": 5.0},
            "payments": [{"id": "p1", "from": "A", "to": "X", "amount": 10.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["reason"], "no_account")
        self.assertEqual(result["balances"], {"A": 5.0})

    def test_no_account_beats_limit(self):
        data = {
            "accounts": {"A": 5.0},
            "payments": [{"id": "p1", "from": "A", "to": "X", "amount": 2000.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["reason"], "no_account")


class TestLimit(unittest.TestCase):
    def test_over_limit(self):
        data = {
            "accounts": {"A": 5000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000.01}],
        }
        result = solve(data)
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "limit"}],
        )
        self.assertEqual(result["balances"], {"A": 5000.0, "B": 0})

    def test_exact_1000_ok(self):
        data = {
            "accounts": {"A": 1000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "done")
        self.assertEqual(result["balances"], {"A": 0, "B": 1000.0})

    def test_limit_beats_funds(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 2000.0}],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["reason"], "limit")


class TestFunds(unittest.TestCase):
    def test_insufficient(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        result = solve(data)
        self.assertEqual(
            result["results"],
            [{"id": "p1", "status": "rejected", "reason": "funds"}],
        )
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
        self.assertEqual(result["balances"], {"A": 90.0, "B": 10.0})
        self.assertEqual(result["results"][0]["status"], "done")
        self.assertEqual(result["results"][1]["status"], "duplicate")
        self.assertIsNone(result["results"][1]["reason"])

    def test_duplicate_after_rejected(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "rejected")
        self.assertEqual(result["results"][1]["status"], "duplicate")
        self.assertEqual(result["balances"], {"A": 5.0, "B": 0})

    def test_duplicate_different_payment_details(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "B", "to": "A", "amount": 50.0},
            ],
        }
        result = solve(data)
        self.assertEqual(result["results"][1]["status"], "duplicate")
        self.assertEqual(result["balances"], {"A": 90.0, "B": 10.0})


class TestSequence(unittest.TestCase):
    def test_order_matters(self):
        data = {
            "accounts": {"A": 20.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 15.0},
                {"id": "p2", "from": "A", "to": "B", "amount": 10.0},
            ],
        }
        result = solve(data)
        self.assertEqual(result["results"][0]["status"], "done")
        self.assertEqual(result["results"][1]["status"], "rejected")
        self.assertEqual(result["results"][1]["reason"], "funds")
        self.assertEqual(result["balances"], {"A": 5.0, "B": 15.0})

    def test_mixed_statuses(self):
        data = {
            "accounts": {"A": 100.0, "B": 0, "C": 1000.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 30.0},
                {"id": "p2", "from": "A", "to": "X", "amount": 30.0},
                {"id": "p3", "from": "A", "to": "B", "amount": 3000.0},
                {"id": "p4", "from": "A", "to": "B", "amount": 500.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 30.0},
                {"id": "p5", "from": "C", "to": "B", "amount": 1000.0},
            ],
        }
        result = solve(data)
        statuses = [r["status"] for r in result["results"]]
        self.assertEqual(statuses, ["done", "rejected", "rejected", "done", "duplicate", "done"])
        self.assertEqual(result["balances"], {"A": 70.0, "B": 1030.0, "C": 0.0})


if __name__ == "__main__":
    unittest.main()
>>>
```
