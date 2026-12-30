<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 3371, "total_tokens": 3840, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 2234}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00205532, "allowance": 0.00123319, "tokens": {"input": 213, "output": 3371, "reasoning": 2234, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest
from collections import Counter

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_empty_items_returns_no_boxes_and_no_rejected(self):
        result = solve({"limit": 10, "items": []})
        self.assertEqual(result, {"boxes": [], "rejected": []})

    def test_normal_items_use_first_fitting_box_in_order(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 5, "fragile": False},
                {"id": "c", "weight": 4, "fragile": False},
                {"id": "d", "weight": 5, "fragile": False},
            ],
        }
        result = solve(data)
        self.assertEqual(
            result,
            {"boxes": [["a", "c"], ["b", "d"]], "rejected": []},
        )

    def test_exact_limit_is_allowed_for_normal_item(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "exact", "weight": 10, "fragile": False},
                {"id": "next", "weight": 1, "fragile": False},
            ],
        }
        result = solve(data)
        self.assertEqual(
            result,
            {"boxes": [["exact"], ["next"]], "rejected": []},
        )

    def test_overweight_normal_items_are_rejected_in_input_order(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "too-heavy-1", "weight": 11, "fragile": False},
                {"id": "b", "weight": 4, "fragile": False},
                {"id": "too-heavy-2", "weight": 12, "fragile": False},
                {"id": "d", "weight": 6, "fragile": False},
            ],
        }
        result = solve(data)
        self.assertEqual(
            result,
            {"boxes": [["b", "d"]], "rejected": ["too-heavy-1", "too-heavy-2"]},
        )

    def test_fragile_item_gets_own_closed_box(self):
        data = {
            "limit": 5,
            "items": [
                {"id": "a", "weight": 3, "fragile": False},
                {"id": "b", "weight": 1, "fragile": True},
                {"id": "c", "weight": 2, "fragile": False},
                {"id": "d", "weight": 2, "fragile": False},
            ],
        }
        result = solve(data)
        self.assertEqual(
            result,
            {"boxes": [["a", "c"], ["b"], ["d"]], "rejected": []},
        )

    def test_overweight_fragile_item_is_rejected_and_opens_no_box(self):
        data = {
            "limit": 5,
            "items": [
                {"id": "a", "weight": 6, "fragile": True},
                {"id": "b", "weight": 2, "fragile": False},
                {"id": "c", "weight": 5, "fragile": True},
                {"id": "d", "weight": 6, "fragile": True},
            ],
        }
        result = solve(data)
        self.assertEqual(
            result,
            {"boxes": [["b"], ["c"]], "rejected": ["a", "d"]},
        )

    def test_mixed_items_satisfy_all_placement_rules(self):
        items = [
            {"id": "a", "weight": 4, "fragile": False},
            {"id": "b", "weight": 8, "fragile": False},
            {"id": "c", "weight": 2, "fragile": True},
            {"id": "d", "weight": 3, "fragile": False},
            {"id": "e", "weight": 5, "fragile": False},
            {"id": "f", "weight": 6, "fragile": True},
            {"id": "g", "weight": 8, "fragile": True},
            {"id": "h", "weight": 1, "fragile": False},
        ]
        data = {"limit": 7, "items": items}
        result = solve(data)
        self.assertEqual(
            result,
            {
                "boxes": [["a", "d"], ["c"], ["e", "h"], ["f"]],
                "rejected": ["b", "g"],
            },
        )

        placed_ids = [item_id for box in result["boxes"] for item_id in box]
        all_output_ids = placed_ids + result["rejected"]
        self.assertEqual(
            Counter(all_output_ids),
            Counter(item["id"] for item in items),
        )


if __name__ == "__main__":
    unittest.main()
>>>
