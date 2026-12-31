<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 589, "completion_tokens": 7394, "total_tokens": 7983, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 5223, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00452475, "allowance": 0.00271485, "tokens": {"input": 589, "output": 7394, "reasoning": 5223, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolveBasicsAndIn(unittest.TestCase):
    def test_statement_example(self):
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

    def test_in_creates_new_sku_and_preserves_reserved(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "in", "sku": "nut", "qty": 4},
                {"op": "in", "sku": "bolt", "qty": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "nut": {"free": 6, "reserved": 3},
                    "bolt": {"free": 2, "reserved": 0},
                },
                "failed": [],
            },
        )

    def test_initial_stock_without_operations(self):
        data = {
            "stock": {"a": 1, "b": 4},
            "ops": [],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "a": {"free": 1, "reserved": 0},
                    "b": {"free": 4, "reserved": 0},
                },
                "failed": [],
            },
        )

    def test_empty_input(self):
        self.assertEqual(
            solve({"stock": {}, "ops": []}),
            {"stock": {}, "failed": []},
        )


class TestSolveOut(unittest.TestCase):
    def test_out_uses_only_free_and_can_empty_it(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {"nut": {"free": 0, "reserved": 3}},
                "failed": [1, 3],
            },
        )

    def test_out_missing_sku_does_not_create_stock_entry(self):
        data = {
            "stock": {},
            "ops": [
                {"op": "out", "sku": "x", "qty": 1},
                {"op": "in", "sku": "y", "qty": 2},
                {"op": "out", "sku": "y", "qty": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {"y": {"free": 0, "reserved": 0}},
                "failed": [0],
            },
        )


class TestSolveReserve(unittest.TestCase):
    def test_reserve_failure_and_duplicate_id_do_not_change_state(self):
        data = {
            "stock": {"a": 2},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "a", "qty": 3},
                {"op": "in", "sku": "a", "qty": 3},
                {"op": "reserve", "id": "r1", "sku": "a", "qty": 4},
                {"op": "reserve", "id": "r1", "sku": "a", "qty": 1},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {"a": {"free": 5, "reserved": 0}},
                "failed": [0, 3],
            },
        )

    def test_reserve_missing_sku_fails_without_creating_entry(self):
        data = {
            "stock": {},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "ghost", "qty": 1},
                {"op": "in", "sku": "a", "qty": 1},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {"a": {"free": 1, "reserved": 0}},
                "failed": [0],
            },
        )

    def test_reservation_id_is_unique_across_skus(self):
        data = {
            "stock": {"a": 3, "b": 3},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "a", "qty": 1},
                {"op": "reserve", "id": "r1", "sku": "b", "qty": 1},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "a": {"free": 3, "reserved": 0},
                    "b": {"free": 3, "reserved": 0},
                },
                "failed": [1],
            },
        )


class TestSolveCancel(unittest.TestCase):
    def test_cancel_unknown_and_repeated_cancel_fail(self):
        data = {
            "stock": {"a": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "a", "qty": 2},
                {"op": "cancel", "id": "missing"},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r1"},
                {"op": "out", "sku": "a", "qty": 5},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {"a": {"free": 0, "reserved": 0}},
                "failed": [1, 3],
            },
        )

    def test_reservation_id_can_be_reused_after_cancel(self):
        data = {
            "stock": {"a": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "a", "qty": 3},
                {"op": "cancel", "id": "r1"},
                {"op": "reserve", "id": "r1", "sku": "a", "qty": 4},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {"a": {"free": 5, "reserved": 0}},
                "failed": [],
            },
        )

    def test_multiple_reservations_are_tracked_separately(self):
        data = {
            "stock": {"a": 10},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "a", "qty": 3},
                {"op": "reserve", "id": "r2", "sku": "a", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "out", "sku": "a", "qty": 8},
                {"op": "cancel", "id": "r2"},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {"a": {"free": 2, "reserved": 0}},
                "failed": [],
            },
        )


class TestSolveOrderingAndFailures(unittest.TestCase):
    def test_operations_are_sequential_and_failed_indices_are_collected(self):
        data = {
            "stock": {"a": 2},
            "ops": [
                {"op": "out", "sku": "a", "qty": 3},
                {"op": "in", "sku": "a", "qty": 1},
                {"op": "reserve", "id": "r", "sku": "a", "qty": 2},
                {"op": "out", "sku": "a", "qty": 2},
                {"op": "reserve", "id": "r", "sku": "a", "qty": 1},
                {"op": "cancel", "id": "r"},
                {"op": "cancel", "id": "missing"},
                {"op": "out", "sku": "a", "qty": 3},
                {"op": "in", "sku": "b", "qty": 4},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "a": {"free": 0, "reserved": 0},
                    "b": {"free": 4, "reserved": 0},
                },
                "failed": [0, 3, 4, 6],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
</FILE>
