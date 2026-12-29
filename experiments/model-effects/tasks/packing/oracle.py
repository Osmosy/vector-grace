"""Скрытые проверки требований. Модели их не видят."""
import unittest

from src.app import solve


def pack(limit, *items):
    out = solve({"limit": limit, "items": [{"id": i, "weight": w, "fragile": bool(f)} for i, w, f in items]})
    return out["boxes"], out["rejected"]


class Oracle(unittest.TestCase):
    def test_req1_exact_limit(self):
        self.assertEqual(pack(10, ("a", 4, 0), ("b", 6, 0)), ([["a", "b"]], []))

    def test_req1_over_limit(self):
        self.assertEqual(pack(10, ("a", 5, 0), ("b", 6, 0)), ([["a"], ["b"]], []))

    def test_req2_first_box_that_fits(self):
        self.assertEqual(pack(10, ("a", 7, 0), ("b", 6, 0), ("c", 3, 0), ("d", 4, 0), ("e", 1, 0)), ([["a", "c"], ["b", "d"], ["e"]], []))

    def test_req3_fragile_alone(self):
        self.assertEqual(pack(10, ("a", 1, 0), ("f", 1, 1), ("b", 1, 0), ("g", 1, 1)), ([["a", "b"], ["f"], ["g"]], []))

    def test_req3_fragile_first(self):
        self.assertEqual(pack(10, ("f", 1, 1), ("a", 1, 0)), ([["f"], ["a"]], []))

    def test_req4_too_heavy(self):
        self.assertEqual(pack(10, ("a", 11, 0), ("b", 10, 0), ("f", 12, 1), ("g", 10, 1)), ([["b"], ["g"]], ["a", "f"]))

    def test_req5_everything_is_somewhere(self):
        boxes, rej = pack(10, *[(f"i{n}", n, n % 4 == 0) for n in range(1, 13)])
        self.assertEqual(sorted([x for b in boxes for x in b] + rej), sorted(f"i{n}" for n in range(1, 13)))
        self.assertEqual(rej, ["i11", "i12"])
