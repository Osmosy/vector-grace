<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 422, "completion_tokens": 1127, "total_tokens": 1549, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0006268, "allowance": 0.0006268, "tokens": {"input": 422, "output": 1127, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSubtotal(unittest.TestCase):
    def test_single_item(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["subtotal"], 1000)

    def test_multiple_items(self):
        data = {
            "items": [
                {"sku": "a", "price": 100, "qty": 1},
                {"sku": "b", "price": 250, "qty": 3},
            ],
            "coupon": None,
            "member": False,
        }
        res = solve(data)
        self.assertEqual(res["subtotal"], 850)

    def test_empty_cart(self):
        data = {"items": [], "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["subtotal"], 0)


class TestCoupon(unittest.TestCase):
    def test_sale10_discount_floor(self):
        # 10% от 999 = 99.9 -> 99
        data = {
            "items": [{"sku": "a", "price": 999, "qty": 1}],
            "coupon": "SALE10",
            "member": False,
        }
        res = solve(data)
        self.assertEqual(res["discount"], 99)
        self.assertEqual(res["total"], 999 - 99 + 300)

    def test_unknown_coupon_no_discount(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "HACK",
            "member": False,
        }
        res = solve(data)
        self.assertEqual(res["discount"], 0)

    def test_coupon_exact_ten_percent(self):
        data = {
            "items": [{"sku": "a", "price": 500, "qty": 2}],
            "coupon": "SALE10",
            "member": False,
        }
        res = solve(data)
        self.assertEqual(res["discount"], 100)


class TestMembership(unittest.TestCase):
    def test_member_discount_floor(self):
        # 5% от 777 = 38.85 -> 38
        data = {
            "items": [{"sku": "a", "price": 777, "qty": 1}],
            "coupon": None,
            "member": True,
        }
        res = solve(data)
        self.assertEqual(res["discount"], 38)

    def test_member_with_coupon_only_coupon(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": "SALE10",
            "member": True,
        }
        res = solve(data)
        self.assertEqual(res["discount"], 100)

    def test_non_member_no_discount(self):
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 1}],
            "coupon": None,
            "member": False,
        }
        res = solve(data)
        self.assertEqual(res["discount"], 0)


class TestShipping(unittest.TestCase):
    def test_shipping_normal(self):
        data = {"items": [{"sku": "a", "price": 100, "qty": 1}], "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["shipping"], 300)

    def test_free_shipping_at_3000_after_discount(self):
        # subtotal 3000, без скидки -> after discount 3000 -> shipping 0
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 3}],
            "coupon": None,
            "member": False,
        }
        res = solve(data)
        self.assertEqual(res["shipping"], 0)
        self.assertEqual(res["total"], 3000)

    def test_shipping_when_below_3000_after_discount(self):
        # subtotal 3000, скидка 300 -> 2700 -> shipping 300
        data = {
            "items": [{"sku": "a", "price": 1000, "qty": 3}],
            "coupon": "SALE10",
            "member": False,
        }
        res = solve(data)
        self.assertEqual(res["shipping"], 300)
        self.assertEqual(res["total"], 3000 - 300 + 300)

    def test_empty_cart_no_shipping(self):
        data = {"items": [], "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["shipping"], 0)
        self.assertEqual(res["total"], 0)


class TestTotal(unittest.TestCase):
    def test_total_formula(self):
        data = {
            "items": [{"sku": "a", "price": 500, "qty": 2}],
            "coupon": "SALE10",
            "member": False,
        }
        res = solve(data)
        self.assertEqual(res["total"], 1000 - 100 + 300)
        self.assertEqual(res["subtotal"], 1000)
        self.assertEqual(res["discount"], 100)
        self.assertEqual(res["shipping"], 300)


if __name__ == "__main__":
    unittest.main()
>>>
