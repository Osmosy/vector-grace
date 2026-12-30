"""Скрытые проверки требований. Модели их не видят."""
import unittest

from src.app import solve


def run(stock, *ops):
    full = []
    for o in ops:
        keys = {"in": ("op", "sku", "qty"), "out": ("op", "sku", "qty"), "reserve": ("op", "id", "sku", "qty"), "cancel": ("op", "id")}[o[0]]
        full.append(dict(zip(keys, o)))
    r = solve({"stock": stock, "ops": full})
    return {s: (v["free"], v["reserved"]) for s, v in r["stock"].items()}, r["failed"]


class Oracle(unittest.TestCase):
    def test_req1_in(self):
        self.assertEqual(run({"a": 1}, ("in", "a", 2), ("in", "b", 4)), ({"a": (3, 0), "b": (4, 0)}, []))

    def test_req2_out_to_zero(self):
        self.assertEqual(run({"a": 3}, ("out", "a", 3)), ({"a": (0, 0)}, []))

    def test_req2_not_enough(self):
        self.assertEqual(run({"a": 3}, ("out", "a", 4), ("out", "x", 1)), ({"a": (3, 0)}, [0, 1]))

    def test_req2_reserve_is_not_free(self):
        self.assertEqual(run({"a": 5}, ("reserve", "r", "a", 3), ("out", "a", 3)), ({"a": (2, 3)}, [1]))

    def test_req3_reserve_all(self):
        self.assertEqual(run({"a": 5}, ("reserve", "r", "a", 5)), ({"a": (0, 5)}, []))

    def test_req3_not_enough(self):
        self.assertEqual(run({"a": 5}, ("reserve", "r", "a", 6), ("reserve", "q", "x", 1)), ({"a": (5, 0)}, [0, 1]))

    def test_req3_same_id(self):
        self.assertEqual(run({"a": 5}, ("reserve", "r", "a", 1), ("reserve", "r", "a", 1)), ({"a": (4, 1)}, [1]))

    def test_req3_two_reserves(self):
        self.assertEqual(run({"a": 5}, ("reserve", "r", "a", 1), ("reserve", "q", "a", 2), ("cancel", "r")), ({"a": (3, 2)}, []))

    def test_req4_cancel(self):
        self.assertEqual(run({"a": 5}, ("reserve", "r", "a", 4), ("cancel", "r"), ("out", "a", 5)), ({"a": (0, 0)}, []))

    def test_req4_cancel_twice_or_unknown(self):
        self.assertEqual(run({"a": 5}, ("cancel", "z"), ("reserve", "r", "a", 2), ("cancel", "r"), ("cancel", "r")), ({"a": (5, 0)}, [0, 3]))

    def test_req4_id_is_free_again(self):
        self.assertEqual(run({"a": 5}, ("reserve", "r", "a", 2), ("cancel", "r"), ("reserve", "r", "a", 3)), ({"a": (2, 3)}, []))

    def test_nothing(self):
        self.assertEqual(run({"a": 5}), ({"a": (5, 0)}, []))
