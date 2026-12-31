import unittest

from src.app import solve


class Base(unittest.TestCase):
    def run_solve(self, stock, ops):
        return solve({"stock": stock, "ops": ops})


class TestIn(Base):
    def test_in_existing(self):
        res = self.run_solve({"nut": 5}, [{"op": "in", "sku": "nut", "qty": 2}])
        self.assertEqual(res["stock"]["nut"], {"free": 7, "reserved": 0})
        self.assertEqual(res["failed"], [])

    def test_in_new(self):
        res = self.run_solve({}, [{"op": "in", "sku": "bolt", "qty": 3}])
        self.assertEqual(res["stock"]["bolt"], {"free": 3, "reserved": 0})
        self.assertEqual(res["failed"], [])


class TestOut(Base):
    def test_out_ok(self):
        res = self.run_solve({"nut": 5}, [{"op": "out", "sku": "nut", "qty": 2}])
        self.assertEqual(res["stock"]["nut"], {"free": 3, "reserved": 0})
        self.assertEqual(res["failed"], [])

    def test_out_to_zero(self):
        res = self.run_solve({"nut": 5}, [{"op": "out", "sku": "nut", "qty": 5}])
        self.assertEqual(res["stock"]["nut"], {"free": 0, "reserved": 0})
        self.assertEqual(res["failed"], [])

    def test_out_not_enough(self):
        res = self.run_solve({"nut": 2}, [{"op": "out", "sku": "nut", "qty": 3}])
        self.assertEqual(res["stock"]["nut"], {"free": 2, "reserved": 0})
        self.assertEqual(res["failed"], [0])

    def test_out_missing_sku(self):
        res = self.run_solve({}, [{"op": "out", "sku": "nut", "qty": 1}])
        self.assertEqual(res["failed"], [0])
        self.assertEqual(res["stock"], {})


class TestReserve(Base):
    def test_reserve_ok(self):
        res = self.run_solve({"nut": 5}, [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 3}])
        self.assertEqual(res["stock"]["nut"], {"free": 2, "reserved": 3})
        self.assertEqual(res["failed"], [])

    def test_reserve_not_enough(self):
        res = self.run_solve({"nut": 2}, [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 3}])
        self.assertEqual(res["stock"]["nut"], {"free": 2, "reserved": 0})
        self.assertEqual(res["failed"], [0])

    def test_reserve_missing_sku(self):
        res = self.run_solve({}, [{"op": "reserve", "id": "r1", "sku": "nut", "qty": 1}])
        self.assertEqual(res["failed"], [0])
        self.assertEqual(res["stock"], {})

    def test_reserve_duplicate_id(self):
        res = self.run_solve(
            {"nut": 10},
            [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
            ],
        )
        self.assertEqual(res["stock"]["nut"], {"free": 8, "reserved": 2})
        self.assertEqual(res["failed"], [1])

    def test_reserve_after_cancel_same_id(self):
        res = self.run_solve(
            {"nut": 10},
            [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "cancel", "id": "r1"},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 4},
            ],
        )
        self.assertEqual(res["stock"]["nut"], {"free": 6, "reserved": 4})
        self.assertEqual(res["failed"], [])


class TestCancel(Base):
    def test_cancel_ok(self):
        res = self.run_solve(
            {"nut": 5},
            [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        )
        self.assertEqual(res["stock"]["nut"], {"free": 5, "reserved": 0})
        self.assertEqual(res["failed"], [])

    def test_cancel_unknown_id(self):
        res = self.run_solve({"nut": 5}, [{"op": "cancel", "id": "r1"}])
        self.assertEqual(res["stock"]["nut"], {"free": 5, "reserved": 0})
        self.assertEqual(res["failed"], [0])

    def test_cancel_twice(self):
        res = self.run_solve(
            {"nut": 5},
            [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
                {"op": "cancel", "id": "r1"},
            ],
        )
        self.assertEqual(res["stock"]["nut"], {"free": 5, "reserved": 0})
        self.assertEqual(res["failed"], [2])


class TestExample(Base):
    def test_full_example(self):
        data = {
            "stock": {"nut": 5},
            "ops": [
                {"op": "in", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "cancel", "id": "r1"},
            ],
        }
        self.assertEqual(
            solve(data),
            {"stock": {"nut": {"free": 6, "reserved": 0}}, "failed": []},
        )


class TestMixed(Base):
    def test_out_ignores_reserved(self):
        res = self.run_solve(
            {"nut": 5},
            [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
                {"op": "out", "sku": "nut", "qty": 3},
            ],
        )
        self.assertEqual(res["stock"]["nut"], {"free": 2, "reserved": 3})
        self.assertEqual(res["failed"], [1])

    def test_failed_indexes_multiple(self):
        res = self.run_solve(
            {"nut": 1},
            [
                {"op": "out", "sku": "nut", "qty": 2},
                {"op": "out", "sku": "nut", "qty": 1},
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
                {"op": "cancel", "id": "r2"},
            ],
        )
        self.assertEqual(res["stock"]["nut"], {"free": 0, "reserved": 1})
        self.assertEqual(res["failed"], [0, 3])

    def test_no_ops(self):
        res = self.run_solve({"nut": 1}, [])
        self.assertEqual(res, {"stock": {"nut": {"free": 1, "reserved": 0}}, "failed": []})

    def test_in_after_reserve(self):
        res = self.run_solve(
            {"nut": 2},
            [
                {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
                {"op": "in", "sku": "nut", "qty": 1},
                {"op": "out", "sku": "nut", "qty": 1},
            ],
        )
        self.assertEqual(res["stock"]["nut"], {"free": 0, "reserved": 2})
        self.assertEqual(res["failed"], [])
