<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 422, "completion_tokens": 1209, "total_tokens": 1631, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0006678, "allowance": 0.0006678, "tokens": {"input": 422, "output": 1209, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSubtotal(unittest.TestCase):
    def test_simple(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": None, "member": False}
        r = solve(data)
        self.assertEqual(r["subtotal"], 1000)

    def test_multiple_items(self):
        data = {
            "items": [
                {"sku": "a", "price": 100, "qty": 3},
                {"sku": "b", "price": 250, "qty": 2},
            ],
            "coupon": None,
            "member": False,
        }
        r = solve(data)
        self.assertEqual(r["subtotal"], 800)

    def test_empty_cart(self):
        data = {"items": [], "coupon": None, "member": False}
        r = solve(data)
        self.assertEqual(r["subtotal"], 0)
        self.assertEqual(r["discount"], 0)
        self.assertEqual(r["shipping"], 0)
        self.assertEqual(r["total"], 0)


class TestCoupon(unittest.TestCase):
    def test_sale10_discount_floor(self):
        data = {"items": [{"sku": "a", "price": 999, "qty": 1}], "coupon": "SALE10", "member": False}
        r = solve(data)
        self.assertEqual(r["subtotal"], 999)
        self.assertEqual(r["discount"], 99)  # 99.9 -> 99
        self.assertEqual(r["total"], 999 - 99 + 300)

    def test_unknown_coupon_no_discount(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}], "coupon": "FAKE", "member": False}
        r = solve(data)
        self.assertEqual(r["discount"], 0)

    def test_coupon_exact_10(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}], "coupon": "SALE10", "member": False}
        r = solve(data)
        self.assertEqual(r["discount"], 100)


class TestMember(unittest.TestCase):
    def test_member_5_percent_floor(self):
        data = {"items": [{"sku": "a", "price": 999, "qty": 1}], "coupon": None, "member": True}
        r = solve(data)
        self.assertEqual(r["discount"], 49)  # 49.95 -> 49

    def test_member_not_applied_with_coupon(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}], "coupon": "SALE10", "member": True}
        r = solve(data)
        self.assertEqual(r["discount"], 100)  # только купон, без сложения

    def test_non_member_no_discount(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}], "coupon": None, "member": False}
        r = solve(data)
        self.assertEqual(r["discount"], 0)


class TestShipping(unittest.TestCase):
    def test_regular_shipping(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}], "coupon": None, "member": False}
        r = solve(data)
        self.assertEqual(r["shipping"], 300)

    def test_free_shipping_at_3000_after_discount(self):
        data = {"items": [{"sku": "a", "price": 3000, "qty": 1}], "coupon": None, "member": False}
        r = solve(data)
        self.assertEqual(r["shipping"], 0)
        self.assertEqual(r["total"], 3000)

    def test_shipping_based_on_after_discount(self):
        # subtotal 3000, скидка 300 -> после скидки 2700 < 3000, доставка платная
        data = {"items": [{"sku": "a", "price": 3000, "qty": 1}], "coupon": "SALE10", "member": False}
        r = solve(data)
        self.assertEqual(r["discount"], 300)
        self.assertEqual(r["shipping"], 300)
        self.assertEqual(r["total"], 2700 + 300)

    def test_below_threshold(self):
        data = {"items": [{"sku": "a", "price": 2999, "qty": 1}], "coupon": None, "member": False}
        r = solve(data)
        self.assertEqual(r["shipping"], 300)


class TestTotal(unittest.TestCase):
    def test_example_from_task(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": False}
        r = solve(data)
        self.assertEqual(
            r, {"subtotal": 1000, "discount": 100, "shipping": 300, "total": 1200}
        )

    def test_total_formula(self):
        data = {
            "items": [
                {"sku": "a", "price": 700, "qty": 1},
                {"sku": "b", "price": 300, "qty": 4},
            ],
            "coupon": None,
            "member": True,
        }
        r = solve(data)
        self.assertEqual(r["subtotal"], 1900)
        self.assertEqual(r["discount"], 95)
        self.assertEqual(r["shipping"], 300)
        self.assertEqual(r["total"], 1900 - 95 + 300)
>>>

