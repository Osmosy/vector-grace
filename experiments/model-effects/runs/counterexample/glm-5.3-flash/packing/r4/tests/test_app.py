import unittest

from src.app import solve


class TestWeightLimit(unittest.TestCase):
    def test_item_with_weight_equal_to_limit_is_accepted(self):
        data = {
            "limit": 10,
            "items": [{"id": "a", "weight": 10, "fragile": False}],
        }

        self.assertEqual(
            solve(data),
            {"boxes": [["a"]], "rejected": []},
        )

    def test_box_weight_does_not_exceed_limit(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 4, "fragile": False},
                {"id": "c", "weight": 3, "fragile": False},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {"boxes": [["a", "b"], ["c"]], "rejected": []},
        )


class TestNormalPacking(unittest.TestCase):
    def test_ordinary_item_goes_to_first_fitting_box(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "b", "weight": 6, "fragile": False},
                {"id": "c", "weight": 4, "fragile": False},
                {"id": "d", "weight": 4, "fragile": False},
                {"id": "e", "weight": 5, "fragile": False},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["a", "c"], ["b", "d"], ["e"]],
                "rejected": [],
            },
        )

    def test_new_box_is_opened_when_no_existing_box_fits(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 9, "fragile": False},
                {"id": "b", "weight": 9, "fragile": False},
                {"id": "c", "weight": 9, "fragile": False},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["a"], ["b"], ["c"]],
                "rejected": [],
            },
        )


class TestFragileItems(unittest.TestCase):
    def test_fragile_item_opens_its_own_box_and_blocks_it(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 4, "fragile": False},
                {"id": "b", "weight": 2, "fragile": True},
                {"id": "c", "weight": 6, "fragile": False},
                {"id": "d", "weight": 2, "fragile": False},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["a", "c"], ["b"], ["d"]],
                "rejected": [],
            },
        )


class TestRejectedItems(unittest.TestCase):
    def test_item_heavier_than_limit_is_rejected(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 6, "fragile": False},
                {"id": "heavy-normal", "weight": 11, "fragile": False},
                {"id": "heavy-fragile", "weight": 12, "fragile": True},
                {"id": "b", "weight": 5, "fragile": False},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["a"], ["b"]],
                "rejected": ["heavy-normal", "heavy-fragile"],
            },
        )

    def test_overweight_fragile_item_does_not_open_a_box(self):
        data = {
            "limit": 5,
            "items": [
                {"id": "heavy-fragile", "weight": 6, "fragile": True},
                {"id": "normal", "weight": 2, "fragile": False},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "boxes": [["normal"]],
                "rejected": ["heavy-fragile"],
            },
        )


class TestAllItemsAccountedFor(unittest.TestCase):
    def test_every_item_is_in_exactly_one_box_or_rejected(self):
        data = {
            "limit": 10,
            "items": [
                {"id": "a", "weight": 7, "fragile": False},
                {"id": "b", "weight": 3, "fragile": True},
                {"id": "c", "weight": 3, "fragile": False},
                {"id": "d", "weight": 11, "fragile": True},
                {"id": "e", "weight": 4, "fragile": False},
                {"id": "f", "weight": 5, "fragile": False},
                {"id": "g", "weight": 15, "fragile": False},
            ],
        }

        result = solve(data)
        placed = [item_id for box in result["boxes"] for item_id in box]
        rejected = result["rejected"]

        self.assertEqual(
            result,
            {
                "boxes": [["a", "c"], ["b"], ["e", "f"]],
                "rejected": ["d", "g"],
            },
        )
        self.assertEqual(len(placed) + len(rejected), len(data["items"]))
        self.assertEqual(
            set(placed) | set(rejected),
            {item["id"] for item in data["items"]},
        )
        self.assertFalse(set(placed) & set(rejected))
        self.assertEqual(len(placed), len(set(placed)))
        self.assertEqual(len(rejected), len(set(rejected)))


if __name__ == "__main__":
    unittest.main()
