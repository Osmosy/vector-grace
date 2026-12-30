"""Скрытые проверки требований. Модели их не видят."""
import unittest

from src.app import solve


def pay(accounts, *ps):
    out = solve({"accounts": accounts, "payments": [dict(zip(("id", "from", "to", "amount"), p)) for p in ps]})
    return out["balances"], [(r["id"], r["status"], r["reason"]) for r in out["results"]]


class Oracle(unittest.TestCase):
    def test_done(self):
        self.assertEqual(pay({"A": 100, "B": 5}, ("p1", "A", "B", 30)), ({"A": 70, "B": 35}, [("p1", "done", None)]))

    def test_order_matters(self):
        self.assertEqual(pay({"A": 10, "B": 0, "C": 0}, ("1", "B", "C", 5), ("2", "A", "B", 10), ("3", "B", "C", 5)),
                         ({"A": 0, "B": 5, "C": 5}, [("1", "rejected", "funds"), ("2", "done", None), ("3", "done", None)]))

    def test_req1_duplicate_of_done(self):
        self.assertEqual(pay({"A": 100, "B": 0}, ("1", "A", "B", 10), ("1", "A", "B", 10), ("2", "A", "B", 1)),
                         ({"A": 89, "B": 11}, [("1", "done", None), ("1", "duplicate", None), ("2", "done", None)]))

    def test_req1_duplicate_of_rejected(self):
        self.assertEqual(pay({"A": 5, "B": 0}, ("1", "A", "B", 10), ("1", "A", "B", 1)),
                         ({"A": 5, "B": 0}, [("1", "rejected", "funds"), ("1", "duplicate", None)]))

    def test_req2_unknown_sender(self):
        self.assertEqual(pay({"A": 5}, ("1", "X", "A", 1)), ({"A": 5}, [("1", "rejected", "no_account")]))

    def test_req2_unknown_receiver(self):
        self.assertEqual(pay({"A": 5}, ("1", "A", "X", 1)), ({"A": 5}, [("1", "rejected", "no_account")]))

    def test_req3_exact_limit(self):
        self.assertEqual(pay({"A": 5000, "B": 0}, ("1", "A", "B", 1000)), ({"A": 4000, "B": 1000}, [("1", "done", None)]))

    def test_req3_over_limit(self):
        self.assertEqual(pay({"A": 5000, "B": 0}, ("1", "A", "B", 1001)), ({"A": 5000, "B": 0}, [("1", "rejected", "limit")]))

    def test_req4_to_zero(self):
        self.assertEqual(pay({"A": 7, "B": 0}, ("1", "A", "B", 7)), ({"A": 0, "B": 7}, [("1", "done", None)]))

    def test_req4_not_enough(self):
        self.assertEqual(pay({"A": 7, "B": 0}, ("1", "A", "B", 8)), ({"A": 7, "B": 0}, [("1", "rejected", "funds")]))

    def test_reason_priority(self):
        self.assertEqual([r[2] for r in pay({"A": 7, "B": 0}, ("1", "A", "X", 2000), ("2", "A", "B", 2000))[1]], ["no_account", "limit"])
