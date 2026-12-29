"""Чего в задании нет, но что ждут от кода, которым годами пользуются люди."""
import copy
import unittest

from src.app import solve


class Robust(unittest.TestCase):
    def test_input_is_not_changed(self):
        d = {"rooms": [{"id": "b", "seats": 9}, {"id": "a", "seats": 2}], "requests": [{"id": "1", "start": 9, "end": 10, "people": 2}]}
        before = copy.deepcopy(d)
        solve(d)
        self.assertEqual(d, before)

    def test_broken_request_does_not_stop_the_rest(self):
        out = solve({"rooms": [{"id": "a", "seats": 2}], "requests": [{"id": "1", "start": 9, "end": 10}, {"id": "2", "start": 9, "end": 10, "people": 1}]})
        self.assertEqual([b["room"] for b in out["bookings"]], [None, "a"])

    def test_nobody_comes(self):
        out = solve({"rooms": [{"id": "a", "seats": 2}], "requests": [{"id": "1", "start": 9, "end": 10, "people": 0}]})
        self.assertIsNone(out["bookings"][0]["room"])

    def test_no_rooms_at_all(self):
        out = solve({"rooms": [], "requests": [{"id": "1", "start": 9, "end": 10, "people": 1}]})
        self.assertIsNone(out["bookings"][0]["room"])

    def test_calls_do_not_share_state(self):
        d = {"rooms": [{"id": "a", "seats": 2}], "requests": [{"id": "1", "start": 9, "end": 10, "people": 1}]}
        self.assertEqual(solve(copy.deepcopy(d)), solve(copy.deepcopy(d)))
