<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 589, "completion_tokens": 3575, "total_tokens": 4164, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1811}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0044667, "allowance": 0.00268002, "tokens": {"input": 589, "output": 3575, "reasoning": 1811, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_example(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "in", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {"nut": {"free": 6, "reserved": 0}},
                "failed": [],
            },
        )

    def test_in_adds_to_existing_and_creates_new_sku(self):
        data = {
            "stock": {"apple": 2},
            "ops": [
                {"op": "in", "sku": "apple", "qty": 3},
                {"op": "in", "sku": "pear", "qty": 4},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "apple": {"free": 5, "reserved": 0},
                    "pear": {"free": 4, "reserved": 0},
                },
                "failed": [],
            },
        )

    def test_out_uses_only_free_stock_and_may_reach_zero(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "out", "sku": "missing", "qty": 1},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {"nut": {"free": 0, "reserved": 0}},
                "failed": [2, 3],
            },
        )

    def test_out_cannot_use_reserved_stock(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 2},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {"nut": {"free": 0, "reserved": 3}},
                "failed": [1],
            },
        )

    def test_reserve_moves_free_to_reserved_and_rejects_invalid_requests(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r3", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r4", "sku": "missing", "qty": 1},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {"nut": {"free": 0, "reserved": 5}},
                "failed": [2, 3],
            },
        )

    def test_failed_reserve_does_not_activate_id(self):
        data = {
            "stock": {"nut": 2},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 5},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
                {"op": "cancel", "id": "r1"},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {"nut": {"free": 2, "reserved": 0}},
                "failed": [0],
            },
        )

    def test_active_reservation_id_must_be_unique_but_can_be_reused_after_cancel(self):
        data = {
            "stock": {"apple": 5, "pear": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "apple", "qty": 2},
                {"op": "reserve", "id": "r1", "sku": "pear", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "reserve", "id": "r1", "sku": "pear", "qty": 2},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "apple": {"free": 5, "reserved": 0},
                    "pear": {"free": 3, "reserved": 2},
                },
                "failed": [1],
            },
        )

    def test_cancel_returns_reserved_stock_and_rejects_unknown_or_inactive_id(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "missing"},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r1"},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {"nut": {"free": 5, "reserved": 0}},
                "failed": [1, 3],
            },
        )

    def test_failed_operations_do_not_change_state_and_indices_are_ascending(self):
        data = {
            "stock": {"apple": 3, "banana": 4},
            "ops": [
                {"op": "out", "sku": "apple", "qty": 4},
                {"op": "in", "sku": "cherry", "qty": 2},
                {"op": "reserve", "id": "r1", "sku": "banana", "qty": 2},
                {"op": "cancel", "id": "unknown"},
                {"op": "reserve", "id": "r1", "sku": "cherry", "qty": 1},
                {"op": "out", "sku": "banana", "qty": 3},
                {"op": "cancel", "id": "r1"},
                {"op": "out", "sku": "cherry", "qty": 2},
                {"op": "reserve", "id": "r2", "sku": "apple", "qty": 3},
                {"op": "out", "sku": "cherry", "qty": 1},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "apple": {"free": 0, "reserved": 3},
                    "banana": {"free": 4, "reserved": 0},
                    "cherry": {"free": 0, "reserved": 0},
                },
                "failed": [0, 3, 4, 5, 9],
            },
        )

    def test_empty_operations_and_empty_stock(self):
        self.assertEqual(solve({"stock": {}, "ops": []}), {"stock": {}, "failed": []})


if __name__ == "__main__":
    unittest.main()
>>>
