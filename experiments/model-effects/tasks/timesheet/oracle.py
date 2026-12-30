"""Скрытые проверки требований. Модели их не видят."""
import unittest

from src.app import solve


def sheet(*rs, norm=8):
    r = solve({"norm": norm, "records": [dict(zip(("who", "day", "from", "to"), x)) for x in rs]})
    return {w: (p["hours"], p["overtime"], p["days"]) for w, p in r["people"].items()}, r["bad"]


class Oracle(unittest.TestCase):
    def test_req1_bad_records(self):
        self.assertEqual(sheet(("a", 1, 10, 9), ("a", 1, 9, 11), ("a", 2, 9, 9)), ({"a": (2, 0, 1)}, [0, 2]))

    def test_req2_hours_of_everyone(self):
        self.assertEqual(sheet(("a", 1, 9, 12), ("b", 1, 9, 10), ("a", 2, 9, 13)), ({"a": (7, 0, 2), "b": (1, 0, 1)}, []))

    def test_req3_exactly_norm(self):
        self.assertEqual(sheet(("a", 1, 9, 17)), ({"a": (8, 0, 1)}, []))

    def test_req3_over_norm(self):
        self.assertEqual(sheet(("a", 1, 9, 19)), ({"a": (10, 2, 1)}, []))

    def test_req3_records_of_one_day_add_up(self):
        self.assertEqual(sheet(("a", 1, 8, 13), ("a", 1, 14, 19)), ({"a": (10, 2, 1)}, []))

    def test_req3_short_day_does_not_compensate(self):
        self.assertEqual(sheet(("a", 1, 9, 19), ("a", 2, 9, 10)), ({"a": (11, 2, 2)}, []))

    def test_req3_own_norm(self):
        self.assertEqual(sheet(("a", 1, 9, 14), norm=4), ({"a": (5, 1, 1)}, []))

    def test_req4_days(self):
        self.assertEqual(sheet(("a", 1, 9, 10), ("a", 1, 11, 12), ("a", 5, 9, 10)), ({"a": (3, 0, 2)}, []))

    def test_req5_only_bad(self):
        self.assertEqual(sheet(("a", 1, 9, 8), ("b", 1, 8, 9)), ({"b": (1, 0, 1)}, [0]))

    def test_empty(self):
        self.assertEqual(sheet(), ({}, []))
