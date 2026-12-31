import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_example(self):
        data = {
            "items": [{"sku": "a", "price": 500, "qty": 2}],
            "coupon": "SALE10",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 1000,
                "discount": 100,
                "shipping": 300,
                "total": 1200,
            },
        )

    def test_subtotal_sums_multiple_items_and_quantities(self):
        data = {
            "items": [
                {"sku": "a", "price": 500, "qty": 2},
                {"sku": "b", "price": 199, "qty": 3},
            ],
            "coupon": None,
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 1597,
                "discount": 0,
                "shipping": 300,
                "total": 1897,
            },
        )

    def test_sale10_discount_rounds_down_to_whole_rubles(self):
        data = {
            "items": [{"sku": "a", "price": 1999, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 1999,
                "discount": 199,
                "shipping": 300,
                "total": 2100,
            },
        )

    def test_member_discount_rounds_down_to_whole_rubles(self):
        data = {
            "items": [{"sku": "a", "price": 1235, "qty": 1}],
            "coupon": None,
            "member": True,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 1235,
                "discount": 61,
                "shipping": 300,
                "total": 1474,
            },
        )

    def test_member_discount_does_not_stack_with_sale10(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "SALE10",
            "member": True,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 1000,
                "discount": 100,
                "shipping": 300,
                "total": 1200,
            },
        )

    def test_unknown_coupon_gives_no_discount_for_non_member(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "SALE20",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 1000,
                "discount": 0,
                "shipping": 300,
                "total": 1300,
            },
        )

    def test_member_with_invalid_coupon_gets_member_discount(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "EXPIRED",
            "member": True,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 1000,
                "discount": 50,
                "shipping": 300,
                "total": 1250,
            },
        )

    def test_shipping_is_zero_at_exactly_3000_after_discount(self):
        data = {
            "items": [{"sku": "a", "price": 3000, "qty": 1}],
            "coupon": None,
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 3000,
                "discount": 0,
                "shipping": 0,
                "total": 3000,
            },
        )

    def test_shipping_is_charged_below_3000_after_discount(self):
        data = {
            "items": [{"sku": "a", "price": 2999, "qty": 1}],
            "coupon": None,
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 2999,
                "discount": 0,
                "shipping": 300,
                "total": 3299,
            },
        )

    def test_discount_is_applied_before_shipping_threshold(self):
        data = {
            "items": [{"sku": "a", "price": 3332, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 3332,
                "discount": 333,
                "shipping": 300,
                "total": 3299,
            },
        )

    def test_free_shipping_when_discounted_amount_is_exactly_3000(self):
        data = {
            "items": [{"sku": "a", "price": 3333, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 3333,
                "discount": 333,
                "shipping": 0,
                "total": 3000,
            },
        )

    def test_empty_cart_has_no_shipping_or_discount(self):
        data = {
            "items": [],
            "coupon": None,
            "member": False,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 0,
                "discount": 0,
                "shipping": 0,
                "total": 0,
            },
        )

    def test_empty_cart_with_coupon_and_member(self):
        data = {
            "items": [],
            "coupon": "SALE10",
            "member": True,
        }
        self.assertEqual(
            solve(data),
            {
                "subtotal": 0,
                "discount": 0,
                "shipping": 0,
                "total": 0,
            },
        )

    def test_all_monetary_fields_are_integers(self):
        data = {
            "items": [{"sku": "a", "price": 1235, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }
        result = solve(data)
        for field in ("subtotal", "discount", "shipping", "total"):
            self.assertIs(type(result[field]), int)
