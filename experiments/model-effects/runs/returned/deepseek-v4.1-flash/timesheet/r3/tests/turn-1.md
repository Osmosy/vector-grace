<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 416, "completion_tokens": 1641, "total_tokens": 2057, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008829, "allowance": 0.0008829, "tokens": {"input": 416, "output": 1641, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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

    def test_no_overtime(self):
        data = {"norm": 8, "records": [{"who": "bob", "day": 1, "from": 9, "to": 17}]}
        self.assertEqual(
            solve(data),
            {"people": {"bob": {"hours": 8, "overtime": 0, "days": 1}}, "bad": []},
        )

    def test_under_norm(self):
        data = {"norm": 8, "records": [{"who": "bob", "day": 1, "from": 9, "to": 12}]}
        self.assertEqual(
            solve(data),
            {"people": {"bob": {"hours": 3, "overtime": 0, "days": 1}}, "bad": []},
        )

    def test_empty_records(self):
        self.assertEqual(solve({"norm": 8, "records": []}), {"people": {}, "bad": []})


class TestBad(unittest.TestCase):
    def test_to_equals_from(self):
        data = {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_to_less_than_from(self):
        data = {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 10, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_bad_and_good(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 9},
                {"who": "anna", "day": 1, "from": 9, "to": 18},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 9, "overtime": 1, "days": 1}}, "bad": [0]},
        )

    def test_bad_sorted_indices(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
                {"who": "anna", "day": 2, "from": 5, "to": 4},
                {"who": "bob", "day": 1, "from": 8, "to": 8},
                {"who": "bob", "day": 2, "from": 8, "to": 16},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 9, "overtime": 1, "days": 1},
                    "bob": {"hours": 8, "overtime": 0, "days": 1},
                },
                "bad": [1, 2],
            },
        )

    def test_bad_record_not_counted_for_person(self):
        data = {
            "norm": 8,
            "records": [{"who": "anna", "day": 1, "from": 12, "to": 11}],
        }
        result = solve(data)
        self.assertNotIn("anna", result["people"])
        self.assertEqual(result["bad"], [0])


class TestMultipleRecords(unittest.TestCase):
    def test_same_day_multiple_records_sum(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 14, "to": 18},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 8, "overtime": 0, "days": 1}}, "bad": []},
        )

    def test_same_day_overtime_accumulates(self):
        data = {
            "norm": 6,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 1, "from": 13, "to": 18},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 8, "overtime": 2, "days": 1}}, "bad": []},
        )

    def test_days_count_distinct(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 14, "to": 18},
                {"who": "anna", "day": 2, "from": 9, "to": 18},
                {"who": "anna", "day": 3, "from": 9, "to": 18},
            ],
        }
        result = solve(data)
        self.assertEqual(result["people"]["anna"]["days"], 3)
        self.assertEqual(result["people"]["anna"]["hours"], 27)

    def test_shortfall_other_day_does_not_reduce_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 19},
                {"who": "anna", "day": 2, "from": 9, "to": 12},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 13, "overtime": 2, "days": 2}}, "bad": []},
        )

    def test_two_people(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
                {"who": "bob", "day": 1, "from": 10, "to": 18},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 9, "overtime": 1, "days": 1},
                    "bob": {"hours": 8, "overtime": 0, "days": 1},
                },
                "bad": [],
            },
        )

    def test_zero_overtime_when_exactly_norm(self):
        data = {"norm": 8, "records": [{"who": "x", "day": 5, "from": 0, "to": 8}]}
        self.assertEqual(
            solve(data),
            {"people": {"x": {"hours": 8, "overtime": 0, "days": 1}}, "bad": []},
        )


if __name__ == "__main__":
    unittest.main()
>>>
```
