<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 5987, "total_tokens": 6456, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2794, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00362492, "allowance": 0.00217495, "tokens": {"input": 213, "output": 5987, "reasoning": 2794, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_basic_example(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 9, "overtime": 1, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_empty_records(self):
        data = {"norm": 8, "records": []}
        expected = {"people": {}, "bad": []}
        self.assertEqual(solve(data), expected)

    def test_invalid_records_are_reported_and_ignored(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 15, "to": 15},
                {"who": "anna", "day": 1, "from": 14, "to": 18},
                {"who": "anna", "day": 1, "from": 20, "to": 10},
                {"who": "bob", "day": 2, "from": 10, "to": 9},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 8, "overtime": 0, "days": 1},
            },
            "bad": [1, 3, 4],
        }
        self.assertEqual(solve(data), expected)

    def test_total_hours_include_all_valid_records(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 1, "from": 13, "to": 17},
                {"who": "anna", "day": 2, "from": 10, "to": 15},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 12, "overtime": 0, "days": 2},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_overtime_aggregates_records_within_one_day(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 14, "to": 19},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 9, "overtime": 1, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_underwork_on_another_day_does_not_reduce_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
                {"who": "anna", "day": 2, "from": 9, "to": 11},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 11, "overtime": 1, "days": 2},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_overtime_is_summed_over_days_and_exact_norm_is_not_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 8, "to": 17},
                {"who": "anna", "day": 2, "from": 8, "to": 16},
                {"who": "anna", "day": 3, "from": 8, "to": 19},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 28, "overtime": 4, "days": 3},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_days_counts_distinct_worked_days(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 5, "from": 8, "to": 10},
                {"who": "anna", "day": 5, "from": 11, "to": 13},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 4, "overtime": 0, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_overtime_is_calculated_separately_for_each_person(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 14},
                {"who": "bob", "day": 1, "from": 9, "to": 14},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 5, "overtime": 0, "days": 1},
                "bob": {"hours": 5, "overtime": 0, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_person_with_only_invalid_records_is_absent(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "bob", "day": 1, "from": 12, "to": 12},
                {"who": "carol", "day": 2, "from": 17, "to": 9},
                {"who": "anna", "day": 3, "from": 9, "to": 11},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 2, "overtime": 0, "days": 1},
            },
            "bad": [0, 1],
        }
        self.assertEqual(solve(data), expected)

    def test_uses_provided_norm(self):
        data = {
            "norm": 4,
            "records": [
                {"who": "anna", "day": 2, "from": 9, "to": 15},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 6, "overtime": 2, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)


if __name__ == "__main__":
    unittest.main()
>>>
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_basic_example(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 9, "overtime": 1, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_empty_records(self):
        data = {"norm": 8, "records": []}
        expected = {"people": {}, "bad": []}
        self.assertEqual(solve(data), expected)

    def test_invalid_records_are_reported_and_ignored(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 15, "to": 15},
                {"who": "anna", "day": 1, "from": 14, "to": 18},
                {"who": "anna", "day": 1, "from": 20, "to": 10},
                {"who": "bob", "day": 2, "from": 10, "to": 9},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 8, "overtime": 0, "days": 1},
            },
            "bad": [1, 3, 4],
        }
        self.assertEqual(solve(data), expected)

    def test_total_hours_include_all_valid_records(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 1, "from": 13, "to": 17},
                {"who": "anna", "day": 2, "from": 10, "to": 15},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 12, "overtime": 0, "days": 2},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_overtime_aggregates_records_within_one_day(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 14, "to": 19},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 9, "overtime": 1, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_underwork_on_another_day_does_not_reduce_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
                {"who": "anna", "day": 2, "from": 9, "to": 11},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 11, "overtime": 1, "days": 2},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_overtime_is_summed_over_days_and_exact_norm_is_not_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 8, "to": 17},
                {"who": "anna", "day": 2, "from": 8, "to": 16},
                {"who": "anna", "day": 3, "from": 8, "to": 19},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 28, "overtime": 4, "days": 3},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_days_counts_distinct_worked_days(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 5, "from": 8, "to": 10},
                {"who": "anna", "day": 5, "from": 11, "to": 13},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 4, "overtime": 0, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_overtime_is_calculated_separately_for_each_person(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 14},
                {"who": "bob", "day": 1, "from": 9, "to": 14},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 5, "overtime": 0, "days": 1},
                "bob": {"hours": 5, "overtime": 0, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)

    def test_person_with_only_invalid_records_is_absent(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "bob", "day": 1, "from": 12, "to": 12},
                {"who": "carol", "day": 2, "from": 17, "to": 9},
                {"who": "anna", "day": 3, "from": 9, "to": 11},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 2, "overtime": 0, "days": 1},
            },
            "bad": [0, 1],
        }
        self.assertEqual(solve(data), expected)

    def test_uses_provided_norm(self):
        data = {
            "norm": 4,
            "records": [
                {"who": "anna", "day": 2, "from": 9, "to": 15},
            ],
        }
        expected = {
            "people": {
                "anna": {"hours": 6, "overtime": 2, "days": 1},
            },
            "bad": [],
        }
        self.assertEqual(solve(data), expected)


if __name__ == "__main__":
    unittest.main()
>>>
