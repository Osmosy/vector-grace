<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 589, "completion_tokens": 4742, "total_tokens": 5331, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2443}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00293355, "allowance": 0.00176013, "tokens": {"input": 589, "output": 4742, "reasoning": 2443, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_example_from_task(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "in", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {"nut": {"free": 6, "reserved": 0}},
                "failed": [],
            },
        )

    def test_empty_operations_preserve_initial_stock(self):
        data = {
            "stock": {"nut": 5, "bolt": 2},
            "ops": [],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {
                    "nut": {"free": 5, "reserved": 0},
                    "bolt": {"free": 2, "reserved": 0},
                },
                "failed": [],
            },
        )

    def test_in_increases_existing_stock_and_adds_new_product(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "in", "sku": "nut", "qty": 2},
                {"op": "in", "sku": "bolt", "qty": 7},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {
                    "nut": {"free": 7, "reserved": 0},
                    "bolt": {"free": 7, "reserved": 0},
                },
                "failed": [],
            },
        )

    def test_out_can_use_all_free_stock(self):
        data = {
            "stock": {"nut": 5, "bolt": 4},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 5},
                {"op": "out", "sku": "bolt", "qty": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {
                    "nut": {"free": 0, "reserved": 0},
                    "bolt": {"free": 2, "reserved": 0},
                },
                "failed": [],
            },
        )

    def test_out_fails_when_stock_is_insufficient_or_product_is_missing(self):
        data = {
            "stock": {"nut": 2},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "bolt", "qty": 1},
                {"op": "out", "sku": "nut", "qty": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {
                    "nut": {"free": 0, "reserved": 0},
                },
                "failed": [0, 1],
            },
        )

    def test_out_cannot_use_reserved_stock(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 4},
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {"nut": {"free": 0, "reserved": 4}},
                "failed": [1],
            },
        )

    def test_reserve_moves_free_stock_to_reserved(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {"nut": {"free": 0, "reserved": 5}},
                "failed": [],
            },
        )

    def test_reserve_failures_do_not_change_stock(self):
        data = {
            "stock": {"nut": 5, "bolt": 3},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 3},
                {"op": "reserve", "id": "r3", "sku": "bolt", "qty": 4},
                {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1},
                {"op": "reserve", "id": "r4", "sku": "bolt", "qty": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {
                    "nut": {"free": 2, "reserved": 3},
                    "bolt": {"free": 1, "reserved": 2},
                },
                "failed": [1, 2, 3],
            },
        )

    def test_reserve_fails_for_missing_product(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {"nut": {"free": 5, "reserved": 0}},
                "failed": [0],
            },
        )

    def test_cancel_returns_reserved_stock_for_each_id(self):
        data = {
            "stock": {"nut": 5, "bolt": 2},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "reserve", "id": "r2", "sku": "bolt", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r2"},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {
                    "nut": {"free": 5, "reserved": 0},
                    "bolt": {"free": 2, "reserved": 0},
                },
                "failed": [],
            },
        )

    def test_cancel_fails_for_unknown_or_already_cancelled_reservation(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "missing"},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {"nut": {"free": 5, "reserved": 0}},
                "failed": [2, 3],
            },
        )

    def test_reservation_id_can_be_reused_after_cancel(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {"nut": {"free": 2, "reserved": 3}},
                "failed": [],
            },
        )

    def test_failed_indices_are_recorded_in_order_for_mixed_operations(self):
        data = {
            "stock": {"nut": 10, "bolt": 5},
            "ops": [
                {"op": "in", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 4},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 5},
                {"op": "out", "sku": "nut", "qty": 4},
                {"op": "cancel", "id": "unknown"},
                {"op": "reserve", "id": "r2", "sku": "bolt", "qty": 6},
                {"op": "in", "sku": "bolt", "qty": 1},
                {"op": "reserve", "id": "r2", "sku": "bolt", "qty": 6},
                {"op": "cancel", "id": "r1"},
                {"op": "out", "sku": "nut", "qty": 8},
                {"op": "reserve", "id": "r3", "sku": "nut", "qty": 1},
                {"op": "cancel", "id": "r2"},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {
                    "nut": {"free": 0, "reserved": 0},
                    "bolt": {"free": 6, "reserved": 0},
                },
                "failed": [3, 4, 5, 10],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
