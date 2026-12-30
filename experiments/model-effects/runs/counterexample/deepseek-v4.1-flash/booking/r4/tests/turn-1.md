<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 484, "completion_tokens": 2399, "total_tokens": 2883, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0012721, "allowance": 0.0012721, "tokens": {"input": 484, "output": 2399, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class BasicTests(unittest.TestCase):
    def test_simple_booking(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_empty_input(self):
        self.assertEqual(solve({"rooms": [], "requests": []}), {"bookings": []})

    def test_no_rooms(self):
        data = {
            "rooms": [],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 2}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "no_room"}]},
        )


class BadTimeTests(unittest.TestCase):
    def test_end_equals_start(self):
        data = {
            "rooms": [{"id": "r", "seats": 5}],
            "requests": [{"id": "r1", "start": 9, "end": 9, "people": 2}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_end_before_start(self):
        data = {
            "rooms": [{"id": "r", "seats": 5}],
            "requests": [{"id": "r1", "start": 11, "end": 9, "people": 2}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_bad_time_checked_before_too_big(self):
        data = {
            "rooms": [{"id": "r", "seats": 2}],
            "requests": [{"id": "r1", "start": 9, "end": 9, "people": 10}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )


class TooBigTests(unittest.TestCase):
    def test_people_exceed_all_rooms(self):
        data = {
            "rooms": [{"id": "a", "seats": 3}, {"id": "b", "seats": 5}],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 6}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "too_big"}]},
        )

    def test_exact_capacity_ok(self):
        data = {
            "rooms": [{"id": "a", "seats": 3}],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "a", "reason": None}]},
        )

    def test_too_big_before_no_room(self):
        data = {
            "rooms": [{"id": "a", "seats": 3}],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 10},
                {"id": "r2", "start": 9, "end": 10, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": None, "reason": "too_big"},
                    {"id": "r2", "room": "a", "reason": None},
                ]
            },
        )


class OverlapTests(unittest.TestCase):
    def test_full_overlap_rejected(self):
        data = {
            "rooms": [{"id": "a", "seats": 5}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 10, "end": 12, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "a", "reason": None},
                    {"id": "r2", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_back_to_back_allowed(self):
        data = {
            "rooms": [{"id": "a", "seats": 5}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 11, "end": 13, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "a", "reason": None},
                    {"id": "r2", "room": "a", "reason": None},
                ]
            },
        )

    def test_contained_interval_rejected(self):
        data = {
            "rooms": [{"id": "a", "seats": 5}],
            "requests": [
                {"id": "r1", "start": 9, "end": 17, "people": 2},
                {"id": "r2", "start": 10, "end": 12, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "a", "reason": None},
                    {"id": "r2", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_touching_start_of_existing(self):
        data = {
            "rooms": [{"id": "a", "seats": 5}],
            "requests": [
                {"id": "r1", "start": 11, "end": 13, "people": 2},
                {"id": "r2", "start": 9, "end": 11, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "a", "reason": None},
                    {"id": "r2", "room": "a", "reason": None},
                ]
            },
        )


class RoomChoiceTests(unittest.TestCase):
    def test_smallest_fitting_room_chosen(self):
        data = {
            "rooms": [
                {"id": "big", "seats": 10},
                {"id": "small", "seats": 4},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_tie_broken_by_list_order(self):
        data = {
            "rooms": [
                {"id": "first", "seats": 5},
                {"id": "second", "seats": 5},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "first", "reason": None}]},
        )

    def test_smallest_avoids_conflict(self):
        data = {
            "rooms": [
                {"id": "big", "seats": 10},
                {"id": "small", "seats": 4},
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


class MixedTests(unittest.TestCase):
    def test_reason_priority_bad_time_first(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [{"id": "r1", "start": 10, "end": 8, "people": 100}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_multiple_rooms_different_slots(self):
        data = {
            "rooms": [
                {"id": "a", "seats": 4},
                {"id": "b", "seats": 6},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 12, "people": 2},
                {"id": "r2", "start": 10, "end": 11, "people": 5},
                {"id": "r3", "start": 9, "end": 10, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "a", "reason": None},
                    {"id": "r2", "room": "b", "reason": None},
                    {"id": "r3", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_rejected_request_does_not_block(self):
        data = {
            "rooms": [{"id": "a", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 9, "people": 2},
                {"id": "r2", "start": 9, "end": 10, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": None, "reason": "bad_time"},
                    {"id": "r2", "room": "a", "reason": None},
                ]
            },
        )


if __name__ == "__main__":
    unittest.main()
>>>
```
