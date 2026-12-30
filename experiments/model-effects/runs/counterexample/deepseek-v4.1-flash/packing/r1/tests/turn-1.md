<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 404, "completion_tokens": 1404, "total_tokens": 1808, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0007626, "allowance": 0.0007626, "tokens": {"input": 404, "output": 1404, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasic(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(solve({"limit": 10, "items": []}), {"boxes": [], "rejected": []})

    def test_single_item(self):
        self.assertEqual(
            solve({"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": False}]}),
            {"boxes": [["a"]], "rejected": []},
        )

    def test_exact_limit_ok(self):
        self.assertEqual(
            solve({"limit": 5, "items": [{"id": "a", "weight": 5, "fragile": False}]}),
            {"boxes": [["a"]], "rejected": []},
        )


class TestPacking(unittest.TestCase):
    def test_first_fit_box(self):
        self.assertEqual(
            solve(
                {
                    "limit": 10,
                    "items": [
                        {"id": "a", "weight": 6, "fragile": False},
                        {"id": "b", "weight": 4, "fragile": False},
                        {"id": "c", "weight": 4, "fragile": False},
                    ],
                }
            ),
            {"boxes": [["a", "b"], ["c"]], "rejected": []},
        )

    def test_new_box_when_not_fit(self):
        self.assertEqual(
            solve(
                {
                    "limit": 10,
                    "items": [
                        {"id": "a", "weight": 7, "fragile": False},
                        {"id": "b", "weight": 7, "fragile": False},
                    ],
                }
            ),
            {"boxes": [["a"], ["b"]], "rejected": []},
        )

    def test_fills_earliest_box(self):
        self.assertEqual(
            solve(
                {
                    "limit": 10,
                    "items": [
                        {"id": "a", "weight": 5, "fragile": False},
                        {"id": "b", "weight": 5, "fragile": False},
                        {"id": "c", "weight": 5, "fragile": False},
                        {"id": "d", "weight": 1, "fragile": False},
                    ],
                }
            ),
            {"boxes": [["a", "b"], ["c", "d"]], "rejected": []},
        )


class TestFragile(unittest.TestCase):
    def test_fragile_alone(self):
        self.assertEqual(
            solve(
                {
                    "limit": 10,
                    "items": [
                        {"id": "a", "weight": 1, "fragile": True},
                        {"id": "b", "weight": 1, "fragile": False},
                    ],
                }
            ),
            {"boxes": [["a"], ["b"]], "rejected": []},
        )

    def test_nothing_added_to_fragile_box(self):
        self.assertEqual(
            solve(
                {
                    "limit": 10,
                    "items": [
                        {"id": "a", "weight": 1, "fragile": False},
                        {"id": "b", "weight": 2, "fragile": True},
                        {"id": "c", "weight": 1, "fragile": False},
                    ],
                }
            ),
            {"boxes": [["a"], ["b"], ["c"]], "rejected": []},
        )

    def test_fragile_too_heavy_rejected(self):
        self.assertEqual(
            solve(
                {
                    "limit": 5,
                    "items": [{"id": "a", "weight": 7, "fragile": True}],
                }
            ),
            {"boxes": [], "rejected": ["a"]},
        )


class TestRejected(unittest.TestCase):
    def test_too_heavy_rejected(self):
        self.assertEqual(
            solve(
                {
                    "limit": 5,
                    "items": [{"id": "a", "weight": 6, "fragile": False}],
                }
            ),
            {"boxes": [], "rejected": ["a"]},
        )

    def test_rejected_order(self):
        self.assertEqual(
            solve(
                {
                    "limit": 5,
                    "items": [
                        {"id": "a", "weight": 9, "fragile": False},
                        {"id": "b", "weight": 3, "fragile": False},
                        {"id": "c", "weight": 8, "fragile": True},
                    ],
                }
            ),
            {"boxes": [["b"]], "rejected": ["a", "c"]},
        )


class TestMixed(unittest.TestCase):
    def test_mixed_flow(self):
        self.assertEqual(
            solve(
                {
                    "limit": 10,
                    "items": [
                        {"id": "a", "weight": 4, "fragile": False},
                        {"id": "b", "weight": 12, "fragile": False},
                        {"id": "c", "weight": 6, "fragile": True},
                        {"id": "d", "weight": 6, "fragile": False},
                        {"id": "e", "weight": 4, "fragile": False},
                        {"id": "f", "weight": 11, "fragile": True},
                    ],
                }
            ),
            {"boxes": [["a", "d"], ["c"], ["e"]], "rejected": ["b", "f"]},
        )

    def test_every_item_placed_once(self):
        result = solve(
            {
                "limit": 7,
                "items": [
                    {"id": "a", "weight": 3, "fragile": False},
                    {"id": "b", "weight": 7, "fragile": True},
                    {"id": "c", "weight": 4, "fragile": False},
                    {"id": "d", "weight": 8, "fragile": False},
                    {"id": "e", "weight": 3, "fragile": False},
                ],
            }
        )
        placed = [i for box in result["boxes"] for i in box]
        self.assertEqual(sorted(placed + result["rejected"]), ["a", "b", "c", "d", "e"])
        self.assertEqual(sorted(placed), sorted(set(placed)))
        self.assertEqual(result, {"boxes": [["a"], ["b"], ["c", "e"]], "rejected": ["d"]})


if __name__ == "__main__":
    unittest.main()
>>>
```
