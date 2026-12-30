<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 535, "completion_tokens": 4562, "total_tokens": 5097, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 2119}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00281745, "allowance": 0.00169047, "tokens": {"input": 535, "output": 4562, "reasoning": 2119, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestTimeValidation(unittest.TestCase):
    def test_equal_start_and_end_is_bad_time(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 10, "end": 10, "people": 2}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_end_before_start_is_bad_time(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 12, "end": 9, "people": 2}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_bad_time_takes_priority_over_too_big(self):
        data = {
            "rooms": [{"id": "tiny", "seats": 2}],
            "requests": [{"id": "r1", "start": 10, "end": 9, "people": 10}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )


class TestCapacityValidation(unittest.TestCase):
    def test_request_too_big_for_every_room(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "medium", "seats": 6},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 7}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "too_big"}]},
        )

    def test_too_big_takes_priority_over_no_room(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 4},
                {"id": "r2", "start": 9, "end": 10, "people": 5},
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

    def test_exact_capacity_is_accepted(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 4}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )


class TestRoomSelection(unittest.TestCase):
    def test_smallest_suitable_room_is_selected(self):
        data = {
            "rooms": [
                {"id": "large", "seats": 10},
                {"id": "small", "seats": 4},
                {"id": "medium", "seats": 6},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_equal_capacity_uses_earlier_room(self):
        data = {
            "rooms": [
                {"id": "first", "seats": 4},
                {"id": "second", "seats": 4},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 4}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "first", "reason": None}]},
        )

    def test_occupied_smallest_room_falls_back_to_next_suitable(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "medium", "seats": 6},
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

    def test_equal_capacity_tie_falls_back_to_second_free_room(self):
        data = {
            "rooms": [
                {"id": "first", "seats": 4},
                {"id": "second", "seats": 4},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 4},
                {"id": "r2", "start": 10, "end": 12, "people": 4},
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


class TestOverlapRules(unittest.TestCase):
    def test_overlapping_request_gets_no_room_when_only_suitable_room_is_busy(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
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
                    {"id": "r2", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_identical_intervals_conflict(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 9, "end": 11, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_adjacent_intervals_can_reuse_same_room(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 11, "end": 13, "people": 2},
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

    def test_no_room_when_all_fitting_rooms_are_busy(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "medium", "seats": 6},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 12, "people": 3},
                {"id": "r2", "start": 9, "end": 12, "people": 3},
                {"id": "r3", "start": 10, "end": 11, "people": 3},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "medium", "reason": None},
                    {"id": "r3", "room": None, "reason": "no_room"},
                ]
            },
        )


class TestProcessingOrderAndOutput(unittest.TestCase):
    def test_requests_are_processed_in_order_and_results_preserve_order(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "accepted-first", "start": 9, "end": 11, "people": 3},
                {"id": "rejected-overlap", "start": 10, "end": 12, "people": 3},
                {"id": "accepted-adjacent", "start": 11, "end": 13, "people": 3},
                {"id": "rejected-size", "start": 13, "end": 14, "people": 5},
                {"id": "rejected-time", "start": 15, "end": 15, "people": 1},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "accepted-first", "room": "small", "reason": None},
                    {"id": "rejected-overlap", "room": None, "reason": "no_room"},
                    {"id": "accepted-adjacent", "room": "small", "reason": None},
                    {"id": "rejected-size", "room": None, "reason": "too_big"},
                    {"id": "rejected-time", "room": None, "reason": "bad_time"},
                ]
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
