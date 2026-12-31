<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 3291, "total_tokens": 3760, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 1734, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00204495, "allowance": 0.00122697, "tokens": {"input": 469, "output": 3291, "reasoning": 1734, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_sample_record(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
            ],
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

    def test_invalid_records_have_end_not_after_start(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "bob", "day": 1, "from": 10, "to": 10},
                {"who": "anna", "day": 2, "from": 18, "to": 9},
                {"who": "anna", "day": 2, "from": 9, "to": 11},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 6, "overtime": 0, "days": 2},
                },
                "bad": [1, 2],
            },
        )

    def test_records_for_one_day_are_summed_for_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 8, "to": 12},
                {"who": "anna", "day": 1, "from": 13, "to": 18},
                {"who": "anna", "day": 2, "from": 9, "to": 15},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 15, "overtime": 1, "days": 2},
                },
                "bad": [],
            },
        )

    def test_deficit_on_another_day_does_not_reduce_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 19},
                {"who": "anna", "day": 2, "from": 9, "to": 10},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 11, "overtime": 2, "days": 2},
                },
                "bad": [],
            },
        )

    def test_days_counts_distinct_days_not_records(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 11},
                {"who": "anna", "day": 1, "from": 12, "to": 14},
                {"who": "anna", "day": 2, "from": 9, "to": 10},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 5, "overtime": 0, "days": 2},
                },
                "bad": [],
            },
        )

    def test_exact_norm_has_no_overtime(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 17},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 8, "overtime": 0, "days": 1},
                },
                "bad": [],
            },
        )

    def test_people_are_aggregated_independently(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 1, "from": 14, "to": 18},
                {"who": "bob", "day": 1, "from": 9, "to": 17},
                {"who": "carol", "day": 1, "from": 10, "to": 10},
                {"who": "dave", "day": 2, "from": 12, "to": 15},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 8, "overtime": 0, "days": 1},
                    "bob": {"hours": 8, "overtime": 0, "days": 1},
                    "dave": {"hours": 3, "overtime": 0, "days": 1},
                },
                "bad": [3],
            },
        )

    def test_bad_indices_are_zero_based_and_ascending(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "carol", "day": 1, "from": 15, "to": 14},
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "bob", "day": 1, "from": 18, "to": 9},
                {"who": "anna", "day": 2, "from": 10, "to": 10},
                {"who": "dave", "day": 2, "from": 8, "to": 9},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "people": {
                    "anna": {"hours": 3, "overtime": 0, "days": 1},
                    "dave": {"hours": 1, "overtime": 0, "days": 1},
                },
                "bad": [0, 2, 3],
            },
        )

    def test_person_with_only_bad_records_is_absent(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 12, "to": 9},
                {"who": "bob", "day": 2, "from": 10, "to": 10},
            ],
        }

        self.assertEqual(solve(data), {"people": {}, "bad": [0, 1]})

    def test_empty_records(self):
        data = {"norm": 8, "records": []}

        self.assertEqual(solve(data), {"people": {}, "bad": []})
>>>
</FILE>
