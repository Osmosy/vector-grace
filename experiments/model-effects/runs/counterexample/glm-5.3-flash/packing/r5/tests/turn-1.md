<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 5655, "total_tokens": 6124, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4424}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00346335, "allowance": 0.00207801, "tokens": {"input": 469, "output": 5655, "reasoning": 4424, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
from src.app import solve
import unittest


class TestOrdinaryPacking(unittest.TestCase):
    def test_empty_items(self):
        result = solve({"limit": 10, "items": []})
        self.assertEqual(result, {"boxes": [], "rejected": []})

    def test_uses_first_fitting_box_and_allows_exact_limit(self):
        result = solve({
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 6, "fragile": False},
                {"id": "c", "weight": 4, "fragile": False},
                {"id": "d", "weight": 4, "fragile": False},
            ],
        })

        self.assertEqual(result, {
            "boxes": [["a", "c"], ["b", "d"]],
            "rejected": [],
        })

    def test_item_equal_to_limit_gets_own_box_and_next_opens_another(self):
        result = solve({
            "limit": 10,
            "items": [
                {"id": "full", "weight": 10, "fragile": False},
                {"id": "next", "weight": 1, "fragile": False},
            ],
        })

        self.assertEqual(result, {
            "boxes": [["full"], ["next"]],
            "rejected": [],
        })


class TestFragileItems(unittest.TestCase):
    def test_first_fragile_item_opens_solo_box_that_is_not_reused(self):
        result = solve({
            "limit": 10,
            "items": [
                {"id": "f", "weight": 1, "fragile": True},
                {"id": "n", "weight": 1, "fragile": False},
            ],
        })

        self.assertEqual(result, {
            "boxes": [["f"], ["n"]],
            "rejected": [],
        })

    def test_fragile_items_are_always_alone_and_ordinary_items_skip_them(self):
        result = solve({
            "limit": 10,
            "items": [
                {"id": "a", "weight": 4, "fragile": False},
                {"id": "f1", "weight": 2, "fragile": True},
                {"id": "b", "weight": 5, "fragile": False},
                {"id": "c", "weight": 2, "fragile": False},
                {"id": "f2", "weight": 10, "fragile": True},
            ],
        })

        self.assertEqual(result, {
            "boxes": [["a", "b"], ["f1"], ["c"], ["f2"]],
            "rejected": [],
        })


class TestRejectedItems(unittest.TestCase):
    def test_overweight_items_are_rejected_in_order_even_if_fragile(self):
        result = solve({
            "limit": 10,
            "items": [
                {"id": "too_heavy", "weight": 11, "fragile": False},
                {"id": "heavy_fragile", "weight": 15, "fragile": True},
                {"id": "a", "weight": 3, "fragile": False},
                {"id": "too_heavy_2", "weight": 12, "fragile": False},
                {"id": "fragile_limit", "weight": 10, "fragile": True},
                {"id": "b", "weight": 7, "fragile": False},
            ],
        })

        self.assertEqual(result, {
            "boxes": [["a", "b"], ["fragile_limit"]],
            "rejected": ["too_heavy", "heavy_fragile", "too_heavy_2"],
        })


class TestEveryItemIsAccountedFor(unittest.TestCase):
    def test_each_item_is_in_exactly_one_box_or_rejected(self):
        items = [
            {"id": "n1", "weight": 4, "fragile": False},
            {"id": "f1", "weight": 1, "fragile": True},
            {"id": "n2", "weight": 8, "fragile": False},
            {"id": "n3", "weight": 3, "fragile": False},
            {"id": "f2", "weight": 7, "fragile": True},
            {"id": "n4", "weight": 2, "fragile": False},
            {"id": "n5", "weight": 1, "fragile": False},
            {"id": "f3", "weight": 8, "fragile": True},
        ]

        result = solve({"limit": 7, "items": items})

        boxed_ids = [item_id for box in result["boxes"] for item_id in box]
        all_output_ids = boxed_ids + result["rejected"]
        input_ids = [item["id"] for item in items]

        self.assertEqual(len(all_output_ids), len(input_ids))
        self.assertEqual(set(all_output_ids), set(input_ids))
        self.assertEqual(len(set(all_output_ids)), len(input_ids))
        self.assertEqual(
            result,
            {
                "boxes": [["n1", "n3"], ["f1"], ["f2"], ["n4", "n5"]],
                "rejected": ["n2", "f3"],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
