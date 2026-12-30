<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 535, "completion_tokens": 4700, "total_tokens": 5235, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2971}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00290025, "allowance": 0.00174015, "tokens": {"input": 535, "output": 4700, "reasoning": 2971, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_success_returns_booking_with_null_reason(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None}
                ]
            },
        )

    def test_request_with_end_not_after_start_is_bad_time(self):
        for start, end in [(10, 10), (12, 9)]:
            with self.subTest(start=start, end=end):
                data = {
                    "rooms": [{"id": "room", "seats": 10}],
                    "requests": [
                        {
                            "id": "r1",
                            "start": start,
                            "end": end,
                            "people": 3,
                        }
                    ],
                }

                result = solve(data)

                self.assertEqual(
                    result,
                    {
                        "bookings": [
                            {"id": "r1", "room": None, "reason": "bad_time"}
                        ]
                    },
                )

    def test_request_too_large_for_every_room_is_too_big(self):
        data = {
            "rooms": [
                {"id": "room-4", "seats": 4},
                {"id": "room-5", "seats": 5},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 6}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": None, "reason": "too_big"}
                ]
            },
        )

    def test_exact_capacity_is_suitable(self):
        data = {
            "rooms": [{"id": "room", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 4}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "room", "reason": None}
                ]
            },
        )

    def test_chooses_smallest_free_room_and_breaks_ties_by_list_order(self):
        data = {
            "rooms": [
                {"id": "big", "seats": 8},
                {"id": "small-first", "seats": 4},
                {"id": "small-second", "seats": 4},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 4},
                {"id": "r2", "start": 9, "end": 10, "people": 4},
                {"id": "r3", "start": 9, "end": 10, "people": 4},
                {"id": "r4", "start": 9, "end": 10, "people": 4},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "small-first", "reason": None},
                    {"id": "r2", "room": "small-second", "reason": None},
                    {"id": "r3", "room": "big", "reason": None},
                    {"id": "r4", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_overlapping_request_is_rejected_but_back_to_back_is_allowed(self):
        data = {
            "rooms": [{"id": "room", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 10, "end": 12, "people": 3},
                {"id": "r3", "start": 11, "end": 12, "people": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "room", "reason": None},
                    {"id": "r2", "room": None, "reason": "no_room"},
                    {"id": "r3", "room": "room", "reason": None},
                ]
            },
        )

    def test_overlapping_request_uses_another_free_suitable_room(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "large", "seats": 10},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 10, "end": 12, "people": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "large", "reason": None},
                ]
            },
        )

    def test_bad_time_has_priority_over_too_big(self):
        data = {
            "rooms": [{"id": "room", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 10, "end": 10, "people": 100}
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": None, "reason": "bad_time"}
                ]
            },
        )

    def test_too_big_has_priority_over_no_room(self):
        data = {
            "rooms": [{"id": "room", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 12, "people": 4},
                {"id": "r2", "start": 10, "end": 11, "people": 5},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "room", "reason": None},
                    {"id": "r2", "room": None, "reason": "too_big"},
                ]
            },
        )

    def test_rejected_request_does_not_occupy_a_room(self):
        data = {
            "rooms": [{"id": "room", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 11, "end": 10, "people": 3},
                {"id": "r2", "start": 9, "end": 11, "people": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": None, "reason": "bad_time"},
                    {"id": "r2", "room": "room", "reason": None},
                ]
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
