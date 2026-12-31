<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 2220, "completion_tokens": 1736, "total_tokens": 3956, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.001201, "allowance": 0.001201, "tokens": {"input": 2220, "output": 1736, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
# tests/test_app.py
import unittest
from src.app import solve


class BasicTests(unittest.TestCase):
    def test_example_from_task(self):
        data = {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]}
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 9, "overtime": 1, "days": 1}}, "bad": []},
        )

    def test_empty_records(self):
        self.assertEqual(solve({"norm": 8, "records": []}), {"people": {}, "bad": []})

    def test_exact_norm_no_overtime(self):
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


class MultipleRecordsTests(unittest.TestCase):
    def test_multiple_days_hours_sum(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 17},
                {"who": "anna", "day": 2, "from": 10, "to": 15},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 13, "overtime": 0, "days": 2}}, "bad": []},
        )

    def test_same_day_records_sum(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 14, "to": 19},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 9, "overtime": 1, "days": 1}}, "bad": []},
        )

    def test_same_day_overtime_accumulates_across_records(self):
        data = {
            "norm": 6,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 1, "from": 12, "to": 16},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 7, "overtime": 1, "days": 1}}, "bad": []},
        )

    def test_shortfall_other_day_does_not_reduce_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 20},  # 11 -> 3 overtime
                {"who": "anna", "day": 2, "from": 9, "to": 12},  # 3 hours short
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 14, "overtime": 3, "days": 2}}, "bad": []},
        )


class BadRecordsTests(unittest.TestCase):
    def test_to_equals_from_is_bad(self):
        data = {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_to_less_than_from_is_bad(self):
        data = {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 18, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_bad_index_numbering(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 17},
                {"who": "anna", "day": 1, "from": 18, "to": 9},
                {"who": "anna", "day": 2, "from": 10, "to": 10},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 8, "overtime": 0, "days": 1}}, "bad": [1, 2]},
        )

    def test_bad_record_not_counted_in_hours_or_days(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 20, "to": 5},
                {"who": "anna", "day": 1, "from": 9, "to": 12},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 3, "overtime": 0, "days": 1}}, "bad": [0]},
        )

    def test_all_bad_no_people(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 9},
                {"who": "bob", "day": 1, "from": 5, "to": 1},
            ],
        }
        self.assertEqual(solve(data), {"people": {}, "bad": [0, 1]})


class PeopleTests(unittest.TestCase):
    def test_multiple_people_independent(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
                {"who": "bob", "day": 1, "from": 9, "to": 17},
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

    def test_days_count_distinct_days(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 10},
                {"who": "anna", "day": 1, "from": 11, "to": 12},
                {"who": "anna", "day": 3, "from": 9, "to": 10},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 4, "overtime": 0, "days": 2}}, "bad": []},
        )

    def test_norm_zero_all_hours_overtime(self):
        data = {"norm": 0, "records": [{"who": "anna", "day": 1, "from": 9, "to": 12}]}
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 3, "overtime": 3, "days": 1}}, "bad": []},
        )
```
