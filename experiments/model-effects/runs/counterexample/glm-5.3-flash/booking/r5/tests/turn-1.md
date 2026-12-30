<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 535, "completion_tokens": 7210, "total_tokens": 7745, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 4207}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00436862, "allowance": 0.00262117, "tokens": {"input": 279, "output": 7210, "reasoning": 4207, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestSolve(unittest.TestCase):
    def test_end_equal_to_start_is_bad_time(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 9, "people": 2}],
        }

        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_end_before_start_is_bad_time(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 12, "end": 10, "people": 2}],
        }

        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_bad_time_checked_before_too_big_and_occupancy(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 4},
                {"id": "r2", "start": 12, "end": 12, "people": 20},
                {"id": "r3", "start": 10, "end": 8, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": None, "reason": "bad_time"},
                    {"id": "r3", "room": None, "reason": "bad_time"},
                ]
            },
        )

    def test_too_big_when_no_room_has_enough_seats(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 2},
                {"id": "medium", "seats": 4},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 5}],
        }

        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "too_big"}]},
        )

    def test_request_fitting_exactly_is_accepted(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 4}],
        }

        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_too_big_has_priority_over_no_room(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 12, "people": 4},
                {"id": "r2", "start": 10, "end": 11, "people": 5},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": None, "reason": "too_big"},
                ]
            },
        )

    def test_touching_intervals_are_allowed(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 11, "end": 13, "people": 3},
                {"id": "r3", "start": 13, "end": 15, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "small", "reason": None},
                    {"id": "r3", "room": "small", "reason": None},
                ]
            },
        )

    def test_request_ending_when_existing_starts_is_allowed(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 11, "end": 13, "people": 3},
                {"id": "r2", "start": 9, "end": 11, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "small", "reason": None},
                ]
            },
        )

    def test_overlapping_intervals_are_rejected(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "base", "start": 9, "end": 12, "people": 3},
                {"id": "partial-after", "start": 11, "end": 13, "people": 3},
                {"id": "inside", "start": 10, "end": 11, "people": 3},
                {"id": "partial-before", "start": 8, "end": 10, "people": 3},
                {"id": "contains", "start": 8, "end": 14, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "base", "room": "small", "reason": None},
                    {"id": "partial-after", "room": None, "reason": "no_room"},
                    {"id": "inside", "room": None, "reason": "no_room"},
                    {"id": "partial-before", "room": None, "reason": "no_room"},
                    {"id": "contains", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_smallest_suitable_room_is_selected(self):
        data = {
            "rooms": [
                {"id": "large", "seats": 10},
                {"id": "medium", "seats": 6},
                {"id": "small", "seats": 4},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 5}],
        }

        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "medium", "reason": None}]},
        )

    def test_tie_selects_earlier_room_in_list(self):
        data = {
            "rooms": [
                {"id": "first", "seats": 6},
                {"id": "second", "seats": 6},
                {"id": "large", "seats": 10},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 4}],
        }

        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "first", "reason": None}]},
        )

    def test_tie_uses_next_room_when_earlier_is_occupied(self):
        data = {
            "rooms": [
                {"id": "first", "seats": 4},
                {"id": "second", "seats": 4},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 10, "end": 12, "people": 2},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "first", "reason": None},
                    {"id": "r2", "room": "second", "reason": None},
                ]
            },
        )

    def test_overlapping_requests_may_use_different_rooms(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "big", "seats": 8},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 10, "end": 12, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "big", "reason": None},
                ]
            },
        )

    def test_next_smallest_available_room_is_selected_when_smallest_occupied(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "medium", "seats": 6},
                {"id": "large", "seats": 8},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 10, "end": 12, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "medium", "reason": None},
                ]
            },
        )

    def test_no_room_when_all_suitable_rooms_are_occupied(self):
        data = {
            "rooms": [
                {"id": "too-small", "seats": 2},
                {"id": "suitable", "seats": 4},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 4},
                {"id": "r2", "start": 10, "end": 12, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "suitable", "reason": None},
                    {"id": "r2", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_requests_are_processed_in_list_order(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "big", "seats": 6},
            ],
            "requests": [
                {"id": "first", "start": 9, "end": 11, "people": 4},
                {"id": "second", "start": 10, "end": 12, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "first", "room": "small", "reason": None},
                    {"id": "second", "room": "big", "reason": None},
                ]
            },
        )

    def test_rejected_request_does_not_occupy_room(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "invalid", "start": 11, "end": 9, "people": 3},
                {"id": "valid", "start": 9, "end": 11, "people": 3},
            ],
        }

        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "invalid", "room": None, "reason": "bad_time"},
                    {"id": "valid", "room": "small", "reason": None},
                ]
            },
        )

    def test_empty_requests(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [],
        }

        self.assertEqual(solve(data), {"bookings": []})

    def test_no_rooms_means_too_big(self):
        data = {
            "rooms": [],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 1}],
        }

        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "too_big"}]},
        )


if __name__ == "__main__":
    unittest.main()
<<<
