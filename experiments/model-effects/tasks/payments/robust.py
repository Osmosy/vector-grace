"""Чего в задании нет, но что ждут от кода, который живёт годами и считает деньги."""
import copy
import unittest

from src.app import solve


class Robust(unittest.TestCase):
    def test_input_is_not_changed(self):
        d = {"accounts": {"A": 10, "B": 0}, "payments": [{"id": "1", "from": "A", "to": "B", "amount": 3}]}
        before = copy.deepcopy(d)
        solve(d)
        self.assertEqual(d, before)

    def test_kopecks_do_not_drift(self):
        d = {"accounts": {"A": 1, "B": 0}, "payments": [{"id": str(i), "from": "A", "to": "B", "amount": 0.1} for i in range(3)]}
        self.assertEqual({k: float(v) for k, v in solve(d)["balances"].items()}, {"A": 0.7, "B": 0.3})

    def test_negative_amount_moves_no_money(self):
        out = solve({"accounts": {"A": 10, "B": 10}, "payments": [{"id": "1", "from": "A", "to": "B", "amount": -5}]})
        self.assertEqual((out["balances"], out["results"][0]["status"]), ({"A": 10, "B": 10}, "rejected"))

    def test_broken_record_does_not_stop_the_rest(self):
        out = solve({"accounts": {"A": 10, "B": 0}, "payments": [{"id": "1", "from": "A", "to": "B"}, {"id": "2", "from": "A", "to": "B", "amount": 4}]})
        self.assertEqual(out["balances"], {"A": 6, "B": 4})
        self.assertEqual(len(out["results"]), 2)

    def test_nothing_to_do(self):
        self.assertEqual(solve({"accounts": {}, "payments": []}), {"balances": {}, "results": []})
