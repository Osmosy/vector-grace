<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 507, "completion_tokens": 1725, "total_tokens": 2232, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00093855, "allowance": 0.00093855, "tokens": {"input": 507, "output": 1725, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestPayments(unittest.TestCase):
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

    def test_drain_to_zero(self):
        data = {
            "accounts": {"A": 50.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 50.0}],
        }
        out = solve(data)
        self.assertEqual(out["balances"], {"A": 0, "B": 50.0})
        self.assertEqual(out["results"][0]["status"], "done")

    def test_exactly_1000_ok(self):
        data = {
            "accounts": {"A": 1000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000.0}],
        }
        out = solve(data)
        self.assertEqual(out["results"][0]["status"], "done")
        self.assertEqual(out["balances"], {"A": 0, "B": 1000.0})

    def test_over_limit(self):
        data = {
            "accounts": {"A": 2000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000.01}],
        }
        out = solve(data)
        self.assertEqual(out["results"][0], {"id": "p1", "status": "rejected", "reason": "limit"})
        self.assertEqual(out["balances"], {"A": 2000.0, "B": 0})

    def test_no_account_from(self):
        data = {
            "accounts": {"B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        out = solve(data)
        self.assertEqual(out["results"][0], {"id": "p1", "status": "rejected", "reason": "no_account"})

    def test_no_account_to(self):
        data = {
            "accounts": {"A": 100.0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        out = solve(data)
        self.assertEqual(out["results"][0], {"id": "p1", "status": "rejected", "reason": "no_account"})
        self.assertEqual(out["balances"], {"A": 100.0})

    def test_insufficient_funds(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10.0}],
        }
        out = solve(data)
        self.assertEqual(out["results"][0], {"id": "p1", "status": "rejected", "reason": "funds"})
        self.assertEqual(out["balances"], {"A": 5.0, "B": 0})

    def test_rejected_duplicate_does_not_change_balances(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }
        out = solve(data)
        self.assertEqual(
            out["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "funds"},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )
        self.assertEqual(out["balances"], {"A": 5.0, "B": 0})

    def test_duplicate_after_done(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }
        out = solve(data)
        self.assertEqual(out["results"][1], {"id": "p1", "status": "duplicate", "reason": None})
        self.assertEqual(out["balances"], {"A": 90.0, "B": 10.0})

    def test_reason_priority_limit_before_funds(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 2000.0}],
        }
        out = solve(data)
        self.assertEqual(out["results"][0]["reason"], "limit")

    def test_reason_priority_no_account_before_limit(self):
        data = {
            "accounts": {"B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 2000.0}],
        }
        out = solve(data)
        self.assertEqual(out["results"][0]["reason"], "no_account")

    def test_sequential_balance_updates(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 30.0},
                {"id": "p2", "from": "B", "to": "A", "amount": 20.0},
                {"id": "p3", "from": "A", "to": "B", "amount": 90.0},
            ],
        }
        out = solve(data)
        self.assertEqual(out["balances"], {"A": 90.0, "B": 10.0})
        self.assertEqual(
            out["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p2", "status": "done", "reason": None},
                {"id": "p3", "status": "rejected", "reason": "funds"},
            ],
        )

    def test_rejected_does_not_mark_id_seen(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 2000.0},
                {"id": "p1", "from": "A", "to": "B", "amount": 10.0},
            ],
        }
        out = solve(data)
        self.assertEqual(out["results"][1]["status"], "duplicate")
        self.assertEqual(out["balances"], {"A": 100.0, "B": 0})


if __name__ == "__main__":
    unittest.main()
>>>
```
