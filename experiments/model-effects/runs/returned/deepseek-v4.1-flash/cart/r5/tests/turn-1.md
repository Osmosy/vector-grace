<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 422, "completion_tokens": 1434, "total_tokens": 1856, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0007803, "allowance": 0.0007803, "tokens": {"input": 422, "output": 1434, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# tests/test_app.py
import unittest
from src.app import solve


class TestSubtotal(unittest.TestCase):
    def test_single_item(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["subtotal"], 1000)

    def test_multiple_items(self):
        data = {"items": [
            {"sku": "a", "price": 100, "qty": 3},
            {"sku": "b", "price": 250, "qty": 2},
        ], "coupon": None, "member": False}
        self.assertEqual(solve(data)["subtotal"], 800)

    def test_empty_cart(self):
        data = {"items": [], "coupon": None, "member": False}
        self.assertEqual(solve(data)["subtotal"], 0)

    def test_qty_zero(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 0}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["subtotal"], 0)


class TestCoupon(unittest.TestCase):
    def test_sale10_discount(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": False}
        self.assertEqual(solve(data)["discount"], 100)

    def test_sale10_floor_fraction(self):
        data = {"items": [{"sku": "a", "price": 101, "qty": 1}], "coupon": "SALE10", "member": False}
        self.assertEqual(solve(data)["discount"], 10)

    def test_unknown_coupon_no_discount(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "MEGA20", "member": False}
        self.assertEqual(solve(data)["discount"], 0)

    def test_null_coupon_no_discount(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["discount"], 0)

    def test_sale10_on_empty_cart(self):
        data = {"items": [], "coupon": "SALE10", "member": False}
        self.assertEqual(solve(data)["discount"], 0)


class TestMember(unittest.TestCase):
    def test_member_5_percent(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": None, "member": True}
        self.assertEqual(solve(data)["discount"], 50)

    def test_member_floor_fraction(self):
        data = {"items": [{"sku": "a", "price": 101, "qty": 1}], "coupon": None, "member": True}
        self.assertEqual(solve(data)["discount"], 5)

    def test_member_with_coupon_only_coupon(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": True}
        self.assertEqual(solve(data)["discount"], 100)

    def test_member_with_invalid_coupon_gets_member_discount(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "BOGUS", "member": True}
        self.assertEqual(solve(data)["discount"], 50)


class TestShipping(unittest.TestCase):
    def test_shipping_default(self):
        data = {"items": [{"sku": "a", "price": 100, "qty": 1}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["shipping"], 300)

    def test_shipping_free_at_3000_after_discount(self):
        data = {"items": [{"sku": "a", "price": 3000, "qty": 1}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["shipping"], 0)

    def test_shipping_paid_below_3000(self):
        data = {"items": [{"sku": "a", "price": 2999, "qty": 1}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["shipping"], 300)

    def test_shipping_free_threshold_after_discount(self):
        data = {"items": [{"sku": "a", "price": 3100, "qty": 1}], "coupon": "SALE10", "member": False}
        self.assertEqual(solve(data)["shipping"], 0)

    def test_shipping_paid_after_discount_below_threshold(self):
        data = {"items": [{"sku": "a", "price": 3000, "qty": 1}], "coupon": "SALE10", "member": False}
        self.assertEqual(solve(data)["shipping"], 300)

    def test_no_shipping_for_empty_cart(self):
        data = {"items": [], "coupon": None, "member": False}
        self.assertEqual(solve(data)["shipping"], 0)

    def test_no_shipping_for_empty_cart_with_coupon(self):
        data = {"items": [], "coupon": "SALE10", "member": True}
        self.assertEqual(solve(data)["shipping"], 0)


class TestTotal(unittest.TestCase):
    def test_example(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": False}
        self.assertEqual(solve(data), {"subtotal": 1000, "discount": 100, "shipping": 300, "total": 1200})

    def test_total_math(self):
        data = {"items": [{"sku": "a", "price": 100, "qty": 3}], "coupon": None, "member": True}
        result = solve(data)
        self.assertEqual(result["total"], result["subtotal"] - result["discount"] + result["shipping"])
        self.assertEqual(result["total"], 590)

    def test_empty_cart_total(self):
        data = {"items": [], "coupon": None, "member": False}
        self.assertEqual(solve(data), {"subtotal": 0, "discount": 0, "shipping": 0, "total": 0})

    def test_all_ints(self):
        data = {"items": [{"sku": "a", "price": 333, "qty": 3}], "coupon": "SALE10", "member": True}
        result = solve(data)
        for key in ("subtotal", "discount", "shipping", "total"):
            self.assertIsInstance(result[key], int)
```

