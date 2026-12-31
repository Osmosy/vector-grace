<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 516, "completion_tokens": 2251, "total_tokens": 2767, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 3}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0012029, "allowance": 0.0012029, "tokens": {"input": 516, "output": 2251, "reasoning": 3, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest
from src.app import solve


class BaseIn(unittest.TestCase):
    def test_example(self):
        data = {"stock": {"nut": 5}, "ops": [
            {"op": "in", "sku": "nut", "qty": 2},
            {"op": "out", "sku": "nut", "qty": 1},
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
            {"op": "cancel", "id": "r1"},
        ]}
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 6, "reserved": 0}}, "failed": []},
        )


class InTests(unittest.TestCase):
    def test_in_new_item(self):
        res = solve({"stock": {}, "ops": [{"op": "in", "sku": "bolt", "qty": 3}]})
        self.assertEqual(res["stock"], {"bolt": {"free": 3, "reserved": 0}})
        self.assertEqual(res["failed"], [])

    def test_in_existing_item(self):
        res = solve({"stock": {"nut": 2}, "ops": [{"op": "in", "sku": "nut", "qty": 1}]})
        self.assertEqual(res["stock"], {"nut": {"free": 3, "reserved": 0}})

    def test_in_after_reserve_keeps_reserved(self):
        res = solve({"stock": {"nut": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
            {"op": "in", "sku": "nut", "qty": 4},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 7, "reserved": 2}})
        self.assertEqual(res["failed"], [])


class OutTests(unittest.TestCase):
    def test_out_exact_to_zero(self):
        res = solve({"stock": {"nut": 5}, "ops": [{"op": "out", "sku": "nut", "qty": 5}]})
        self.assertEqual(res["stock"], {"nut": {"free": 0, "reserved": 0}})
        self.assertEqual(res["failed"], [])

    def test_out_not_enough(self):
        res = solve({"stock": {"nut": 3}, "ops": [{"op": "out", "sku": "nut", "qty": 4}]})
        self.assertEqual(res["stock"], {"nut": {"free": 3, "reserved": 0}})
        self.assertEqual(res["failed"], [0])

    def test_out_missing_item(self):
        res = solve({"stock": {}, "ops": [{"op": "out", "sku": "nut", "qty": 1}]})
        self.assertEqual(res["stock"], {})
        self.assertEqual(res["failed"], [0])

    def test_out_ignores_reserved(self):
        res = solve({"stock": {"nut": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 4},
            {"op": "out", "sku": "nut", "qty": 2},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 1, "reserved": 4}})
        self.assertEqual(res["failed"], [])

    def test_failed_out_does_not_change(self):
        res = solve({"stock": {"nut": 3}, "ops": [
            {"op": "out", "sku": "nut", "qty": 5},
            {"op": "out", "sku": "nut", "qty": 3},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 0, "reserved": 0}})
        self.assertEqual(res["failed"], [0])


class ReserveTests(unittest.TestCase):
    def test_reserve_moves_to_reserved(self):
        res = solve({"stock": {"nut": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 3}]})
        self.assertEqual(res["stock"], {"nut": {"free": 2, "reserved": 3}})
        self.assertEqual(res["failed"], [])

    def test_reserve_not_enough(self):
        res = solve({"stock": {"nut": 2}, "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 3}]})
        self.assertEqual(res["stock"], {"nut": {"free": 2, "reserved": 0}})
        self.assertEqual(res["failed"], [0])

    def test_reserve_missing_item(self):
        res = solve({"stock": {}, "ops": [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 1}]})
        self.assertEqual(res["stock"], {})
        self.assertEqual(res["failed"], [0])

    def test_reserve_duplicate_id(self):
        res = solve({"stock": {"nut": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 4, "reserved": 1}})
        self.assertEqual(res["failed"], [1])

    def test_reserve_id_freed_by_cancel_can_be_reused(self):
        res = solve({"stock": {"nut": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
            {"op": "cancel", "id": "r1"},
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 3, "reserved": 2}})
        self.assertEqual(res["failed"], [])

    def test_reserve_fails_does_not_change(self):
        res = solve({"stock": {"nut": 2}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
            {"op": "reserve", "id": "r2", "sku": "nut", "qty": 2},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 0, "reserved": 2}})
        self.assertEqual(res["failed"], [0])


class CancelTests(unittest.TestCase):
    def test_cancel_returns_to_free(self):
        res = solve({"stock": {"nut": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
            {"op": "cancel", "id": "r1"},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 5, "reserved": 0}})
        self.assertEqual(res["failed"], [])

    def test_cancel_unknown_id(self):
        res = solve({"stock": {"nut": 5}, "ops": [{"op": "cancel", "id": "nope"}]})
        self.assertEqual(res["stock"], {"nut": {"free": 5, "reserved": 0}})
        self.assertEqual(res["failed"], [0])

    def test_cancel_twice_fails_second(self):
        res = solve({"stock": {"nut": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
            {"op": "cancel", "id": "r1"},
            {"op": "cancel", "id": "r1"},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 5, "reserved": 0}})
        self.assertEqual(res["failed"], [2])

    def test_cancel_after_out_of_free(self):
        res = solve({"stock": {"nut": 3}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
            {"op": "out", "sku": "nut", "qty": 1},
            {"op": "cancel", "id": "r1"},
        ]})
        self.assertEqual(res["stock"], {"nut": {"free": 3, "reserved": 0}})
        self.assertEqual(res["failed"], [1])


class FailedTests(unittest.TestCase):
    def test_failed_indices_multiple(self):
        res = solve({"stock": {"nut": 1}, "ops": [
            {"op": "out", "sku": "nut", "qty": 2},
            {"op": "in", "sku": "nut", "qty": 2},
            {"op": "out", "sku": "nut", "qty": 5},
            {"op": "cancel", "id": "x"},
            {"op": "out", "sku": "nut", "qty": 3},
        ]})
        self.assertEqual(res["failed"], [0, 2, 3])
        self.assertEqual(res["stock"], {"nut": {"free": 0, "reserved": 0}})

    def test_failed_sorted(self):
        res = solve({"stock": {}, "ops": [
            {"op": "out", "sku": "a", "qty": 1},
            {"op": "in", "sku": "a", "qty": 1},
            {"op": "out", "sku": "b", "qty": 1},
            {"op": "out", "sku": "a", "qty": 1},
        ]})
        self.assertEqual(res["failed"], [0, 2])
        self.assertEqual(res["stock"], {"a": {"free": 0, "reserved": 0}})


class StockContentsTests(unittest.TestCase):
    def test_stock_includes_initial_and_incoming(self):
        res = solve({"stock": {"a": 1}, "ops": [{"op": "in", "sku": "b", "qty": 2}]})
        self.assertEqual(set(res["stock"]), {"a", "b"})

    def test_empty_ops(self):
        res = solve({"stock": {"a": 4}, "ops": []})
        self.assertEqual(res, {"stock": {"a": {"free": 4, "reserved": 0}}, "failed": []})
>>>

