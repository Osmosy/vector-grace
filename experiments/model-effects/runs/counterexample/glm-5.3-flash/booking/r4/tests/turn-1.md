<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 535, "completion_tokens": 4337, "total_tokens": 4872, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2660}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00268245, "allowance": 0.00160947, "tokens": {"input": 535, "output": 4337, "reasoning": 2660, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_bad_time_and_priority_over_too_big(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "equal", "start": 9, "end": 9, "people": 10},
                {"id": "reversed", "start": 11, "end": 9, "people": 10},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "equal", "room": None, "reason": "bad_time"},
                    {"id": "reversed", "room": None, "reason": "bad_time"},
                ]
            },
        )

    def test_capacity_boundary_and_too_big(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "exact", "start": 9, "end": 10, "people": 4},
                {"id": "too_many", "start": 11, "end": 12, "people": 5},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "exact", "room": "small", "reason": None},
                    {"id": "too_many", "room": None, "reason": "too_big"},
                ]
            },
        )

    def test_too_big_takes_priority_over_no_room(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "occupies", "start": 9, "end": 11, "people": 2},
                {"id": "too_many", "start": 9, "end": 11, "people": 5},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "occupies", "room": "small", "reason": None},
                    {"id": "too_many", "room": None, "reason": "too_big"},
                ]
            },
        )

    def test_smallest_suitable_free_room_and_list_order_on_tie(self):
        data = {
            "rooms": [
                {"id": "large", "seats": 8},
                {"id": "small_first", "seats": 4},
                {"id": "medium", "seats": 6},
                {"id": "small_second", "seats": 4},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 3},
                {"id": "r2", "start": 9, "end": 10, "people": 3},
                {"id": "r3", "start": 9, "end": 10, "people": 3},
                {"id": "r4", "start": 9, "end": 10, "people": 3},
                {"id": "r5", "start": 9, "end": 10, "people": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "small_first", "reason": None},
                    {"id": "r2", "room": "small_second", "reason": None},
                    {"id": "r3", "room": "medium", "reason": None},
                    {"id": "r4", "room": "large", "reason": None},
                    {"id": "r5", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_adjacent_intervals_allowed_and_rejected_request_does_not_block(self):
        data = {
            "rooms": [{"id": "only", "seats": 4}],
            "requests": [
                {"id": "first", "start": 9, "end": 11, "people": 3},
                {"id": "rejected", "start": 10, "end": 12, "people": 3},
                {"id": "after", "start": 11, "end": 13, "people": 3},
                {"id": "before", "start": 7, "end": 9, "people": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "first", "room": "only", "reason": None},
                    {"id": "rejected", "room": None, "reason": "no_room"},
                    {"id": "after", "room": "only", "reason": None},
                    {"id": "before", "room": "only", "reason": None},
                ]
            },
        )

    def test_overlapping_requests_in_same_room_are_rejected(self):
        data = {
            "rooms": [{"id": "only", "seats": 4}],
            "requests": [
                {"id": "base", "start": 9, "end": 11, "people": 2},
                {"id": "partial", "start": 10, "end": 12, "people": 2},
                {"id": "contains", "start": 8, "end": 12, "people": 2},
                {"id": "inside", "start": 10, "end": 11, "people": 2},
                {"id": "same", "start": 9, "end": 11, "people": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "base", "room": "only", "reason": None},
                    {"id": "partial", "room": None, "reason": "no_room"},
                    {"id": "contains", "room": None, "reason": "no_room"},
                    {"id": "inside", "room": None, "reason": "no_room"},
                    {"id": "same", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_falls_back_to_larger_free_room_before_no_room(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "large", "seats": 8},
            ],
            "requests": [
                {"id": "first", "start": 9, "end": 11, "people": 3},
                {"id": "second", "start": 10, "end": 12, "people": 3},
                {"id": "third", "start": 10, "end": 12, "people": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "first", "room": "small", "reason": None},
                    {"id": "second", "room": "large", "reason": None},
                    {"id": "third", "room": None, "reason": "no_room"},
                ]
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>

