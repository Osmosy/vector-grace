<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 416, "completion_tokens": 1246, "total_tokens": 1662, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0006854, "allowance": 0.0006854, "tokens": {"input": 416, "output": 1246, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest
from src.app import solve


class TestBasic(unittest.TestCase):
    def test_example(self):
        data = {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]}
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 9, "overtime": 1, "days": 1}}, "bad": []},
        )

    def test_no_records(self):
        data = {"norm": 8, "records": []}
        self.assertEqual(solve(data), {"people": {}, "bad": []})

    def test_within_norm(self):
        data = {"norm": 8, "records": [{"who": "bob", "day": 3, "from": 10, "to": 18}]}
        result = solve(data)
        self.assertEqual(result["people"]["bob"], {"hours": 8, "overtime": 0, "days": 1})


class TestBadRecords(unittest.TestCase):
    def test_end_equals_start(self):
        data = {"norm": 8, "records": [{"who": "a", "day": 1, "from": 9, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_end_before_start(self):
        data = {"norm": 8, "records": [{"who": "a", "day": 1, "from": 18, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_bad_mixed_order(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 17},
                {"who": "a", "day": 1, "from": 5, "to": 5},
                {"who": "b", "day": 1, "from": 9, "to": 10},
                {"who": "c", "day": 1, "from": 20, "to": 2},
            ],
        }
        result = solve(data)
        self.assertEqual(result["bad"], [1, 3])
        self.assertNotIn("c", result["people"])
        self.assertEqual(result["people"]["a"]["hours"], 8)


class TestMultipleRecords(unittest.TestCase):
    def test_two_records_same_day(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 13},
                {"who": "a", "day": 1, "from": 14, "to": 19},
            ],
        }
        result = solve(data)
        self.assertEqual(result["people"]["a"], {"hours": 9, "overtime": 1, "days": 1})

    def test_overtime_not_reduced_by_shortfall(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 19},
                {"who": "a", "day": 2, "from": 9, "to": 12},
            ],
        }
        result = solve(data)
        self.assertEqual(result["people"]["a"]["overtime"], 2)
        self.assertEqual(result["people"]["a"]["hours"], 13)
        self.assertEqual(result["people"]["a"]["days"], 2)

    def test_days_count_distinct(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 10},
                {"who": "a", "day": 1, "from": 11, "to": 12},
                {"who": "a", "day": 2, "from": 9, "to": 10},
            ],
        }
        self.assertEqual(solve(data)["people"]["a"]["days"], 2)

    def test_multiple_people(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
                {"who": "bob", "day": 1, "from": 10, "to": 18},
                {"who": "anna", "day": 2, "from": 9, "to": 12},
            ],
        }
        result = solve(data)
        self.assertEqual(result["people"]["anna"], {"hours": 12, "overtime": 1, "days": 2})
        self.assertEqual(result["people"]["bob"], {"hours": 8, "overtime": 0, "days": 1})


class TestEdgeCases(unittest.TestCase):
    def test_zero_norm(self):
        data = {"norm": 0, "records": [{"who": "a", "day": 1, "from": 9, "to": 10}]}
        self.assertEqual(solve(data)["people"]["a"]["overtime"], 1)

    def test_all_bad_no_people(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 9},
                {"who": "b", "day": 1, "from": 5, "to": 1},
            ],
        }
        self.assertEqual(solve(data), {"people": {}, "bad": [0, 1]})


if __name__ == "__main__":
    unittest.main()
>>>
