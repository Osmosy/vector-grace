<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 516, "completion_tokens": 1520, "total_tokens": 2036, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008374, "allowance": 0.0008374, "tokens": {"input": 516, "output": 1520, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestInOut(unittest.TestCase):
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

    def test_in_new_sku(self):
        data = {"stock": {}, "ops": [{"op": "in", "sku": "a", "qty": 3}]}
        self.assertEqual(
            solve(data),
            {"stock": {"a": {"free": 3, "reserved": 0}}, "failed": []},
        )

    def test_out_to_zero(self):
        data = {"stock": {"a": 2}, "ops": [{"op": "out", "sku": "a", "qty": 2}]}
        self.assertEqual(
            solve(data),
            {"stock": {"a": {"free": 0, "reserved": 0}}, "failed": []},
        )

    def test_out_not_enough(self):
        data = {"stock": {"a": 1}, "ops": [{"op": "out", "sku": "a", "qty": 2}]}
        result = solve(data)
        self.assertEqual(result["stock"], {"a": {"free": 1, "reserved": 0}})
        self.assertEqual(result["failed"], [0])

    def test_out_missing_sku(self):
        data = {"stock": {}, "ops": [{"op": "out", "sku": "a", "qty": 1}]}
        result = solve(data)
        self.assertEqual(result["stock"], {})
        self.assertEqual(result["failed"], [0])

    def test_failed_indices_multiple(self):
        data = {"stock": {"a": 1}, "ops": [
            {"op": "out", "sku": "a", "qty": 5},
            {"op": "out", "sku": "a", "qty": 1},
            {"op": "out", "sku": "b", "qty": 1},
            {"op": "in", "sku": "a", "qty": 1},
        ]}
        result = solve(data)
        self.assertEqual(result["failed"], [0, 2])
        self.assertEqual(result["stock"], {"a": {"free": 2, "reserved": 0}})


class TestReserve(unittest.TestCase):
    def test_reserve_ok(self):
        data = {"stock": {"a": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 3},
        ]}
        self.assertEqual(
            solve(data),
            {"stock": {"a": {"free": 2, "reserved": 3}}, "failed": []},
        )

    def test_reserve_not_enough(self):
        data = {"stock": {"a": 2}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 3},
        ]}
        result = solve(data)
        self.assertEqual(result["stock"], {"a": {"free": 2, "reserved": 0}})
        self.assertEqual(result["failed"], [0])

    def test_reserve_missing_sku(self):
        data = {"stock": {}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 1},
        ]}
        result = solve(data)
        self.assertEqual(result["stock"], {})
        self.assertEqual(result["failed"], [0])

    def test_reserve_duplicate_id(self):
        data = {"stock": {"a": 10}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 1},
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 1},
        ]}
        result = solve(data)
        self.assertEqual(result["stock"], {"a": {"free": 9, "reserved": 1}})
        self.assertEqual(result["failed"], [1])

    def test_reserve_after_cancel_same_id(self):
        data = {"stock": {"a": 10}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 2},
            {"op": "cancel", "id": "r1"},
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 4},
        ]}
        result = solve(data)
        self.assertEqual(result["stock"], {"a": {"free": 6, "reserved": 4}})
        self.assertEqual(result["failed"], [])

    def test_out_ignores_reserved(self):
        data = {"stock": {"a": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 3},
            {"op": "out", "sku": "a", "qty": 3},
        ]}
        result = solve(data)
        self.assertEqual(result["stock"], {"a": {"free": 0, "reserved": 3}})
        self.assertEqual(result["failed"], [1])


class TestCancel(unittest.TestCase):
    def test_cancel_ok(self):
        data = {"stock": {"a": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 2},
            {"op": "cancel", "id": "r1"},
        ]}
        self.assertEqual(
            solve(data),
            {"stock": {"a": {"free": 5, "reserved": 0}}, "failed": []},
        )

    def test_cancel_unknown_id(self):
        data = {"stock": {"a": 5}, "ops": [{"op": "cancel", "id": "nope"}]}
        result = solve(data)
        self.assertEqual(result["stock"], {"a": {"free": 5, "reserved": 0}})
        self.assertEqual(result["failed"], [0])

    def test_cancel_twice(self):
        data = {"stock": {"a": 5}, "ops": [
            {"op": "reserve", "id": "r1", "sku": "a", "qty": 2},
            {"op": "cancel", "id": "r1"},
            {"op": "cancel", "id": "r1"},
        ]}
        result = solve(data)
        self.assertEqual(result["stock"], {"a": {"free": 5, "reserved": 0}})
        self.assertEqual(result["failed"], [2])


if __name__ == "__main__":
    unittest.main()
>>>
```
