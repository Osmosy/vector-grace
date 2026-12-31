<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 416, "completion_tokens": 1515, "total_tokens": 1931, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008199, "allowance": 0.0008199, "tokens": {"input": 416, "output": 1515, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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

    def test_under_norm(self):
        data = {"norm": 8, "records": [{"who": "bob", "day": 1, "from": 10, "to": 12}]}
        result = solve(data)
        self.assertEqual(result["people"]["bob"], {"hours": 2, "overtime": 0, "days": 1})

    def test_no_records(self):
        result = solve({"norm": 8, "records": []})
        self.assertEqual(result, {"people": {}, "bad": []})


class TestBad(unittest.TestCase):
    def test_to_equals_from(self):
        data = {"norm": 8, "records": [{"who": "a", "day": 1, "from": 9, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_to_less_than_from(self):
        data = {"norm": 8, "records": [{"who": "a", "day": 1, "from": 18, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_bad_not_counted(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 5},
                {"who": "a", "day": 1, "from": 9, "to": 11},
            ],
        }
        result = solve(data)
        self.assertEqual(result["bad"], [0])
        self.assertEqual(result["people"]["a"], {"hours": 2, "overtime": 0, "days": 1})

    def test_bad_indices_ascending(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 5, "to": 1},
                {"who": "a", "day": 2, "from": 9, "to": 10},
                {"who": "b", "day": 1, "from": 7, "to": 7},
            ],
        }
        result = solve(data)
        self.assertEqual(result["bad"], [0, 2])
        self.assertEqual(
            result["people"], {"a": {"hours": 1, "overtime": 0, "days": 1}}
        )


class TestOvertime(unittest.TestCase):
    def test_multiple_records_same_day_sum(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 13},
                {"who": "a", "day": 1, "from": 14, "to": 18},
            ],
        }
        result = solve(data)
        self.assertEqual(result["people"]["a"], {"hours": 8, "overtime": 0, "days": 1})

    def test_overtime_per_day_not_reduced_by_undertime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 10},
                {"who": "a", "day": 2, "from": 9, "to": 19},
            ],
        }
        result = solve(data)
        self.assertEqual(result["people"]["a"], {"hours": 11, "overtime": 2, "days": 2})

    def test_overtime_multiple_days(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 18},
                {"who": "a", "day": 2, "from": 9, "to": 18},
            ],
        }
        result = solve(data)
        self.assertEqual(result["people"]["a"], {"hours": 18, "overtime": 2, "days": 2})

    def test_zero_norm(self):
        data = {"norm": 0, "records": [{"who": "a", "day": 1, "from": 9, "to": 10}]}
        self.assertEqual(
            solve(data), {"people": {"a": {"hours": 1, "overtime": 1, "days": 1}}, "bad": []}
        )


class TestPeople(unittest.TestCase):
    def test_multiple_people(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 17},
                {"who": "b", "day": 1, "from": 9, "to": 18},
                {"who": "b", "day": 3, "from": 9, "to": 10},
            ],
        }
        result = solve(data)
        self.assertEqual(
            result["people"],
            {
                "a": {"hours": 8, "overtime": 0, "days": 1},
                "b": {"hours": 10, "overtime": 1, "days": 2},
            },
        )

    def test_person_all_bad_not_in_people(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 9},
                {"who": "b", "day": 1, "from": 9, "to": 17},
            ],
        }
        result = solve(data)
        self.assertEqual(result["bad"], [0])
        self.assertEqual(result["people"], {"b": {"hours": 8, "overtime": 0, "days": 1}})

    def test_days_count_distinct(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 5, "from": 9, "to": 10},
                {"who": "a", "day": 5, "from": 11, "to": 12},
                {"who": "a", "day": 6, "from": 9, "to": 10},
            ],
        }
        result = solve(data)
        self.assertEqual(result["people"]["a"], {"hours": 4, "overtime": 0, "days": 2})
>>>
```
