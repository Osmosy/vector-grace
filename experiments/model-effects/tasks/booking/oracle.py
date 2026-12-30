"""Скрытые проверки требований. Модели их не видят."""
import unittest

from src.app import solve

ROOMS = [{"id": "big", "seats": 10}, {"id": "s1", "seats": 4}, {"id": "s2", "seats": 4}]


def book(rooms, *rs):
    out = solve({"rooms": rooms, "requests": [dict(zip(("id", "start", "end", "people"), r)) for r in rs]})
    return [(b["id"], b["room"], b["reason"]) for b in out["bookings"]]


class Oracle(unittest.TestCase):
    def test_req1_end_before_start(self):
        self.assertEqual(book(ROOMS, ("a", 11, 9, 2)), [("a", None, "bad_time")])

    def test_req1_zero_length(self):
        self.assertEqual(book(ROOMS, ("a", 9, 9, 2)), [("a", None, "bad_time")])

    def test_req2_too_big(self):
        self.assertEqual(book(ROOMS, ("a", 9, 10, 11), ("b", 9, 10, 10)), [("a", None, "too_big"), ("b", "big", None)])

    def test_req3_overlap_goes_elsewhere(self):
        self.assertEqual([b[1] for b in book(ROOMS, ("a", 9, 12, 2), ("b", 11, 13, 2), ("c", 11, 12, 2))], ["s1", "s2", "big"])

    def test_req3_back_to_back(self):
        one = [{"id": "r", "seats": 2}]
        self.assertEqual(book(one, ("a", 9, 11, 2), ("b", 11, 12, 2), ("c", 8, 9, 2)), [("a", "r", None), ("b", "r", None), ("c", "r", None)])

    def test_req3_inside_and_around(self):
        one = [{"id": "r", "seats": 2}]
        self.assertEqual([b[2] for b in book(one, ("a", 9, 12, 1), ("b", 10, 11, 1), ("c", 8, 13, 1), ("d", 9, 12, 1))], [None] + ["no_room"] * 3)

    def test_req4_smallest_then_first(self):
        self.assertEqual(book(ROOMS, ("a", 9, 10, 4), ("b", 9, 10, 5)), [("a", "s1", None), ("b", "big", None)])

    def test_req5_all_busy(self):
        self.assertEqual(book(ROOMS, ("a", 9, 10, 8), ("b", 9, 10, 8)), [("a", "big", None), ("b", None, "no_room")])

    def test_rejected_takes_no_room(self):
        self.assertEqual(book([{"id": "r", "seats": 2}], ("a", 9, 10, 9), ("b", 10, 9, 1), ("c", 9, 10, 1))[2], ("c", "r", None))

    def test_reason_priority(self):
        self.assertEqual(book(ROOMS, ("a", 9, 9, 99))[0][2], "bad_time")
