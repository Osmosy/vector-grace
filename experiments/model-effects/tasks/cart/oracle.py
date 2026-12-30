"""Скрытые проверки требований. Модели их не видят."""
import unittest

from src.app import solve


def cart(*items, coupon=None, member=False):
    r = solve({"items": [{"sku": f"s{n}", "price": p, "qty": q} for n, (p, q) in enumerate(items)], "coupon": coupon, "member": member})
    return r["subtotal"], r["discount"], r["shipping"], r["total"]


class Oracle(unittest.TestCase):
    def test_req1_quantity(self):
        self.assertEqual(cart((500, 2), (30, 3)), (1090, 0, 300, 1390))

    def test_req2_coupon_rounds_down(self):
        self.assertEqual(cart((999, 1), coupon="SALE10"), (999, 99, 300, 1200))

    def test_req2_unknown_coupon(self):
        self.assertEqual(cart((1000, 1), coupon="SALE99"), (1000, 0, 300, 1300))

    def test_req3_member_rounds_down(self):
        self.assertEqual(cart((999, 1), member=True), (999, 49, 300, 1250))

    def test_req3_coupon_wins(self):
        self.assertEqual(cart((1000, 1), coupon="SALE10", member=True), (1000, 100, 300, 1200))

    def test_req3_unknown_coupon_keeps_the_club(self):
        self.assertEqual(cart((1000, 1), coupon="X", member=True), (1000, 50, 300, 1250))

    def test_req4_exactly_free(self):
        self.assertEqual(cart((3000, 1)), (3000, 0, 0, 3000))

    def test_req4_just_below(self):
        self.assertEqual(cart((2999, 1)), (2999, 0, 300, 3299))

    def test_req4_counts_after_discount(self):
        self.assertEqual(cart((3100, 1), coupon="SALE10"), (3100, 310, 300, 3090))

    def test_req4_empty(self):
        self.assertEqual(cart(), (0, 0, 0, 0))

    def test_req5_big(self):
        self.assertEqual(cart((4000, 2), member=True), (8000, 400, 0, 7600))
