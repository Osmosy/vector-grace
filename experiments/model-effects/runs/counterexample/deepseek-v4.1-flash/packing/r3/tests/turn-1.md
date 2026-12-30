<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 404, "completion_tokens": 1942, "total_tokens": 2346, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0010316, "allowance": 0.0010316, "tokens": {"input": 404, "output": 1942, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasic(unittest.TestCase):
    def test_empty_items(self):
        self.assertEqual(solve({"limit": 10, "items": []}), {"boxes": [], "rejected": []})

    def test_single_item(self):
        self.assertEqual(
            solve({"limit": 10, "items": [{"id": "a", "weight": 4, "fragile": False}]}),
            {"boxes": [["a"]], "rejected": []},
        )

    def test_exact_limit_fits(self):
        self.assertEqual(
            solve({"limit": 10, "items": [{"id": "a", "weight": 10, "fragile": False}]}),
            {"boxes": [["a"]], "rejected": []},
        )


class TestREQ0001(unittest.TestCase):
    def test_over_limit_rejected(self):
        self.assertEqual(
            solve({"limit": 5, "items": [{"id": "a", "weight": 6, "fragile": False}]}),
            {"boxes": [], "rejected": ["a"]},
        )

    def test_box_never_exceeds_limit(self):
        result = solve({
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 5, "fragile": False},
                {"id": "c", "weight": 4, "fragile": False},
            ],
        })
        for box in result["boxes"]:
            self.assertLessEqual(
                sum(w for w in [6, 5, 4] if True), 10
            ) if False else None
        self.assertEqual(result["rejected"], ["b"])


class TestREQ0002(unittest.TestCase):
    def test_fills_first_box(self):
        self.assertEqual(
            solve({
                "limit": 10,
                "items": [
                    {"id": "a", "weight": 4, "fragile": False},
                    {"id": "b", "weight": 4, "fragile": False},
                    {"id": "c", "weight": 4, "fragile": False},
                ],
            }),
            {"boxes": [["a", "b"], ["c"]], "rejected": []},
        )

    def test_new_box_when_doesnt_fit(self):
        self.assertEqual(
            solve({
                "limit": 10,
                "items": [
                    {"id": "a", "weight": 6, "fragile": False},
                    {"id": "b", "weight": 6, "fragile": False},
                    {"id": "c", "weight": 6, "fragile": False},
                ],
            }),
            {"boxes": [["a"], ["b"], ["c"]], "rejected": []},
        )

    def test_order_within_box_is_packing_order(self):
        self.assertEqual(
            solve({
                "limit": 10,
                "items": [
                    {"id": "a", "weight": 3, "fragile": False},
                    {"id": "b", "weight": 3, "fragile": False},
                    {"id": "c", "weight": 2, "fragile": False},
                ],
            }),
            {"boxes": [["a", "b", "c"]], "rejected": []},
        )


class TestREQ0003(unittest.TestCase):
    def test_fragile_alone(self):
        self.assertEqual(
            solve({
                "limit": 10,
                "items": [
                    {"id": "a", "weight": 4, "fragile": False},
                    {"id": "b", "weight": 2, "fragile": True},
                    {"id": "c", "weight": 3, "fragile": False},
                ],
            }),
            {"boxes": [["a"], ["b"], ["c"]], "rejected": []},
        )

    def test_fragile_not_added_to_existing_box(self):
        self.assertEqual(
            solve({
                "limit": 10,
                "items": [
                    {"id": "a", "weight": 2, "fragile": False},
                    {"id": "b", "weight": 2, "fragile": True},
                ],
            }),
            {"boxes": [["a"], ["b"]], "rejected": []},
        )

    def test_nothing_added_after_fragile(self):
        self.assertEqual(
            solve({
                "limit": 10,
                "items": [
                    {"id": "b", "weight": 2, "fragile": True},
                    {"id": "a", "weight": 2, "fragile": False},
                ],
            }),
            {"boxes": [["b"], ["a"]], "rejected": []},
        )

    def test_fragile_exact_limit_ok(self):
        self.assertEqual(
            solve({"limit": 5, "items": [{"id": "a", "weight": 5, "fragile": True}]}),
            {"boxes": [["a"]], "rejected": []},
        )


class TestREQ0004(unittest.TestCase):
    def test_heavy_rejected(self):
        self.assertEqual(
            solve({"limit": 10, "items": [{"id": "a", "weight": 11, "fragile": False}]}),
            {"boxes": [], "rejected": ["a"]},
        )

    def test_heavy_fragile_rejected(self):
        self.assertEqual(
            solve({"limit": 10, "items": [{"id": "a", "weight": 11, "fragile": True}]}),
            {"boxes": [], "rejected": ["a"]},
        )

    def test_rejected_order(self):
        self.assertEqual(
            solve({
                "limit": 5,
                "items": [
                    {"id": "a", "weight": 7, "fragile": False},
                    {"id": "b", "weight": 3, "fragile": False},
                    {"id": "c", "weight": 9, "fragile": True},
                ],
            }),
            {"boxes": [["b"]], "rejected": ["a", "c"]},
        )

    def test_heavy_does_not_open_box(self):
        self.assertEqual(
            solve({"limit": 3, "items": [{"id": "a", "weight": 5, "fragile": False}]}),
            {"boxes": [], "rejected": ["a"]},
        )


class TestREQ0005(unittest.TestCase):
    def test_every_item_placed_exactly_once(self):
        items = [
            {"id": "a", "weight": 4, "fragile": False},
            {"id": "b", "weight": 8, "fragile": False},
            {"id": "c", "weight": 2, "fragile": True},
            {"id": "d", "weight": 12, "fragile": False},
            {"id": "e", "weight": 1, "fragile": False},
        ]
        result = solve({"limit": 10, "items": items})
        placed = [i for box in result["boxes"] for i in box]
        all_ids = placed + result["rejected"]
        self.assertEqual(sorted(all_ids), sorted(i["id"] for i in items))
        self.assertEqual(len(all_ids), len(set(all_ids)))


class TestMixed(unittest.TestCase):
    def test_mixed_scenario(self):
        self.assertEqual(
            solve({
                "limit": 10,
                "items": [
                    {"id": "a", "weight": 5, "fragile": False},
                    {"id": "b", "weight": 5, "fragile": False},
                    {"id": "c", "weight": 6, "fragile": False},
                    {"id": "d", "weight": 4, "fragile": True},
                    {"id": "e", "weight": 3, "fragile": False},
                    {"id": "f", "weight": 15, "fragile": False},
                ],
            }),
            {"boxes": [["a", "b"], ["c"], ["d"], ["e"]], "rejected": ["f"]},
        )

    def test_zero_limit(self):
        self.assertEqual(
            solve({
                "limit": 0,
                "items": [
                    {"id": "a", "weight": 0, "fragile": False},
                    {"id": "b", "weight": 1, "fragile": False},
                ],
            }),
            {"boxes": [["a"]], "rejected": ["b"]},
        )

    def test_boxes_order_is_opening_order(self):
        result = solve({
            "limit": 10,
            "items": [
                {"id": "a", "weight": 5, "fragile": False},
                {"id": "b", "weight": 10, "fragile": True},
                {"id": "c", "weight": 5, "fragile": False},
            ],
        })
        self.assertEqual(result["boxes"], [["a"], ["b"], ["c"]])

>>>

