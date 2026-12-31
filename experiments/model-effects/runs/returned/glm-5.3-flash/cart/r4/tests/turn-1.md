<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 496, "completion_tokens": 3797, "total_tokens": 4293, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2578}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0023526, "allowance": 0.00141156, "tokens": {"input": 496, "output": 3797, "reasoning": 2578, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_subtotal_counts_price_and_quantity(self):
        data = {
            "items": [
                {"sku": "a", "price": 500, "qty": 2},
                {"sku": "b", "price": 125, "qty": 3},
            ],
            "coupon": None,
            "member": False,
        }

        self.assertEqual(
            solve(data),
            {
                "subtotal": 1375,
                "discount": 0,
                "shipping": 300,
                "total": 1675,
            },
        )

    def test_sale10_discount_rounds_down(self):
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

    def test_sale10_does_not_stack_with_member_discount(self):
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

    def test_unknown_coupon_gives_no_discount(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "SALE5",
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

    def test_member_discount_without_coupon_rounds_down(self):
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

    def test_member_gets_discount_when_coupon_is_not_active(self):
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": "UNKNOWN",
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

    def test_free_shipping_at_exactly_3000_after_discount(self):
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

    def test_shipping_is_charged_below_3000(self):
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

    def test_shipping_threshold_uses_amount_after_discount(self):
        data = {
            "items": [{"sku": "a", "price": 3000, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }

        self.assertEqual(
            solve(data),
            {
                "subtotal": 3000,
                "discount": 300,
                "shipping": 300,
                "total": 3000,
            },
        )

    def test_empty_cart_has_no_shipping(self):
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

    def test_output_values_are_integers(self):
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": "SALE10",
            "member": True,
        }

        result = solve(data)

        for key in ("subtotal", "discount", "shipping", "total"):
            self.assertIs(type(result[key]), int)


if __name__ == "__main__":
    unittest.main()
>>>

