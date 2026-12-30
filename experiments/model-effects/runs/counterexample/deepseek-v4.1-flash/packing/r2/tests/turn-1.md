<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 404, "completion_tokens": 1877, "total_tokens": 2281, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0009991, "allowance": 0.0009991, "tokens": {"input": 404, "output": 1877, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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

    def test_exact_limit(self):
        self.assertEqual(
            solve({"limit": 10, "items": [{"id": "a", "weight": 10, "fragile": False}]}),
            {"boxes": [["a"]], "rejected": []},
        )


class TestREQ0001(unittest.TestCase):
    def test_box_weight_not_exceed_limit(self):
        result = solve({"limit": 10, "items": [
            {"id": "a", "weight": 6, "fragile": False},
            {"id": "b", "weight": 6, "fragile": False},
        ]})
        self.assertEqual(result["rejected"], [])
        for box in result["boxes"]:
            self.assertLessEqual(sum(w for i, w in [(i, 6) for i in box]), 10)

    def test_exact_limit_allowed(self):
        result = solve({"limit": 10, "items": [
            {"id": "a", "weight": 4, "fragile": False},
            {"id": "b", "weight": 6, "fragile": False},
        ]})
        self.assertEqual(result, {"boxes": [["a", "b"]], "rejected": []})


class TestREQ0002(unittest.TestCase):
    def test_first_fit_box(self):
        self.assertEqual(
            solve({"limit": 10, "items": [
                {"id": "a", "weight": 4, "fragile": False},
                {"id": "b", "weight": 4, "fragile": False},
                {"id": "c", "weight": 4, "fragile": False},
            ]}),
            {"boxes": [["a", "b", "c"]], "rejected": []},
        )

    def test_new_box_when_not_fit(self):
        self.assertEqual(
            solve({"limit": 10, "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 6, "fragile": False},
            ]}),
            {"boxes": [["a"], ["b"]], "rejected": []},
        )

    def test_uses_earliest_box_with_space(self):
        # a:6, b:6 -> new box; c:4 fits into first box (6+4=10)
        self.assertEqual(
            solve({"limit": 10, "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 6, "fragile": False},
                {"id": "c", "weight": 4, "fragile": False},
            ]}),
            {"boxes": [["a", "c"], ["b"]], "rejected": []},
        )


class TestREQ0003(unittest.TestCase):
    def test_fragile_alone(self):
        self.assertEqual(
            solve({"limit": 10, "items": [
                {"id": "a", "weight": 2, "fragile": True},
                {"id": "b", "weight": 2, "fragile": False},
            ]}),
            {"boxes": [["a"], ["b"]], "rejected": []},
        )

    def test_nothing_added_after_fragile(self):
        self.assertEqual(
            solve({"limit": 10, "items": [
                {"id": "a", "weight": 1, "fragile": True},
                {"id": "b", "weight": 1, "fragile": False},
            ]}),
            {"boxes": [["a"], ["b"]], "rejected": []},
        )

    def test_normal_not_placed_into_fragile_box(self):
        # fragile box opened first, normal item must open its own box
        self.assertEqual(
            solve({"limit": 10, "items": [
                {"id": "a", "weight": 5, "fragile": True},
                {"id": "b", "weight": 5, "fragile": False},
                {"id": "c", "weight": 5, "fragile": False},
            ]}),
            {"boxes": [["a"], ["b", "c"]], "rejected": []},
        )


class TestREQ0004(unittest.TestCase):
    def test_overweight_rejected(self):
        self.assertEqual(
            solve({"limit": 10, "items": [{"id": "a", "weight": 11, "fragile": False}]}),
            {"boxes": [], "rejected": ["a"]},
        )

    def test_overweight_fragile_rejected(self):
        self.assertEqual(
            solve({"limit": 10, "items": [{"id": "a", "weight": 11, "fragile": True}]}),
            {"boxes": [], "rejected": ["a"]},
        )

    def test_rejected_in_item_order(self):
        self.assertEqual(
            solve({"limit": 5, "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 3, "fragile": False},
                {"id": "c", "weight": 7, "fragile": False},
            ]}),
            {"boxes": [["b"]], "rejected": ["a", "c"]},
        )


class TestREQ0005(unittest.TestCase):
    def test_every_item_accounted(self):
        items = [
            {"id": "a", "weight": 3, "fragile": False},
            {"id": "b", "weight": 12, "fragile": True},
            {"id": "c", "weight": 3, "fragile": True},
            {"id": "d", "weight": 4, "fragile": False},
            {"id": "e", "weight": 8, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        placed = [i for box in result["boxes"] for i in box]
        all_ids = sorted(placed + result["rejected"])
        self.assertEqual(all_ids, ["a", "b", "c", "d", "e"])
        self.assertEqual(len(placed), len(set(placed)))


class TestOrdering(unittest.TestCase):
    def test_boxes_in_open_order(self):
        self.assertEqual(
            solve({"limit": 10, "items": [
                {"id": "a", "weight": 8, "fragile": False},
                {"id": "b", "weight": 8, "fragile": False},
                {"id": "c", "weight": 2, "fragile": False},
            ]}),
            {"boxes": [["a", "c"], ["b"]], "rejected": []},
        )

    def test_items_in_packing_order(self):
        self.assertEqual(
            solve({"limit": 10, "items": [
                {"id": "a", "weight": 5, "fragile": False},
                {"id": "b", "weight": 5, "fragile": False},
                {"id": "c", "weight": 5, "fragile": False},
            ]}),
            {"boxes": [["a", "b"], ["c"]], "rejected": []},
        )


class TestMixed(unittest.TestCase):
    def test_complex(self):
        items = [
            {"id": "a", "weight": 15, "fragile": False},   # rejected
            {"id": "b", "weight": 4, "fragile": True},     # box 1 (alone)
            {"id": "c", "weight": 10, "fragile": False},   # box 2
            {"id": "d", "weight": 6, "fragile": False},    # box 3
            {"id": "e", "weight": 4, "fragile": False},    # fits box 3 (6+4=10)
            {"id": "f", "weight": 5, "fragile": False},    # box 4
        ]
        self.assertEqual(
            solve({"limit": 10, "items": items}),
            {"boxes": [["b"], ["c"], ["d", "e"], ["f"]], "rejected": ["a"]},
        )

>>>
```
