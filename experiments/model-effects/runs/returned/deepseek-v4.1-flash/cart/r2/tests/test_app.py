import unittest

from src.app import solve


class TestSubtotal(unittest.TestCase):
    def test_basic_example(self):
        data = {"items": [{"sku": "a", "price": 500, "qty": 2}],
                "coupon": "SALE10", "member": False}
        self.assertEqual(
            solve(data),
            {"subtotal": 1000, "discount": 100, "shipping": 300, "total": 1200},
        )

    def test_subtotal_sums_qty(self):
        data = {"items": [{"sku": "a", "price": 100, "qty": 3},
                          {"sku": "b", "price": 250, "qty": 2}],
                "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["subtotal"], 800)

    def test_empty_cart(self):
        data = {"items": [], "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["subtotal"], 0)
        self.assertEqual(res["discount"], 0)
        self.assertEqual(res["shipping"], 0)
        self.assertEqual(res["total"], 0)


class TestCoupon(unittest.TestCase):
    def test_sale10_discount_floor(self):
        data = {"items": [{"sku": "a", "price": 999, "qty": 1}],
                "coupon": "SALE10", "member": False}
        res = solve(data)
        self.assertEqual(res["discount"], 99)  # 99.9 -> 99

    def test_unknown_coupon_no_discount(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}],
                "coupon": "OTHER", "member": False}
        res = solve(data)
        self.assertEqual(res["discount"], 0)

    def test_coupon_not_stacked_with_member(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}],
                "coupon": "SALE10", "member": True}
        res = solve(data)
        self.assertEqual(res["discount"], 100)


class TestMember(unittest.TestCase):
    def test_member_discount_floor(self):
        data = {"items": [{"sku": "a", "price": 101, "qty": 1}],
                "coupon": None, "member": True}
        res = solve(data)
        self.assertEqual(res["discount"], 5)  # 5.05 -> 5

    def test_non_member_no_discount(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}],
                "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["discount"], 0)


class TestShipping(unittest.TestCase):
    def test_shipping_normal(self):
        data = {"items": [{"sku": "a", "price": 1000, "qty": 1}],
                "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["shipping"], 300)

    def test_shipping_free_at_3000_after_discount(self):
        data = {"items": [{"sku": "a", "price": 3000, "qty": 1}],
                "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["shipping"], 0)

    def test_shipping_free_above_3000(self):
        data = {"items": [{"sku": "a", "price": 1500, "qty": 3}],
                "coupon": None, "member": False}
        res = solve(data)
        self.assertEqual(res["shipping"], 0)

    def test_shipping_not_free_if_below_after_discount(self):
        data = {"items": [{"sku": "a", "price": 3000, "qty": 1}],
                "coupon": "SALE10", "member": False}
        res = solve(data)
        self.assertEqual(res["discount"], 300)
        self.assertEqual(res["shipping"], 300)


class TestTotal(unittest.TestCase):
    def test_total_formula(self):
        data = {"items": [{"sku": "a", "price": 700, "qty": 2},
                          {"sku": "b", "price": 200, "qty": 1}],
                "coupon": None, "member": True}
        res = solve(data)
        self.assertEqual(res["subtotal"], 1600)
        self.assertEqual(res["discount"], 80)
        self.assertEqual(res["shipping"], 300)
        self.assertEqual(res["total"], 1820)

    def test_result_values_are_ints(self):
        data = {"items": [{"sku": "a", "price": 333, "qty": 1}],
                "coupon": "SALE10", "member": True}
        res = solve(data)
        for key in ("subtotal", "discount", "shipping", "total"):
            self.assertIsInstance(res[key], int)
        self.assertEqual(res["total"], res["subtotal"] - res["discount"] + res["shipping"])
