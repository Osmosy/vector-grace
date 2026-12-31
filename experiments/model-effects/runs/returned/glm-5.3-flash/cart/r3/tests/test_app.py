import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_subtotal_sums_prices_times_quantity(self):
        data = {
            "items": [
                {"sku": "a", "price": 500, "qty": 2},
                {"sku": "b", "price": 250, "qty": 3},
            ],
            "coupon": None,
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 1750, "discount": 0, "shipping": 300, "total": 2050},
        )

    def test_sale10_discount_truncates_fractional_rubles(self):
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 999, "discount": 99, "shipping": 300, "total": 1200},
        )

    def test_other_coupon_gives_no_discount(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "SPRING20",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 1000, "discount": 0, "shipping": 300, "total": 1300},
        )

    def test_member_discount_without_coupon_truncates_fractional_rubles(self):
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": None,
            "member": True,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 999, "discount": 49, "shipping": 300, "total": 1250},
        )

    def test_member_discount_does_not_stack_with_sale10(self):
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": "SALE10",
            "member": True,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 999, "discount": 99, "shipping": 300, "total": 1200},
        )

    def test_invalid_coupon_does_not_block_member_discount(self):
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": "SALE20",
            "member": True,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 999, "discount": 49, "shipping": 300, "total": 1250},
        )

    def test_free_shipping_at_exactly_3000_without_discount(self):
        data = {
            "items": [{"sku": "a", "price": 3000, "qty": 1}],
            "coupon": None,
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 3000, "discount": 0, "shipping": 0, "total": 3000},
        )

    def test_shipping_charged_below_3000(self):
        data = {
            "items": [{"sku": "a", "price": 2999, "qty": 1}],
            "coupon": None,
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 2999, "discount": 0, "shipping": 300, "total": 3299},
        )

    def test_free_shipping_uses_amount_after_coupon_discount(self):
        data = {
            "items": [{"sku": "a", "price": 3333, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 3333, "discount": 333, "shipping": 0, "total": 3000},
        )

    def test_shipping_charged_when_amount_after_coupon_is_2999(self):
        data = {
            "items": [{"sku": "a", "price": 3332, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 3332, "discount": 333, "shipping": 300, "total": 3299},
        )

    def test_free_shipping_uses_amount_after_member_discount(self):
        data = {
            "items": [{"sku": "a", "price": 3100, "qty": 1}],
            "coupon": None,
            "member": True,
        }
        self.assertEqual(
            solve(data),
            {"subtotal": 3100, "discount": 155, "shipping": 300, "total": 3245},
        )

    def test_empty_cart_has_no_shipping(self):
        data = {"items": [], "coupon": None, "member": False}
        self.assertEqual(
            solve(data),
            {"subtotal": 0, "discount": 0, "shipping": 0, "total": 0},
        )
