<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 404, "completion_tokens": 1958, "total_tokens": 2362, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0010396, "allowance": 0.0010396, "tokens": {"input": 404, "output": 1958, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasic(unittest.TestCase):
    def test_empty_items(self):
        self.assertEqual(solve({"limit": 10, "items": []}), {"boxes": [], "rejected": []})

    def test_single_item(self):
        result = solve({"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": False}]})
        self.assertEqual(result, {"boxes": [["a"]], "rejected": []})

    def test_exact_limit_fits(self):
        result = solve({"limit": 10, "items": [{"id": "a", "weight": 10, "fragile": False}]})
        self.assertEqual(result, {"boxes": [["a"]], "rejected": []})

    def test_rejected_heavier_than_limit(self):
        result = solve({"limit": 5, "items": [{"id": "a", "weight": 6, "fragile": False}]})
        self.assertEqual(result, {"boxes": [], "rejected": ["a"]})

    def test_rejected_heavy_fragile(self):
        result = solve({"limit": 5, "items": [{"id": "a", "weight": 7, "fragile": True}]})
        self.assertEqual(result, {"boxes": [], "rejected": ["a"]})


class TestPackingOrder(unittest.TestCase):
    def test_first_box_with_space(self):
        items = [
            {"id": "a", "weight": 4, "fragile": False},
            {"id": "b", "weight": 3, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["a", "b"]], "rejected": []})

    def test_new_box_when_no_space(self):
        items = [
            {"id": "a", "weight": 8, "fragile": False},
            {"id": "b", "weight": 3, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["a"], ["b"]], "rejected": []})

    def test_returns_to_first_box_with_space(self):
        items = [
            {"id": "a", "weight": 8, "fragile": False},
            {"id": "b", "weight": 3, "fragile": False},
            {"id": "c", "weight": 2, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["a", "c"], ["b"]], "rejected": []})

    def test_order_within_box(self):
        items = [
            {"id": "a", "weight": 2, "fragile": False},
            {"id": "b", "weight": 3, "fragile": False},
            {"id": "c", "weight": 4, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["a", "b", "c"]], "rejected": []})

    def test_exact_fill_then_new_box(self):
        items = [
            {"id": "a", "weight": 10, "fragile": False},
            {"id": "b", "weight": 5, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["a"], ["b"]], "rejected": []})


class TestFragile(unittest.TestCase):
    def test_fragile_alone(self):
        result = solve({"limit": 10, "items": [{"id": "a", "weight": 2, "fragile": True}]})
        self.assertEqual(result, {"boxes": [["a"]], "rejected": []})

    def test_nothing_after_fragile_in_same_box(self):
        items = [
            {"id": "a", "weight": 2, "fragile": True},
            {"id": "b", "weight": 2, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["a"], ["b"]], "rejected": []})

    def test_nothing_before_fragile_in_same_box(self):
        items = [
            {"id": "a", "weight": 2, "fragile": False},
            {"id": "b", "weight": 2, "fragile": True},
            {"id": "c", "weight": 2, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["a"], ["b"], ["c"]], "rejected": []})

    def test_regular_items_can_fill_around_fragile_boxes(self):
        items = [
            {"id": "a", "weight": 2, "fragile": True},
            {"id": "b", "weight": 10, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["a"], ["b"]], "rejected": []})


class TestRejected(unittest.TestCase):
    def test_rejected_in_order(self):
        items = [
            {"id": "a", "weight": 11, "fragile": False},
            {"id": "b", "weight": 5, "fragile": False},
            {"id": "c", "weight": 12, "fragile": True},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["b"]], "rejected": ["a", "c"]})

    def test_rejected_does_not_open_box(self):
        items = [
            {"id": "a", "weight": 20, "fragile": False},
            {"id": "b", "weight": 4, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [["b"]], "rejected": ["a"]})

    def test_all_rejected(self):
        items = [
            {"id": "a", "weight": 11, "fragile": False},
            {"id": "b", "weight": 15, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result, {"boxes": [], "rejected": ["a", "b"]})


class TestInvariants(unittest.TestCase):
    def test_every_item_exactly_one_place(self):
        items = [
            {"id": "a", "weight": 4, "fragile": False},
            {"id": "b", "weight": 11, "fragile": False},
            {"id": "c", "weight": 3, "fragile": True},
            {"id": "d", "weight": 2, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        placed = [i for box in result["boxes"] for i in box]
        all_ids = placed + result["rejected"]
        self.assertEqual(sorted(all_ids), ["a", "b", "c", "d"])
        self.assertEqual(len(all_ids), len(set(all_ids)))

    def test_box_weights_within_limit(self):
        weights = {"a": 4, "b": 3, "c": 8, "d": 2, "e": 10, "f": 1}
        items = [{"id": k, "weight": v, "fragile": False} for k, v in weights.items()]
        result = solve({"limit": 10, "items": items})
        for box in result["boxes"]:
            self.assertLessEqual(sum(weights[i] for i in box), 10)

    def test_fragile_boxes_contain_single_item(self):
        items = [
            {"id": "a", "weight": 2, "fragile": True},
            {"id": "b", "weight": 2, "fragile": False},
            {"id": "c", "weight": 1, "fragile": True},
        ]
        result = solve({"limit": 10, "items": items})
        fragile_ids = {"a", "c"}
        for box in result["boxes"]:
            if set(box) & fragile_ids:
                self.assertEqual(len(box), 1)

    def test_rejected_items_exceed_limit(self):
        items = [
            {"id": "a", "weight": 11, "fragile": False},
            {"id": "b", "weight": 3, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        self.assertEqual(result["rejected"], ["a"])
        self.assertLessEqual(3, 10)


if __name__ == "__main__":
    unittest.main()
>>>
```
