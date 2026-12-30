<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 4788, "total_tokens": 5257, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 3823}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00294315, "allowance": 0.00176589, "tokens": {"input": 469, "output": 4788, "reasoning": 3823, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class SolveRequirementsTest(unittest.TestCase):
    def test_normal_items_use_first_fitting_box_and_exact_limit_is_allowed(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 5, "fragile": False},
                {"id": "c", "weight": 4, "fragile": False},
                {"id": "d", "weight": 1, "fragile": False},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["a", "c"], ["b", "d"]],
                "rejected": [],
            },
        )

    def test_fragile_opens_own_box_and_cannot_receive_later_items(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 4, "fragile": False},
                {"id": "b", "weight": 2, "fragile": True},
                {"id": "c", "weight": 3, "fragile": False},
                {"id": "d", "weight": 7, "fragile": False},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["a", "c"], ["b"], ["d"]],
                "rejected": [],
            },
        )

    def test_each_consecutive_fragile_item_gets_a_separate_box(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "f1", "weight": 10, "fragile": True},
                {"id": "f2", "weight": 10, "fragile": True},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["f1"], ["f2"]],
                "rejected": [],
            },
        )

    def test_overweight_items_are_rejected_even_when_fragile(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "x", "weight": 11, "fragile": False},
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "y", "weight": 11, "fragile": True},
                {"id": "b", "weight": 10, "fragile": True},
                {"id": "c", "weight": 4, "fragile": False},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["a", "c"], ["b"]],
                "rejected": ["x", "y"],
            },
        )

    def test_every_item_appears_exactly_once_in_boxes_or_rejected(self):
        items = [
            {"id": "a", "weight": 3, "fragile": False},
            {"id": "b", "weight": 5, "fragile": False},
            {"id": "c", "weight": 2, "fragile": True},
            {"id": "d", "weight": 4, "fragile": False},
            {"id": "e", "weight": 8, "fragile": False},
            {"id": "f", "weight": 9, "fragile": True},
            {"id": "g", "weight": 1, "fragile": False},
            {"id": "h", "weight": 7, "fragile": True},
        ]
        result = solve({"limit": 7, "items": items})

        packed_ids = [
            item_id
            for box in result["boxes"]
            for item_id in box
        ]
        accounted_ids = packed_ids + result["rejected"]
        expected_ids = [item["id"] for item in items]

        self.assertEqual(sorted(accounted_ids), sorted(expected_ids))

    def test_empty_items_produces_empty_result(self):
        self.assertEqual(
            solve({"limit": 10, "items": []}),
            {
                "boxes": [],
                "rejected": [],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
