import unittest

from src.app import solve


class TestSubtotal(unittest.TestCase):
    def test_single_item(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["subtotal"], 1000)

    def test_multiple_items(self):
        data = {
            "items": [
                {"sku": "a", "price": 100, "qty": 3},
                {"sku": "b", "price": 250, "qty": 1},
            ],
            "coupon": None,
            "member": False,
        }
        self.assertEqual(solve(data)["subtotal"], 550)

    def test_empty_cart(self):
        data = {"items": [], "coupon": None, "member": False}
        result = solve(data)
        self.assertEqual(result["subtotal"], 0)
        self.assertEqual(result["discount"], 0)
        self.assertEqual(result["shipping"], 0)
        self.assertEqual(result["total"], 0)


class TestCoupon(unittest.TestCase):
    def test_sale10_discount_floor(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": False}
        result = solve(data)
        self.assertEqual(result["subtotal"], 1000)
        self.assertEqual(result["discount"], 100)
        self.assertEqual(result["total"], 1200)

    def test_sale10_fraction_discarded(self):
        data = {"items": [{"sku": "a", "price": 999, "qty": 1}], "coupon": "SALE10", "member": False}
        result = solve(data)
        self.assertEqual(result["discount"], 99)  # 99.9 -> 99

    def test_unknown_coupon_no_discount(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "MYSTERY", "member": False}
        self.assertEqual(solve(data)["discount"], 0)

    def test_coupon_takes_precedence_over_member(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}], "coupon": "SALE10", "member": True}
        result = solve(data)
        self.assertEqual(result["discount"], 100)  # not 50, not 150


class TestMember(unittest.TestCase):
    def test_member_discount_floor(self):
        data = {"items": [{"sku": "a", "price": 333, "qty": 1}], "coupon": None, "member": True}
        self.assertEqual(solve(data)["discount"], 16)  # 16.65 -> 16

    def test_non_member_no_discount(self):
        data = {"items": [{"sku": "a", "price": 333, "qty": 1}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["discount"], 0)

    def test_member_with_unknown_coupon_no_discount(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}], "coupon": "BOGUS", "member": True}
        self.assertEqual(solve(data)["discount"], 50)


class TestShipping(unittest.TestCase):
    def test_shipping_below_threshold(self):
        data = {"items": [{"sku": "a", "price": 2999, "qty": 1}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["shipping"], 300)

    def test_free_shipping_at_threshold(self):
        data = {"items": [{"sku": "a", "price": 3000, "qty": 1}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["shipping"], 0)

    def test_free_shipping_above_threshold(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 4}], "coupon": None, "member": False}
        self.assertEqual(solve(data)["shipping"], 0)

    def test_shipping_based_on_after_discount(self):
        data = {"items": [{"sku": "a", "price": 3050, "qty": 1}], "coupon": "SALE10", "member": False}
        # 3050 * 0.9 = 2745 < 3000 -> shipping 300
        self.assertEqual(solve(data)["shipping"], 300)


class TestTotal(unittest.TestCase):
    def test_total_formula(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}], "coupon": "SALE10", "member": False}
        result = solve(data)
        self.assertEqual(result["total"], result["subtotal"] - result["discount"] + result["shipping"])

    def test_member_total(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}], "coupon": None, "member": True}
        result = solve(data)
        self.assertEqual(result["total"], 1000 - 50 + 300)

    def test_all_integers(self):
        data = {"items": [{"sku": "a", "price": 333, "qty": 3}], "coupon": "SALE10", "member": True}
        result = solve(data)
        for key in ("subtotal", "discount", "shipping", "total"):
            self.assertIsInstance(result[key], int)
