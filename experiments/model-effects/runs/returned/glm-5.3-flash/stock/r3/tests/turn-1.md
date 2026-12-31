<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 589, "completion_tokens": 6560, "total_tokens": 7149, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 3916, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00402435, "allowance": 0.00241461, "tokens": {"input": 589, "output": 6560, "reasoning": 3916, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestIncomingAndOutgoing(unittest.TestCase):
    def test_empty_ops_preserves_initial_stock(self):
        data = {
            "stock": {"nut": 5, "bolt": 2},
            "ops": [],
        }
        expected = {
            "stock": {
                "nut": {"free": 5, "reserved": 0},
                "bolt": {"free": 2, "reserved": 0},
            },
            "failed": [],
        }
        self.assertEqual(solve(data), expected)

    def test_in_creates_new_item(self):
        data = {
            "stock": {},
            "ops": [{"op": "in", "sku": "bolt", "qty": 7}],
        }
        expected = {
            "stock": {"bolt": {"free": 7, "reserved": 0}},
            "failed": [],
        }
        self.assertEqual(solve(data), expected)

    def test_in_increases_free_and_preserves_reserved(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "in", "sku": "nut", "qty": 3},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 6, "reserved": 2}},
            "failed": [],
        }
        self.assertEqual(solve(data), expected)

    def test_out_can_reduce_free_to_zero(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 3},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 0, "reserved": 0}},
            "failed": [],
        }
        self.assertEqual(solve(data), expected)

    def test_out_fails_when_insufficient_and_changes_nothing(self):
        data = {
            "stock": {"nut": 2},
            "ops": [{"op": "out", "sku": "nut", "qty": 3}],
        }
        expected = {
            "stock": {"nut": {"free": 2, "reserved": 0}},
            "failed": [0],
        }
        self.assertEqual(solve(data), expected)

    def test_out_cannot_use_reserved_stock(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 2},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 0, "reserved": 3}},
            "failed": [1],
        }
        self.assertEqual(solve(data), expected)

    def test_out_missing_item_fails_without_creating_stock(self):
        data = {
            "stock": {},
            "ops": [{"op": "out", "sku": "nut", "qty": 1}],
        }
        expected = {
            "stock": {},
            "failed": [0],
        }
        self.assertEqual(solve(data), expected)


class TestReservations(unittest.TestCase):
    def test_reserve_moves_exact_free_amount_to_reserved(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 5},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 0, "reserved": 5}},
            "failed": [],
        }
        self.assertEqual(solve(data), expected)

    def test_reserve_insufficient_fails_and_later_reserve_works(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 3},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 2},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 0, "reserved": 5}},
            "failed": [1],
        }
        self.assertEqual(solve(data), expected)

    def test_reserve_missing_item_fails_without_creating_stock(self):
        data = {
            "stock": {},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 1}],
        }
        expected = {
            "stock": {},
            "failed": [0],
        }
        self.assertEqual(solve(data), expected)

    def test_duplicate_active_id_fails_even_for_other_sku(self):
        data = {
            "stock": {"nut": 5, "bolt": 4},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1},
                {"op": "cancel", "id": "r1"},
            ],
        }
        expected = {
            "stock": {
                "nut": {"free": 5, "reserved": 0},
                "bolt": {"free": 4, "reserved": 0},
            },
            "failed": [1],
        }
        self.assertEqual(solve(data), expected)

    def test_same_id_can_be_used_after_cancel(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 2, "reserved": 3}},
            "failed": [],
        }
        self.assertEqual(solve(data), expected)

    def test_cancel_restores_only_matching_reservation(self):
        data = {
            "stock": {"nut": 10},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 4},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 7, "reserved": 3}},
            "failed": [],
        }
        self.assertEqual(solve(data), expected)

    def test_cancel_unknown_id_fails(self):
        data = {
            "stock": {"nut": 3},
            "ops": [{"op": "cancel", "id": "missing"}],
        }
        expected = {
            "stock": {"nut": {"free": 3, "reserved": 0}},
            "failed": [0],
        }
        self.assertEqual(solve(data), expected)

    def test_cancel_twice_second_fails(self):
        data = {
            "stock": {"nut": 3},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r1"},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 3, "reserved": 0}},
            "failed": [2],
        }
        self.assertEqual(solve(data), expected)

    def test_cancel_after_failed_reserve_fails(self):
        data = {
            "stock": {"nut": 2},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 2, "reserved": 0}},
            "failed": [0, 1],
        }
        self.assertEqual(solve(data), expected)

    def test_skus_are_independent(self):
        data = {
            "stock": {"nut": 4, "bolt": 3},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r2", "sku": "bolt", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "out", "sku": "bolt", "qty": 2},
            ],
        }
        expected = {
            "stock": {
                "nut": {"free": 4, "reserved": 0},
                "bolt": {"free": 1, "reserved": 2},
            },
            "failed": [3],
        }
        self.assertEqual(solve(data), expected)


class TestOperationOrderingAndFailures(unittest.TestCase):
    def test_example_from_description(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "in", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }
        expected = {
            "stock": {"nut": {"free": 6, "reserved": 0}},
            "failed": [],
        }
        self.assertEqual(solve(data), expected)

    def test_failed_indices_are_exact_and_ascending(self):
        data = {
            "stock": {"nut": 2, "bolt": 2},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 3},
                {"op": "in", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "cancel", "id": "missing"},
                {"op": "cancel", "id": "r1"},
                {"op": "out", "sku": "nut", "qty": 3},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 1},
            ],
        }
        expected = {
            "stock": {
                "nut": {"free": 0, "reserved": 0},
                "bolt": {"free": 2, "reserved": 0},
            },
            "failed": [0, 3, 4, 7],
        }
        self.assertEqual(solve(data), expected)


if __name__ == "__main__":
    unittest.main()
>>>
