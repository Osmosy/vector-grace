<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 496, "completion_tokens": 2907, "total_tokens": 3403, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 1681, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0018186, "allowance": 0.00109116, "tokens": {"input": 496, "output": 2907, "reasoning": 1681, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_subtotal_multiplies_price_by_qty(self):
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
            "items": [{"sku": "a", "price": 333, "qty": 3}],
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

    def test_unknown_coupon_gives_no_discount(self):
        data = {
            "items": [{"sku": "a", "price": 500, "qty": 1}],
            "coupon": "OTHER",
            "member": False,
        }

        self.assertEqual(
            solve(data),
            {
                "subtotal": 500,
                "discount": 0,
                "shipping": 300,
                "total": 800,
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
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "UNKNOWN",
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
            "items": [{"sku": "a", "price": 500, "qty": 2}],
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

    def test_shipping_is_free_at_3000_without_discount(self):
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

    def test_shipping_threshold_is_checked_after_discount(self):
        data = {
            "items": [{"sku": "a", "price": 3300, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }

        self.assertEqual(
            solve(data),
            {
                "subtotal": 3300,
                "discount": 330,
                "shipping": 300,
                "total": 3270,
            },
        )

    def test_free_shipping_at_exact_threshold_after_discount(self):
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
>>>

