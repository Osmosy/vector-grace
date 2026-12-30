<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 507, "completion_tokens": 2123, "total_tokens": 2630, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00113755, "allowance": 0.00113755, "tokens": {"input": 507, "output": 2123, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# tests/test_app.py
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

    def test_no_account_from(self):
        data = {
            "accounts": {"A": 100.0},
            "payments": [{"id": "p1", "from": "X", "to": "A", "amount": 10}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 100.0})
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "rejected", "reason": "no_account"}]
        )

    def test_no_account_to(self):
        data = {
            "accounts": {"A": 100.0},
            "payments": [{"id": "p1", "from": "A", "to": "X", "amount": 10}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 100.0})
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "rejected", "reason": "no_account"}]
        )

    def test_limit_just_over(self):
        data = {
            "accounts": {"A": 2000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000.01}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 2000.0, "B": 0})
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "rejected", "reason": "limit"}]
        )

    def test_limit_exactly_1000_ok(self):
        data = {
            "accounts": {"A": 1000.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 1000}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 0, "B": 1000})
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "done", "reason": None}]
        )

    def test_funds_insufficient(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 5.0, "B": 0})
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "rejected", "reason": "funds"}]
        )

    def test_funds_exact_to_zero(self):
        data = {
            "accounts": {"A": 10.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 0, "B": 10})
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "done", "reason": None}]
        )

    def test_reason_priority_limit_before_funds(self):
        # нет счёта получателя? нет — проверяем limit важнее funds:
        # счёт есть, лимит превышен и денег мало
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 2000}],
        }
        res = solve(data)
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "rejected", "reason": "limit"}]
        )

    def test_reason_priority_no_account_before_limit(self):
        data = {
            "accounts": {"A": 5.0},
            "payments": [{"id": "p1", "from": "A", "to": "X", "amount": 2000}],
        }
        res = solve(data)
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "rejected", "reason": "no_account"}]
        )

    def test_duplicate_after_done(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 90.0, "B": 10})
        self.assertEqual(
            res["results"],
            [
                {"id": "p1", "status": "done", "reason": None},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )

    def test_duplicate_after_rejected_no_balance_change(self):
        data = {
            "accounts": {"A": 5.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10},  # funds
                {"id": "p1", "from": "A", "to": "B", "amount": 10},  # duplicate
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 5.0, "B": 0})
        self.assertEqual(
            res["results"],
            [
                {"id": "p1", "status": "rejected", "reason": "funds"},
                {"id": "p1", "status": "duplicate", "reason": None},
            ],
        )

    def test_duplicate_id_differs_in_other_fields(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 10},
                {"id": "p1", "from": "B", "to": "A", "amount": 20},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 90.0, "B": 10})
        self.assertEqual(res["results"][1]["status"], "duplicate")

    def test_multiple_payments_in_order(self):
        data = {
            "accounts": {"A": 100.0, "B": 0, "C": 50.0},
            "payments": [
                {"id": "p1", "from": "A", "to": "B", "amount": 30},
                {"id": "p2", "from": "B", "to": "C", "amount": 30},
                {"id": "p3", "from": "C", "to": "A", "amount": 80},
                {"id": "p4", "from": "A", "to": "B", "amount": 1000},
            ],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 50.0, "B": 0, "C": 0})
        statuses = [r["status"] for r in res["results"]]
        self.assertEqual(statuses, ["done", "done", "rejected", "rejected"])
        self.assertEqual(res["results"][2]["reason"], "funds")
        self.assertEqual(res["results"][3]["reason"], "limit")

    def test_no_payments(self):
        data = {"accounts": {"A": 100.0}, "payments": []}
        self.assertEqual(
            solve(data),
            {"balances": {"A": 100.0}, "results": []},
        )

    def test_empty_accounts(self):
        data = {"accounts": {}, "payments": []}
        self.assertEqual(solve(data), {"balances": {}, "results": []})

    def test_rejected_does_not_change_balances(self):
        data = {
            "accounts": {"A": 100.0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 10000}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 100.0, "B": 0})

    def test_zero_amount_ok(self):
        data = {
            "accounts": {"A": 0, "B": 0},
            "payments": [{"id": "p1", "from": "A", "to": "B", "amount": 0}],
        }
        res = solve(data)
        self.assertEqual(res["balances"], {"A": 0, "B": 0})
        self.assertEqual(
            res["results"], [{"id": "p1", "status": "done", "reason": None}]
        )


if __name__ == "__main__":
    unittest.main()
```

