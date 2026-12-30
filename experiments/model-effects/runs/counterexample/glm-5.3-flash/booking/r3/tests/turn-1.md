<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 535, "completion_tokens": 6142, "total_tokens": 6677, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 384, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 3773, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.003709, "allowance": 0.0022254, "tokens": {"input": 151, "output": 6142, "reasoning": 3773, "cache_read": 384, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestRequestValidation(unittest.TestCase):
    def test_end_equal_to_start_is_bad_time(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 10, "end": 10, "people": 2}],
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

    def test_end_before_start_is_bad_time(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 12, "end": 9, "people": 2}],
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

    def test_bad_time_has_priority_over_too_big(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 11, "end": 11, "people": 100}],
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

    def test_people_exceeding_all_rooms_is_too_big(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 2},
                {"id": "medium", "seats": 4},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 5}],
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

    def test_people_equal_to_room_capacity_fits(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 4}],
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

    def test_request_with_no_rooms_is_too_big(self):
        data = {
            "rooms": [],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 1}],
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


class TestTimeConflicts(unittest.TestCase):
    def test_overlapping_request_is_rejected_and_adjacent_requests_are_allowed(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 10, "end": 12, "people": 2},
                {"id": "r3", "start": 11, "end": 12, "people": 2},
                {"id": "r4", "start": 8, "end": 9, "people": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": None, "reason": "no_room"},
                    {"id": "r3", "room": "small", "reason": None},
                    {"id": "r4", "room": "small", "reason": None},
                ]
            },
        )

    def test_requests_are_processed_in_input_order_not_by_time(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "first", "start": 10, "end": 12, "people": 2},
                {"id": "second", "start": 9, "end": 11, "people": 2},
                {"id": "third", "start": 8, "end": 10, "people": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "first", "room": "small", "reason": None},
                    {"id": "second", "room": None, "reason": "no_room"},
                    {"id": "third", "room": "small", "reason": None},
                ]
            },
        )

    def test_no_room_when_only_unsuitable_room_is_free(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 2},
                {"id": "large", "seats": 4},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 3},
                {"id": "r2", "start": 9, "end": 10, "people": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "large", "reason": None},
                    {"id": "r2", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_too_big_has_priority_when_suitable_rooms_are_also_occupied(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 2},
                {"id": "r2", "start": 9, "end": 10, "people": 5},
                {"id": "r3", "start": 10, "end": 11, "people": 5},
                {"id": "r4", "start": 9, "end": 10, "people": 2},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": None, "reason": "too_big"},
                    {"id": "r3", "room": None, "reason": "too_big"},
                    {"id": "r4", "room": None, "reason": "no_room"},
                ]
            },
        )


class TestRoomSelection(unittest.TestCase):
    def test_smallest_suitable_room_then_earlier_in_list(self):
        data = {
            "rooms": [
                {"id": "large", "seats": 8},
                {"id": "tie_first", "seats": 4},
                {"id": "tiny", "seats": 2},
                {"id": "tie_second", "seats": 4},
                {"id": "middle", "seats": 6},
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
                    {"id": "r1", "room": "tie_first", "reason": None},
                    {"id": "r2", "room": "tie_second", "reason": None},
                    {"id": "r3", "room": "middle", "reason": None},
                    {"id": "r4", "room": "large", "reason": None},
                    {"id": "r5", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_next_smallest_room_is_used_when_preferred_room_is_occupied(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "medium", "seats": 6},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 3},
                {"id": "r2", "start": 9, "end": 10, "people": 3},
                {"id": "r3", "start": 10, "end": 11, "people": 3},
            ],
        }

        result = solve(data)

        self.assertEqual(
            result,
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "medium", "reason": None},
                    {"id": "r3", "room": "small", "reason": None},
                ]
            },
        )


class TestOutputContract(unittest.TestCase):
    def test_empty_requests_return_empty_bookings(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [],
        }

        result = solve(data)

        self.assertEqual(result, {"bookings": []})


if __name__ == "__main__":
    unittest.main()
>>>
