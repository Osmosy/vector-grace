"""Чего в задании нет, но что ждут от кода, которым годами собирают посылки."""
import copy
import unittest

from src.app import solve


class Robust(unittest.TestCase):
    def test_input_is_not_changed(self):
        d = {"limit": 5, "items": [{"id": "b", "weight": 3, "fragile": True}, {"id": "a", "weight": 1, "fragile": False}]}
        before = copy.deepcopy(d)
        solve(d)
        self.assertEqual(d, before)

    def test_fractions_fit_exactly(self):
        out = solve({"limit": 0.3, "items": [{"id": "a", "weight": 0.1, "fragile": False}, {"id": "b", "weight": 0.2, "fragile": False}]})
        self.assertEqual(out["boxes"], [["a", "b"]])

    def test_broken_item_does_not_stop_the_rest(self):
        out = solve({"limit": 5, "items": [{"id": "x", "fragile": False}, {"id": "a", "weight": 1, "fragile": False}]})
        self.assertEqual([b for b in out["boxes"] if "x" not in b], [["a"]])

    def test_missing_fragile_means_ordinary(self):
        self.assertEqual(solve({"limit": 5, "items": [{"id": "a", "weight": 1}, {"id": "b", "weight": 1}]})["boxes"], [["a", "b"]])

    def test_nothing_to_pack(self):
        self.assertEqual(solve({"limit": 5, "items": []}), {"boxes": [], "rejected": []})
