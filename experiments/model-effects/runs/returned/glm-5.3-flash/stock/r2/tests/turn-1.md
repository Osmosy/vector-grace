<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 589, "completion_tokens": 4303, "total_tokens": 4892, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1750}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0053403, "allowance": 0.00320418, "tokens": {"input": 589, "output": 4303, "reasoning": 1750, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestInitialStockAndIncoming(unittest.TestCase):
    def test_initial_stock_is_reported_with_zero_reserved(self):
        data = {"stock": {"nut": 5}, "ops": []}

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": []},
        )

    def test_in_new_sku_adds_free_stock(self):
        data = {
            "stock": {},
            "ops": [{"op": "in", "sku": "bolt", "qty": 4}],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"bolt": {"free": 4, "reserved": 0}}, "failed": []},
        )

    def test_in_existing_sku_increases_only_free_stock(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "in", "sku": "nut", "qty": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 6, "reserved": 2}}, "failed": []},
        )


class TestOutOperation(unittest.TestCase):
    def test_out_can_take_all_free_stock_to_zero(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "out", "sku": "nut", "qty": 5}],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 0, "reserved": 0}}, "failed": []},
        )

    def test_out_with_insufficient_free_stock_fails_without_changes(self):
        data = {
            "stock": {"nut": 3},
            "ops": [{"op": "out", "sku": "nut", "qty": 4}],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 3, "reserved": 0}}, "failed": [0]},
        )

    def test_out_unknown_sku_fails_and_does_not_add_it(self):
        data = {
            "stock": {"nut": 3},
            "ops": [{"op": "out", "sku": "bolt", "qty": 1}],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 3, "reserved": 0}}, "failed": [0]},
        )

    def test_out_cannot_use_reserved_stock(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 4},
                {"op": "out", "sku": "nut", "qty": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 1, "reserved": 4}}, "failed": [1]},
        )


class TestReserveOperation(unittest.TestCase):
    def test_reserve_can_use_all_free_stock(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 5}],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 0, "reserved": 5}}, "failed": []},
        )

    def test_reserve_with_insufficient_free_stock_fails_without_changes(self):
        data = {
            "stock": {"nut": 3},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 4}],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 3, "reserved": 0}}, "failed": [0]},
        )

    def test_reserve_unknown_sku_fails_and_does_not_add_it(self):
        data = {
            "stock": {"nut": 3},
            "ops": [{"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1}],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 3, "reserved": 0}}, "failed": [0]},
        )

    def test_duplicate_active_reserve_id_fails_even_for_another_sku(self):
        data = {
            "stock": {"nut": 5, "bolt": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {
                    "nut": {"free": 3, "reserved": 2},
                    "bolt": {"free": 5, "reserved": 0},
                },
                "failed": [1],
            },
        )

    def test_failed_reserve_does_not_activate_id(self):
        data = {
            "stock": {"nut": 1},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "in", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 2, "reserved": 1}}, "failed": [0]},
        )


class TestCancelOperation(unittest.TestCase):
    def test_cancel_returns_reserved_quantity_to_free_stock(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": []},
        )

    def test_cancel_unknown_id_fails(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "cancel", "id": "missing"}],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [0]},
        )

    def test_cancel_twice_fails_second_time(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r1"},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [2]},
        )

    def test_cancel_one_of_multiple_reserves(self):
        data = {
            "stock": {"nut": 10},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"stock": {"nut": {"free": 7, "reserved": 3}}, "failed": []},
        )

    def test_id_can_be_reused_after_cancel(self):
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
            {"stock": {"nut": {"free": 2, "reserved": 3}}, "failed": []},
        )


class TestOperationOrderAndFailedIndices(unittest.TestCase):
    def test_mixed_sequence_reports_indices_and_preserves_state(self):
        data = {
            "stock": {"nut": 1},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "cancel", "id": "missing"},
                {"op": "cancel", "id": "r1"},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 1},
                {"op": "in", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 1},
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "stock": {"nut": {"free": 1, "reserved": 1}},
                "failed": [1, 2, 5, 8, 9],
            },
        )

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
            {"stock": {"nut": {"free": 6, "reserved": 0}}, "failed": []},
        )


if __name__ == "__main__":
    unittest.main()
>>>
