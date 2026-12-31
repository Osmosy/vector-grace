<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 516, "completion_tokens": 2026, "total_tokens": 2542, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0010904, "allowance": 0.0010904, "tokens": {"input": 516, "output": 2026, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestIn(unittest.TestCase):
    def test_in_new_sku(self):
        self.assertEqual(
            solve({"stock": {}, "ops": [{"op": "in", "sku": "a", "qty": 3}]}),
            {"stock": {"a": {"free": 3, "reserved": 0}}, "failed": []},
        )

    def test_in_existing_sku(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 1, "reserved": 0}},
                   "ops": [{"op": "in", "sku": "a", "qty": 2}]}),
            {"stock": {"a": {"free": 3, "reserved": 0}}, "failed": []},
        )

    def test_in_does_not_touch_reserved(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 1, "reserved": 2}},
                   "ops": [{"op": "in", "sku": "a", "qty": 4}]}),
            {"stock": {"a": {"free": 5, "reserved": 2}}, "failed": []},
        )


class TestOut(unittest.TestCase):
    def test_out_ok(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 5, "reserved": 0}},
                   "ops": [{"op": "out", "sku": "a", "qty": 2}]}),
            {"stock": {"a": {"free": 3, "reserved": 0}}, "failed": []},
        )

    def test_out_to_zero(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 5, "reserved": 0}},
                   "ops": [{"op": "out", "sku": "a", "qty": 5}]}),
            {"stock": {"a": {"free": 0, "reserved": 0}}, "failed": []},
        )

    def test_out_not_enough(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 1, "reserved": 0}},
                   "ops": [{"op": "out", "sku": "a", "qty": 2}]}),
            {"stock": {"a": {"free": 1, "reserved": 0}}, "failed": [0]},
        )

    def test_out_missing_sku(self):
        self.assertEqual(
            solve({"stock": {}, "ops": [{"op": "out", "sku": "a", "qty": 1}]}),
            {"stock": {}, "failed": [0]},
        )

    def test_out_ignores_reserved(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 1, "reserved": 5}},
                   "ops": [{"op": "out", "sku": "a", "qty": 2}]}),
            {"stock": {"a": {"free": 1, "reserved": 5}}, "failed": [0]},
        )

    def test_out_after_failed_does_not_change(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 2, "reserved": 0}},
                   "ops": [{"op": "out", "sku": "a", "qty": 9},
                           {"op": "out", "sku": "a", "qty": 1}]}),
            {"stock": {"a": {"free": 1, "reserved": 0}}, "failed": [0]},
        )


class TestReserve(unittest.TestCase):
    def test_reserve_ok(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 5, "reserved": 0}},
                   "ops": [{"op": "reserve", "id": "r1", "sku": "a", "qty": 3}]}),
            {"stock": {"a": {"free": 2, "reserved": 3}}, "failed": []},
        )

    def test_reserve_not_enough(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 1, "reserved": 0}},
                   "ops": [{"op": "reserve", "id": "r1", "sku": "a", "qty": 2}]}),
            {"stock": {"a": {"free": 1, "reserved": 0}}, "failed": [0]},
        )

    def test_reserve_missing_sku(self):
        self.assertEqual(
            solve({"stock": {}, "ops": [{"op": "reserve", "id": "r1", "sku": "a", "qty": 1}]}),
            {"stock": {}, "failed": [0]},
        )

    def test_reserve_duplicate_id(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 10, "reserved": 0}},
                   "ops": [{"op": "reserve", "id": "r1", "sku": "a", "qty": 1},
                           {"op": "reserve", "id": "r1", "sku": "a", "qty": 1}]}),
            {"stock": {"a": {"free": 9, "reserved": 1}}, "failed": [1]},
        )

    def test_reserve_same_id_after_cancel(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 10, "reserved": 0}},
                   "ops": [{"op": "reserve", "id": "r1", "sku": "a", "qty": 1},
                           {"op": "cancel", "id": "r1"},
                           {"op": "reserve", "id": "r1", "sku": "a", "qty": 2}]}),
            {"stock": {"a": {"free": 8, "reserved": 2}}, "failed": []},
        )


class TestCancel(unittest.TestCase):
    def test_cancel_ok(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 2, "reserved": 3}},
                   "ops": [{"op": "cancel", "id": "r1"}]}),
            {"stock": {"a": {"free": 5, "reserved": 0}}, "failed": []},
        )

    def test_cancel_unknown_id(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 2, "reserved": 3}},
                   "ops": [{"op": "cancel", "id": "nope"}]}),
            {"stock": {"a": {"free": 2, "reserved": 3}}, "failed": [0]},
        )

    def test_cancel_twice(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 2, "reserved": 3}},
                   "ops": [{"op": "cancel", "id": "r1"},
                           {"op": "cancel", "id": "r1"}]}),
            {"stock": {"a": {"free": 5, "reserved": 0}}, "failed": [1]},
        )


class TestFailedIndices(unittest.TestCase):
    def test_failed_indices_sorted_and_correct(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 1, "reserved": 0}},
                   "ops": [
                       {"op": "out", "sku": "a", "qty": 5},
                       {"op": "in", "sku": "a", "qty": 4},
                       {"op": "reserve", "id": "r1", "sku": "a", "qty": 9},
                       {"op": "out", "sku": "a", "qty": 2},
                       {"op": "cancel", "id": "zz"},
                   ]}),
            {"stock": {"a": {"free": 3, "reserved": 0}}, "failed": [0, 2, 4]},
        )

    def test_empty_ops(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 7, "reserved": 1}}, "ops": []}),
            {"stock": {"a": {"free": 7, "reserved": 1}}, "failed": []},
        )


class TestExample(unittest.TestCase):
    def test_example_from_task(self):
        self.assertEqual(
            solve({"stock": {"nut": 5},
                   "ops": [{"op": "in", "sku": "nut", "qty": 2},
                           {"op": "out", "sku": "nut", "qty": 1},
                           {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                           {"op": "cancel", "id": "r1"}]}),
            {"stock": {"nut": {"free": 6, "reserved": 0}}, "failed": []},
        )


class TestMultipleSkus(unittest.TestCase):
    def test_multiple_skus_independent(self):
        self.assertEqual(
            solve({"stock": {"a": {"free": 1, "reserved": 0}},
                   "ops": [{"op": "in", "sku": "b", "qty": 2},
                           {"op": "out", "sku": "b", "qty": 1},
                           {"op": "out", "sku": "a", "qty": 1}]}),
            {"stock": {"a": {"free": 0, "reserved": 0},
                       "b": {"free": 1, "reserved": 0}}, "failed": []},
        )
>>>

