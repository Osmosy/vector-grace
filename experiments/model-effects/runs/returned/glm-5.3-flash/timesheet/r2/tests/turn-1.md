<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 469, "completion_tokens": 4151, "total_tokens": 4620, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 2440, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0051219, "allowance": 0.00307314, "tokens": {"input": 469, "output": 4151, "reasoning": 2440, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_sample_contract(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 18},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 9, "overtime": 1, "days": 1},
                },
                "bad": [],
            },
        )

    def test_empty_records(self):
        result = solve({"norm": 8, "records": []})

        self.assertEqual(result, {"people": {}, "bad": []})

    def test_bad_indices_are_zero_based_and_sorted(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "carol", "day": 1, "from": 10, "to": 10},
                {"who": "anna", "day": 1, "from": 9, "to": 18},
                {"who": "dave", "day": 2, "from": 15, "to": 12},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 9, "overtime": 1, "days": 1},
                },
                "bad": [0, 2],
            },
        )

    def test_records_with_end_not_after_start_are_bad(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 8},
                {"who": "bob", "day": 1, "from": 12, "to": 12},
                {"who": "carol", "day": 2, "from": 18, "to": 9},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {},
                "bad": [0, 1, 2],
            },
        )

    def test_bad_record_does_not_add_hours_or_days(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 12},
                {"who": "anna", "day": 2, "from": 14, "to": 14},
                {"who": "anna", "day": 3, "from": 16, "to": 10},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 3, "overtime": 0, "days": 1},
                },
                "bad": [1, 2],
            },
        )

    def test_hours_and_distinct_days_sum_across_records(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 11},
                {"who": "anna", "day": 1, "from": 12, "to": 15},
                {"who": "anna", "day": 2, "from": 9, "to": 13},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 9, "overtime": 0, "days": 2},
                },
                "bad": [],
            },
        )

    def test_overtime_is_calculated_from_daily_total(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 8, "to": 12},
                {"who": "anna", "day": 1, "from": 13, "to": 18},
                {"who": "anna", "day": 2, "from": 9, "to": 16},
                {"who": "anna", "day": 3, "from": 8, "to": 12},
                {"who": "anna", "day": 3, "from": 13, "to": 21},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 28, "overtime": 5, "days": 3},
                },
                "bad": [],
            },
        )

    def test_short_day_does_not_offset_overtime_on_another_day(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 14},
                {"who": "anna", "day": 2, "from": 9, "to": 19},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 15, "overtime": 2, "days": 2},
                },
                "bad": [],
            },
        )

    def test_custom_norm_is_used(self):
        data = {
            "norm": 4,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 13},
                {"who": "anna", "day": 2, "from": 9, "to": 14},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 9, "overtime": 1, "days": 2},
                },
                "bad": [],
            },
        )

    def test_people_are_aggregated_independently(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 20},
                {"who": "bob", "day": 1, "from": 9, "to": 10},
                {"who": "bob", "day": 2, "from": 9, "to": 18},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 11, "overtime": 3, "days": 1},
                    "bob": {"hours": 10, "overtime": 1, "days": 2},
                },
                "bad": [],
            },
        )

    def test_person_with_only_bad_records_is_absent(self):
        data = {
            "norm": 8,
            "records": [
                {"who": "anna", "day": 1, "from": 9, "to": 17},
                {"who": "bob", "day": 1, "from": 17, "to": 9},
                {"who": "carol", "day": 2, "from": 11, "to": 11},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "people": {
                    "anna": {"hours": 8, "overtime": 0, "days": 1},
                },
                "bad": [1, 2],
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
