<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 496, "completion_tokens": 2901, "total_tokens": 3397, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1637}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00363, "allowance": 0.002178, "tokens": {"input": 496, "output": 2901, "reasoning": 1637, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_subtotal_uses_price_and_quantity_for_all_items(self):
        data = {
            "items": [
                {"sku": "a", "price": 500, "qty": 2},
                {"sku": "b", "price": 150, "qty": 3},
            ],
            "coupon": None,
            "member": False,
        }

        self.assertEqual(
            solve(data),
            {
                "subtotal": 1450,
                "discount": 0,
                "shipping": 300,
                "total": 1750,
            },
        )

    def test_sale10_discount_rounds_down_to_whole_rubles(self):
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }

        self.assertEqual(
            solve(data),
            {
                "subtotal": 999,
                "discount": 99,
                "shipping": 300,
                "total": 1200,
            },
        )

    def test_other_coupon_gives_no_discount(self):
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

    def test_member_without_coupon_gets_5_percent_rounded_down(self):
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": None,
            "member": True,
        }

        self.assertEqual(
            solve(data),
            {
                "subtotal": 999,
                "discount": 49,
                "shipping": 300,
                "total": 1250,
            },
        )

    def test_member_with_inactive_coupon_gets_member_discount(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "OTHER",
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

    def test_shipping_is_free_when_amount_after_discount_is_exactly_3000(self):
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

    def test_shipping_is_charged_when_amount_after_discount_is_below_3000(self):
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

    def test_shipping_is_free_for_undiscounted_subtotal_of_3000(self):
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

    def test_empty_cart_has_no_shipping(self):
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

    def test_total_is_subtotal_minus_discount_plus_shipping(self):
        data = {
            "items": [{"sku": "a", "price": 400, "qty": 1}],
            "coupon": "SALE10",
            "member": True,
        }

        self.assertEqual(
            solve(data),
            {
                "subtotal": 400,
                "discount": 40,
                "shipping": 300,
                "total": 660,
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
