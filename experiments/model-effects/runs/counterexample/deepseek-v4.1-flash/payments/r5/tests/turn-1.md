<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 507, "completion_tokens": 2211, "total_tokens": 2718, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00118155, "allowance": 0.00118155, "tokens": {"input": 507, "output": 2211, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
tests/test_app.py
```<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestDone(unittest.TestCase):
    def test_example(self):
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

    def test_empty(self):
        self.assertEqual(
            solve({"accounts": {"A": 100.0}, "payments": []}),
            {"balances": {"A": 100.0}, "results": []},
        )

    def test_spend_all_to_zero(self):
        data = {
            "accounts": {"A": 50.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 50.0}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 0, "B": 50.0})
        self.assertEqual(res["results"][0]["status"], "done")

    def test_exactly_1000_ok(self):
        data = {
            "accounts": {"A": 1000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000.0}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 0, "B": 1000.0})
        self.assertEqual(res["results"][0]["status"], "done")

    def test_multiple_in_order(self):
        data = {
            "accounts": {"A": 100.0, "B": 0, "C": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 30.0},
                {"id": "p2", "from": "B", "to": "C", "amount": 20.0},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 70.0, "B": 10.0, "C": 20.0})
        self.assertEqual(
            [r["id"] for r in res["results"]], ["p1", "p2"]
        )
        self.assertTrue(all(r["status"] == "done" for r in res["results"]))


class TestNoAccount(unittest.TestCase):
    def test_from_missing(self):
        data = {
            "accounts": {"B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        res = solve(data)
        self.assertEqual(res["results"][0]["status"], "rejected")
        self.assertEqual(res["results"][0]["reason"], "no_account")
        self.assertEqual(res["balances"], {"B": 0})

    def test_to_missing(self):
        data = {
            "accounts": {"A": 100.0},
            "payments": [{"id": "p1", "from": "A", "to": "X", "amount": 10.0}],
        }
        res = solve(data)
        self.assertEqual(res["results"][0]["status"], "rejected")
        self.assertEqual(res["results"][0]["reason"], "no_account")
        self.assertEqual(res["balances"], {"A": 100.0})

    def test_both_missing(self):
        data = {
            "accounts": {},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        res = solve(data)
        self.assertEqual(res["results"][0]["reason"], "no_account")


class TestLimit(unittest.TestCase):
    def test_over_limit(self):
        data = {
            "accounts": {"A": 2000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000.01}],
        }
        res = solve(data)
        self.assertEqual(res["results"][0]["status"], "rejected")
        self.assertEqual(res["results"][0]["reason"], "limit")
        self.assertEqual(res["balances"], {"A": 2000.0, "B": 0})

    def test_limit_checked_before_funds(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1001.0}],
        }
        res = solve(data)
        self.assertEqual(res["results"][0]["reason"], "limit")


class TestFunds(unittest.TestCase):
    def test_not_enough(self):
        data = {
            "accounts": {"A": 10.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.01}],
        }
        res = solve(data)
        self.assertEqual(res["results"][0]["status"], "rejected")
        self.assertEqual(res["results"][0]["reason"], "funds")
        self.assertEqual(res["balances"], {"A": 10.0, "B": 0})

    def test_no_account_before_funds(self):
        data = {
            "accounts": {"B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        res = solve(data)
        self.assertEqual(res["results"][0]["reason"], "no_account")


class TestDuplicate(unittest.TestCase):
    def test_duplicate_after_done(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 90.0, "B": 10.0})
        self.assertEqual(res["results"][0]["status"], "done")
        self.assertEqual(res["results"][1]["status"], "duplicate")
        self.assertIsNone(res["results"][1]["reason"])

    def test_duplicate_after_rejected(self):
        data = {
            "accounts": {"A": 10.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 100.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 5.0},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 10.0, "B": 0})
        self.assertEqual(res["results"][0]["status"], "rejected")
        self.assertEqual(res["results"][1]["status"], "duplicate")

    def test_duplicate_different_details(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "B", "to": "A", "amount": 5.0},
            ],
        }
        res = solve(data)
        self.assertEqual(res["results"][1]["status"], "duplicate")
        self.assertEqual(res["balances"], {"A": 90.0, "B": 10.0})

    def test_duplicate_does_not_change_balances(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 1000.0},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 90.0, "B": 10.0})


class TestSequentialEffects(unittest.TestCase):
    def test_rejected_then_valid(self):
        data = {
            "accounts": {"A": 10.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 20.0},
                {"id": "p2", "from": "A", "to": "B", "amount": 10.0},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 0, "B": 10.0})
        self.assertEqual(
            [r["status"] for r in res["results"]], ["rejected", "done"]
        )

    def test_insufficient_after_transfer(self):
        data = {
            "accounts": {"A": 50.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 50.0},
                {"id": "p2", "from": "A", "to": "B", "amount": 1.0},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 0, "B": 50.0})
        self.assertEqual(res["results"][1]["status"], "rejected")
        self.assertEqual(res["results"][1]["reason"], "funds")


if __name__ == "__main__":
    unittest.main()
>>>
```
