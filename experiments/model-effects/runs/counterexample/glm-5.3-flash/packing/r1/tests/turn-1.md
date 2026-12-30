<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 3755, "total_tokens": 4224, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2700}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00232335, "allowance": 0.00139401, "tokens": {"input": 469, "output": 3755, "reasoning": 2700, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolveBoxPacking(unittest.TestCase):
    def test_empty_items(self):
        data = {"limit": 10, "items": []}

        result = solve(data)

        self.assertEqual(result, {"boxes": [], "rejected": []})

    def test_item_equal_to_limit_is_accepted(self):
        data = {
            "limit": 10,
            "items": [{"id": "a", "weight": 10, "fragile": False}],
        }

        result = solve(data)

        self.assertEqual(result, {"boxes": [["a"]], "rejected": []})

    def test_first_fit_uses_earliest_fitting_box(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 7, "fragile": False},
                {"id": "b", "weight": 6, "fragile": False},
                {"id": "c", "weight": 5, "fragile": False},
                {"id": "d", "weight": 3, "fragile": False},
                {"id": "e", "weight": 4, "fragile": False},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "boxes": [["a", "d"], ["b", "e"], ["c"]],
                "rejected": [],
            },
        )

    def test_fragile_item_opens_new_box_and_normal_items_reuse_earlier_boxes(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 2, "fragile": False},
                {"id": "f", "weight": 3, "fragile": True},
                {"id": "b", "weight": 4, "fragile": False},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "boxes": [["a", "b"], ["f"]],
                "rejected": [],
            },
        )

    def test_fragile_box_is_not_used_for_later_items(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 10, "fragile": False},
                {"id": "f", "weight": 3, "fragile": True},
                {"id": "b", "weight": 2, "fragile": False},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "boxes": [["a"], ["f"], ["b"]],
                "rejected": [],
            },
        )

    def test_each_fragile_item_gets_its_own_box_at_limit(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "f1", "weight": 10, "fragile": True},
                {"id": "f2", "weight": 10, "fragile": True},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "boxes": [["f1"], ["f2"]],
                "rejected": [],
            },
        )

    def test_over_limit_normal_and_fragile_items_are_rejected_in_order(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "n", "weight": 11, "fragile": False},
                {"id": "f", "weight": 12, "fragile": True},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "boxes": [],
                "rejected": ["n", "f"],
            },
        )

    def test_rejected_items_do_not_affect_boxes_or_order(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "too_heavy", "weight": 11, "fragile": False},
                {"id": "f", "weight": 3, "fragile": True},
                {"id": "fragile_too_heavy", "weight": 12, "fragile": True},
                {"id": "b", "weight": 4, "fragile": False},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "boxes": [["a", "b"], ["f"]],
                "rejected": ["too_heavy", "fragile_too_heavy"],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
