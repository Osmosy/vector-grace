<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 416, "completion_tokens": 1477, "total_tokens": 1893, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0008009, "allowance": 0.0008009, "tokens": {"input": 416, "output": 1477, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
tests/test_app.py
```

```python
from src.app import solve
import unittest


class TestBasic(unittest.TestCase):
    def test_example(self):
        data = {"norm": 8, "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}]}
        self.assertEqual(
            solve(data),
            {"people": {"anna": {"hours": 9, "overtime": 1, "days": 1}}, "bad": []},
        )

    def test_under_norm(self):
        data = {"norm": 8, "records": [{"who": "bob", "day": 2, "from": 10, "to": 12}]}
        self.assertEqual(
            solve(data),
            {"people": {"bob": {"hours": 2, "overtime": 0, "days": 1}}, "bad": []},
        )

    def test_no_records(self):
        data = {"norm": 8, "records": []}
        self.assertEqual(solve(data), {"people": {}, "bad": []})


class TestBad(unittest.TestCase):
    def test_end_equals_start(self):
        data = {"norm": 8, "records": [{"who": "a", "day": 1, "from": 9, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_end_before_start(self):
        data = {"norm": 8, "records": [{"who": "a", "day": 1, "from": 18, "to": 9}]}
        self.assertEqual(solve(data), {"people": {}, "bad": [0]})

    def test_bad_not_counted(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 10, "to": 9},
                {"who": "a", "day": 1, "from": 9, "to": 17},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"a": {"hours": 8, "overtime": 0, "days": 1}}, "bad": [0]},
        )

    def test_bad_indices_ascending(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 5, "to": 1},
                {"who": "b", "day": 1, "from": 9, "to": 10},
                {"who": "c", "day": 1, "from": 7, "to": 7},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"b": {"hours": 1, "overtime": 0, "days": 1}}, "bad": [0, 2]},
        )


class TestOvertime(unittest.TestCase):
    def test_multiple_records_same_day(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 13},
                {"who": "a", "day": 1, "from": 14, "to": 18},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"a": {"hours": 8, "overtime": 0, "days": 1}}, "bad": []},
        )

    def test_overtime_across_days_not_reduced(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 19},
                {"who": "a", "day": 2, "from": 9, "to": 12},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"a": {"hours": 13, "overtime": 2, "days": 2}}, "bad": []},
        )

    def test_overtime_per_day_sum(self):
        data = {
            "norm": 6,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 12},
                {"who": "a", "day": 1, "from": 13, "to": 17},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"a": {"hours": 7, "overtime": 1, "days": 1}}, "bad": []},
        )


class TestDays(unittest.TestCase):
    def test_distinct_days(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "a", "day": 1, "from": 9, "to": 10},
                {"who": "a", "day": 1, "from": 11, "to": 12},
                {"who": "a", "day": 5, "from": 9, "to": 10},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"a": {"hours": 4, "overtime": 0, "days": 2}}, "bad": []},
        )


class TestPeople(unittest.TestCase):
    def test_person_only_bad_records_absent(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "bad", "day": 1, "from": 10, "to": 9},
                {"who": "good", "day": 1, "from": 9, "to": 10},
            ],
        }
        self.assertEqual(
            solve(data),
            {"people": {"good": {"hours": 1, "overtime": 0, "days": 1}}, "bad": [0]},
        )

    def test_multiple_people(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
                {"who": "bob", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 2, "from": 9, "to": 12},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 12, "overtime": 1, "days": 2},
                    "bob": {"hours": 3, "overtime": 0, "days": 1},
                },
                "bad": [],
            },
        )


if __name__ == "__main__":
    unittest.main()
```

