<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 3254, "total_tokens": 3723, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 1413, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00397024, "allowance": 0.00238214, "tokens": {"input": 213, "output": 3254, "reasoning": 1413, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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

    def test_invalid_records_end_not_after_start(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 12, "to": 9},
                {"who": "anna", "day": 1, "from": 9, "to": 9},
                {"who": "anna", "day": 2, "from": 15, "to": 14},
                {"who": "anna", "day": 3, "from": 9, "to": 12},
            ],
        }

        expected = {
            "people": {
                "anna": {"hours": 3, "overtime": 0, "days": 1},
            },
            "bad": [0, 1, 2],
        }

        self.assertEqual(solve(data), expected)

    def test_bad_indices_are_ascending_and_zero_based(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "bob", "day": 1, "from": 10, "to": 10},
                {"who": "bob", "day": 2, "from": 8, "to": 11},
                {"who": "anna", "day": 2, "from": 17, "to": 16},
                {"who": "anna", "day": 3, "from": 9, "to": 10},
            ],
        }

        expected = {
            "people": {
                "anna": {"hours": 4, "overtime": 0, "days": 2},
                "bob": {"hours": 3, "overtime": 0, "days": 1},
            },
            "bad": [1, 3],
        }

        self.assertEqual(solve(data), expected)

    def test_hours_are_summed_for_each_person(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "bob", "day": 1, "from": 8, "to": 10},
                {"who": "anna", "day": 2, "from": 13, "to": 18},
            ],
        }

        expected = {
            "people": {
                "anna": {"hours": 8, "overtime": 0, "days": 2},
                "bob": {"hours": 2, "overtime": 0, "days": 1},
            },
            "bad": [],
        }

        self.assertEqual(solve(data), expected)

    def test_records_on_same_day_are_combined_before_overtime(self):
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

    def test_exactly_norm_has_no_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 14, "to": 18},
            ],
        }

        expected = {
            "people": {
                "anna": {"hours": 8, "overtime": 0, "days": 1},
            },
            "bad": [],
        }

        self.assertEqual(solve(data), expected)

    def test_underwork_on_one_day_does_not_reduce_other_day_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 2, "from": 9, "to": 18},
                {"who": "anna", "day": 3, "from": 8, "to": 16},
            ],
        }

        expected = {
            "people": {
                "anna": {"hours": 20, "overtime": 1, "days": 3},
            },
            "bad": [],
        }

        self.assertEqual(solve(data), expected)

    def test_norm_from_input_is_used(self):
        data = {
            "norm": 6,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 1, "from": 13, "to": 17},
            ],
        }

        expected = {
            "people": {
                "anna": {"hours": 7, "overtime": 1, "days": 1},
            },
            "bad": [],
        }

        self.assertEqual(solve(data), expected)

    def test_days_counts_distinct_valid_days(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 11},
                {"who": "anna", "day": 1, "from": 12, "to": 14},
                {"who": "anna", "day": 2, "from": 9, "to": 13},
                {"who": "anna", "day": 3, "from": 10, "to": 10},
            ],
        }

        expected = {
            "people": {
                "anna": {"hours": 8, "overtime": 0, "days": 2},
            },
            "bad": [3],
        }

        self.assertEqual(solve(data), expected)

    def test_person_without_valid_records_is_not_in_people(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "ghost", "day": 1, "from": 10, "to": 9},
                {"who": "ghost", "day": 2, "from": 8, "to": 8},
            ],
        }

        expected = {
            "people": {},
            "bad": [0, 1],
        }

        self.assertEqual(solve(data), expected)

    def test_invalid_only_person_excluded_while_valid_person_included(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "ghost", "day": 1, "from": 12, "to": 11},
                {"who": "anna", "day": 1, "from": 9, "to": 11},
            ],
        }

        expected = {
            "people": {
                "anna": {"hours": 2, "overtime": 0, "days": 1},
            },
            "bad": [0],
        }

        self.assertEqual(solve(data), expected)

    def test_empty_records(self):
        data = {"norm": 8, "records": []}

        expected = {"people": {}, "bad": []}

        self.assertEqual(solve(data), expected)


if __name__ == "__main__":
    unittest.main()
>>>

