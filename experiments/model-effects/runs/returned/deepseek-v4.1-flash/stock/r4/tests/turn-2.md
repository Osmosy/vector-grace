<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2919, "completion_tokens": 4679, "total_tokens": 7598, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00277735, "allowance": 0.00277735, "tokens": {"input": 2919, "output": 4679, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
import unittest

from src.app import solve


class TestIn(unittest.TestCase):
    def test_in_existing_sku(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "in", "sku": "nut", "qty": 2}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 7, "reserved": 0}}, "failed": []},
        )

    def test_in_new_sku(self):
        data = {"stock": {}, "ops": [{"op": "in", "sku": "bolt", "qty": 3}]}
        self.assertEqual(
            solve(data),
            {"stock": {"bolt": {"free": 3, "reserved": 0}}, "failed": []},
        )

    def test_initial_sku_stays_without_ops(self):
        data = {"stock": {"nut": 5}, "ops": []}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": []},
        )


class TestOut(unittest.TestCase):
    def test_out_within_free(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "out", "sku": "nut", "qty": 3}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 2, "reserved": 0}}, "failed": []},
        )

    def test_out_to_zero(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "out", "sku": "nut", "qty": 5}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 0, "reserved": 0}}, "failed": []},
        )

    def test_out_more_than_free_fails(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "out", "sku": "nut", "qty": 6}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [0]},
        )

    def test_out_missing_sku_fails(self):
        data = {"stock": {}, "ops": [{"op": "out", "sku": "nut", "qty": 1}]}
        self.assertEqual(
            solve(data),
            {"stock": {}, "failed": [0]},
        )

    def test_out_ignores_reserved(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 3},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 2, "reserved": 3}}, "failed": [1]},
        )


class TestReserve(unittest.TestCase):
    def test_reserve_moves_to_reserved(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 3}],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 2, "reserved": 3}}, "failed": []},
        )

    def test_reserve_whole_free(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 5}],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 0, "reserved": 5}}, "failed": []},
        )

    def test_reserve_more_than_free_fails(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 6}],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [0]},
        )

    def test_reserve_missing_sku_fails(self):
        data = {
            "stock": {},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 1}],
        }
        self.assertEqual(
            solve(data),
            {"stock": {}, "failed": [0]},
        )

    def test_reserve_duplicate_active_id_fails(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 3, "reserved": 2}}, "failed": [1]},
        )

    def test_reserve_id_reusable_after_cancel(self):
        data = {
            "stock": {"nut": 10},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 8, "reserved": 2}}, "failed": []},
        )


class TestCancel(unittest.TestCase):
    def test_cancel_returns_to_free(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": []},
        )

    def test_cancel_unknown_id_fails(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "cancel", "id": "r1"}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [0]},
        )

    def test_cancel_twice_fails_second(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [2]},
        )

    def test_cancel_does_not_touch_other_reserves(self):
        data = {
            "stock": {"nut": 10},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 8, "reserved": 3}}, "failed": []},
        )


class TestExample(unittest.TestCase):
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
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 6, "reserved": 0}}, "failed": []},
        )


class TestFailedIndices(unittest.TestCase):
    def test_failed_indices_are_ordered_and_correct(self):
        data = {
            "stock": {"nut": 2},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 5},
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "in", "sku": "bolt", "qty": 1},
                {"op": "out", "sku": "nut", "qty": 1},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "nut": {"free": 0, "reserved": 0},
                    "bolt": {"free": 1, "reserved": 0},
                },
                "failed": [0, 2],
            },
        )

    def test_failed_operation_changes_nothing(self):
        data = {
            "stock": {"nut": 1},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 0, "reserved": 0}}, "failed": [0]},
        )


class TestMultipleSkus(unittest.TestCase):
    def test_multiple_skus_independent(self):
        data = {
            "stock": {"nut": 5, "bolt": 1},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 5},
                {"op": "out", "sku": "bolt", "qty": 1},
                {"op": "in", "sku": "screw", "qty": 4},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "nut": {"free": 0, "reserved": 5},
                    "bolt": {"free": 0, "reserved": 0},
                    "screw": {"free": 4, "reserved": 0},
                },
                "failed": [],
            },
        )


if __name__ == "__main__":
    unittest.main()
```

<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestIn(unittest.TestCase):
    def test_in_existing_sku(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "in", "sku": "nut", "qty": 2}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 7, "reserved": 0}}, "failed": []},
        )

    def test_in_new_sku(self):
        data = {"stock": {}, "ops": [{"op": "in", "sku": "bolt", "qty": 3}]}
        self.assertEqual(
            solve(data),
            {"stock": {"bolt": {"free": 3, "reserved": 0}}, "failed": []},
        )

    def test_initial_sku_stays_without_ops(self):
        data = {"stock": {"nut": 5}, "ops": []}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": []},
        )


class TestOut(unittest.TestCase):
    def test_out_within_free(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "out", "sku": "nut", "qty": 3}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 2, "reserved": 0}}, "failed": []},
        )

    def test_out_to_zero(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "out", "sku": "nut", "qty": 5}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 0, "reserved": 0}}, "failed": []},
        )

    def test_out_more_than_free_fails(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "out", "sku": "nut", "qty": 6}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [0]},
        )

    def test_out_missing_sku_fails(self):
        data = {"stock": {}, "ops": [{"op": "out", "sku": "nut", "qty": 1}]}
        self.assertEqual(
            solve(data),
            {"stock": {}, "failed": [0]},
        )

    def test_out_ignores_reserved(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 3},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 2, "reserved": 3}}, "failed": [1]},
        )


class TestReserve(unittest.TestCase):
    def test_reserve_moves_to_reserved(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 3}],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 2, "reserved": 3}}, "failed": []},
        )

    def test_reserve_whole_free(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 5}],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 0, "reserved": 5}}, "failed": []},
        )

    def test_reserve_more_than_free_fails(self):
        data = {
            "stock": {"nut": 5},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 6}],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [0]},
        )

    def test_reserve_missing_sku_fails(self):
        data = {
            "stock": {},
            "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 1}],
        }
        self.assertEqual(
            solve(data),
            {"stock": {}, "failed": [0]},
        )

    def test_reserve_duplicate_active_id_fails(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 3, "reserved": 2}}, "failed": [1]},
        )

    def test_reserve_id_reusable_after_cancel(self):
        data = {
            "stock": {"nut": 10},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 8, "reserved": 2}}, "failed": []},
        )


class TestCancel(unittest.TestCase):
    def test_cancel_returns_to_free(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": []},
        )

    def test_cancel_unknown_id_fails(self):
        data = {"stock": {"nut": 5}, "ops": [{"op": "cancel", "id": "r1"}]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [0]},
        )

    def test_cancel_twice_fails_second(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 5, "reserved": 0}}, "failed": [2]},
        )

    def test_cancel_does_not_touch_other_reserves(self):
        data = {
            "stock": {"nut": 10},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r2", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 8, "reserved": 3}}, "failed": []},
        )


class TestExample(unittest.TestCase):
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
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 6, "reserved": 0}}, "failed": []},
        )


class TestFailedIndices(unittest.TestCase):
    def test_failed_indices_are_ordered_and_correct(self):
        data = {
            "stock": {"nut": 2},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 5},
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "in", "sku": "bolt", "qty": 1},
                {"op": "out", "sku": "nut", "qty": 1},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "nut": {"free": 0, "reserved": 0},
                    "bolt": {"free": 1, "reserved": 0},
                },
                "failed": [0, 2],
            },
        )

    def test_failed_operation_changes_nothing(self):
        data = {
            "stock": {"nut": 1},
            "ops": [
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 0, "reserved": 0}}, "failed": [0]},
        )


class TestMultipleSkus(unittest.TestCase):
    def test_multiple_skus_independent(self):
        data = {
            "stock": {"nut": 5, "bolt": 1},
            "ops": [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 5},
                {"op": "out", "sku": "bolt", "qty": 1},
                {"op": "in", "sku": "screw", "qty": 4},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "stock": {
                    "nut": {"free": 0, "reserved": 5},
                    "bolt": {"free": 0, "reserved": 0},
                    "screw": {"free": 4, "reserved": 0},
                },
                "failed": [],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
