<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 404, "completion_tokens": 1408, "total_tokens": 1812, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 3}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0007646, "allowance": 0.0007646, "tokens": {"input": 404, "output": 1408, "reasoning": 3, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
tests/test_app.py
import unittest

from src.app import solve


class TestBasicPacking(unittest.TestCase):
    def test_single_item_fits(self):
        data = {"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": False}]}
        self.assertEqual(solve(data), {"boxes": [["a"]], "rejected": []})

    def test_items_in_one_box(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 4, "fragile": False},
                {"id": "b", "weight": 5, "fragile": False},
            ],
        }
        self.assertEqual(solve(data), {"boxes": [["a", "b"]], "rejected": []})

    def test_new_box_opened_when_not_fitting(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 6, "fragile": False},
            ],
        }
        self.assertEqual(solve(data), {"boxes": [["a"], ["b"]], "rejected": []})

    def test_first_fit_box_reused(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 6, "fragile": False},
                {"id": "c", "weight": 4, "fragile": False},
            ],
        }
        self.assertEqual(solve(data), {"boxes": [["a", "c"], ["b"]], "rejected": []})


class TestFragile(unittest.TestCase):
    def test_fragile_alone_in_new_box(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 2, "fragile": False},
                {"id": "b", "weight": 2, "fragile": True},
                {"id": "c", "weight": 2, "fragile": False},
            ],
        }
        self.assertEqual(solve(data), {"boxes": [["a", "c"], ["b"]], "rejected": []})

    def test_nothing_added_after_fragile_box(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 2, "fragile": True},
                {"id": "b", "weight": 1, "fragile": False},
            ],
        }
        self.assertEqual(solve(data), {"boxes": [["a"], ["b"]], "rejected": []})

    def test_heavy_fragile_rejected(self):
        data = {
            "limit": 10,
            "items": [{"id": "a", "weight": 11, "fragile": True}],
        }
        self.assertEqual(solve(data), {"boxes": [], "rejected": ["a"]})


class TestRejection(unittest.TestCase):
    def test_heavier_than_limit_rejected(self):
        data = {
            "limit": 10,
            "items": [{"id": "a", "weight": 11, "fragile": False}],
        }
        self.assertEqual(solve(data), {"boxes": [], "rejected": ["a"]})

    def test_rejected_order_preserved_and_rest_packed(self):
        data = {
            "limit": 5,
            "items": [
                {"id": "a", "weight": 3, "fragile": False},
                {"id": "b", "weight": 7, "fragile": False},
                {"id": "c", "weight": 9, "fragile": False},
                {"id": "d", "weight": 2, "fragile": False},
            ],
        }
        self.assertEqual(solve(data), {"boxes": [["a", "d"]], "rejected": ["b", "c"]})

    def test_equal_to_limit_allowed(self):
        data = {"limit": 10, "items": [{"id": "a", "weight": 10, "fragile": False}]}
        self.assertEqual(solve(data), {"boxes": [["a"]], "rejected": []})

    def test_all_rejected(self):
        data = {
            "limit": 1,
            "items": [
                {"id": "a", "weight": 2, "fragile": False},
                {"id": "b", "weight": 3, "fragile": True},
            ],
        }
        self.assertEqual(solve(data), {"boxes": [], "rejected": ["a", "b"]})


class TestEdgeCases(unittest.TestCase):
    def test_no_items(self):
        self.assertEqual(solve({"limit": 10, "items": []}), {"boxes": [], "rejected": []})

    def test_zero_weight_item(self):
        data = {"limit": 10, "items": [{"id": "a", "weight": 0, "fragile": False}]}
        self.assertEqual(solve(data), {"boxes": [["a"]], "rejected": []})

    def test_each_item_exactly_once(self):
        data = {
            "limit": 3,
            "items": [
                {"id": "a", "weight": 3, "fragile": False},
                {"id": "b", "weight": 3, "fragile": False},
                {"id": "c", "weight": 3, "fragile": False},
            ],
        }
        result = solve(data)
        all_ids = [i for box in result["boxes"] for i in box]
        self.assertEqual(sorted(all_ids), ["a", "b", "c"])
        self.assertEqual(result["rejected"], [])

    def test_boxes_in_order_opened(self):
        data = {
            "limit": 5,
            "items": [
                {"id": "a", "weight": 5, "fragile": False},
                {"id": "b", "weight": 5, "fragile": False},
                {"id": "c", "weight": 5, "fragile": False},
            ],
        }
        self.assertEqual(
            solve(data),
            {"boxes": [["a"], ["b"], ["c"]], "rejected": []},
        )


if __name__ == "__main__":
    unittest.main()
```

```python
src/app.py
# placeholder so tests can import; actual solution not shown
```

```python
src/__init__.py
```
