<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 2315, "total_tokens": 2784, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1114}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0029187, "allowance": 0.00175122, "tokens": {"input": 469, "output": 2315, "reasoning": 1114, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_basic_example(self):
        data = {
            "norm": 8,
            "records": [{"who": "anna", "day": 1, "from": 9, "to": 18}],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 9, "overtime": 1, "days": 1},
                },
                "bad": [],
            },
        )

    def test_end_not_after_start_is_bad_and_ignored(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 12, "to": 12},
                {"who": "anna", "day": 1, "from": 15, "to": 10},
                {"who": "bob", "day": 2, "from": 9, "to": 11},
                {"who": "anna", "day": 3, "from": 9, "to": 10},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 1, "overtime": 0, "days": 1},
                    "bob": {"hours": 2, "overtime": 0, "days": 1},
                },
                "bad": [0, 1],
            },
        )

    def test_person_with_only_invalid_records_is_omitted(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 10, "to": 10},
                {"who": "bob", "day": 1, "from": 12, "to": 9},
            ],
        }

        self.assertEqual(solve(data), {"people": {}, "bad": [0, 1]})

    def test_empty_records(self):
        self.assertEqual(solve({"norm": 8, "records": []}), {"people": {}, "bad": []})

    def test_hours_are_summed_over_all_valid_records(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 11},
                {"who": "anna", "day": 2, "from": 9, "to": 12},
                {"who": "anna", "day": 2, "from": 13, "to": 18},
                {"who": "bob", "day": 1, "from": 8, "to": 17},
            ],
        }

        result = solve(data)

        self.assertEqual(result["people"]["anna"]["hours"], 9)
        self.assertEqual(result["people"]["bob"]["hours"], 9)
        self.assertEqual(result["bad"], [])

    def test_overtime_is_calculated_per_day_from_sum_of_records(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 1, "from": 13, "to": 17},
                {"who": "anna", "day": 2, "from": 8, "to": 12},
                {"who": "anna", "day": 2, "from": 13, "to": 18},
                {"who": "anna", "day": 3, "from": 9, "to": 17},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 24, "overtime": 1, "days": 3},
                },
                "bad": [],
            },
        )

    def test_overtime_does_not_reduce_hours_and_uses_given_norm(self):
        data = {
            "norm": 4,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 17},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 8, "overtime": 4, "days": 1},
                },
                "bad": [],
            },
        )

    def test_days_counts_distinct_days_even_with_repeated_records(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 5, "from": 9, "to": 11},
                {"who": "anna", "day": 5, "from": 11, "to": 13},
                {"who": "anna", "day": 5, "from": 14, "to": 16},
                {"who": "anna", "day": 7, "from": 9, "to": 10},
            ],
        }

        result = solve(data)

        self.assertEqual(result["people"]["anna"]["days"], 2)
        self.assertEqual(result["people"]["anna"]["hours"], 7)
        self.assertEqual(result["people"]["anna"]["overtime"], 0)


if __name__ == "__main__":
    unittest.main()
>>>
