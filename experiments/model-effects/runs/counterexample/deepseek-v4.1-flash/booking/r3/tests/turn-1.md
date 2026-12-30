<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 484, "completion_tokens": 2600, "total_tokens": 3084, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0013726, "allowance": 0.0013726, "tokens": {"input": 484, "output": 2600, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasicBooking(unittest.TestCase):
    def test_single_booking(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_empty_requests(self):
        data = {"rooms": [{"id": "small", "seats": 4}], "requests": []}
        self.assertEqual(solve(data), {"bookings": []})

    def test_empty_rooms(self):
        data = {
            "rooms": [],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "no_room"}]},
        )


class TestBadTime(unittest.TestCase):
    def test_end_equals_start(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 9, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_end_before_start(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 11, "end": 9, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_bad_time_takes_priority_over_too_big(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 11, "end": 9, "people": 100}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )


class TestTooBig(unittest.TestCase):
    def test_too_big(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 5}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "too_big"}]},
        )

    def test_exact_fit_is_ok(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 4}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )


class TestOverlap(unittest.TestCase):
    def setUp(self):
        self.rooms = [{"id": "small", "seats": 4}]

    def test_adjacent_is_allowed(self):
        data = {
            "rooms": self.rooms,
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

    def test_full_overlap(self):
        data = {
            "rooms": self.rooms,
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

    def test_partial_overlap(self):
        data = {
            "rooms": self.rooms,
            "requests": [
                {"id": "r1", "start": 9, "end": 12, "people": 2},
                {"id": "r2", "start": 11, "end": 13, "people": 2},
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

    def test_inside_overlap(self):
        data = {
            "rooms": self.rooms,
            "requests": [
                {"id": "r1", "start": 9, "end": 14, "people": 2},
                {"id": "r2", "start": 10, "end": 12, "people": 2},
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


class TestRoomChoice(unittest.TestCase):
    def test_smallest_room_wins(self):
        data = {
            "rooms": [
                {"id": "big", "seats": 10},
                {"id": "small", "seats": 4},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_tie_earlier_in_list(self):
        data = {
            "rooms": [
                {"id": "a", "seats": 4},
                {"id": "b", "seats": 4},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "a", "reason": None}]},
        )

    def test_smallest_fits_but_occupied_falls_to_next(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "big", "seats": 10},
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

    def test_people_limit_respected_when_choosing(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 2},
                {"id": "big", "seats": 10},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 5}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "big", "reason": None}]},
        )


class TestPriorityOfReasons(unittest.TestCase):
    def test_too_big_beats_no_room(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 9, "end": 11, "people": 10},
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


class TestMixedScenarios(unittest.TestCase):
    def test_multiple_rooms_and_requests(self):
        data = {
            "rooms": [
                {"id": "a", "seats": 4},
                {"id": "b", "seats": 8},
                {"id": "c", "seats": 20},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 9, "end": 11, "people": 5},
                {"id": "r3", "start": 10, "end": 12, "people": 3},
                {"id": "r4", "start": 8, "end": 10, "people": 30},
                {"id": "r5", "start": 12, "end": 12, "people": 3},
                {"id": "r6", "start": 11, "end": 13, "people": 3},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "a", "reason": None},
                    {"id": "r2", "room": "b", "reason": None},
                    {"id": "r3", "room": "c", "reason": None},
                    {"id": "r4", "room": None, "reason": "too_big"},
                    {"id": "r5", "room": None, "reason": "bad_time"},
                    {"id": "r6", "room": "a", "reason": None},
                ]
            },
        )

    def test_room_freed_after_end(self):
        data = {
            "rooms": [{"id": "a", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 2},
                {"id": "r2", "start": 10, "end": 11, "people": 2},
                {"id": "r3", "start": 11, "end": 12, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "a", "reason": None},
                    {"id": "r2", "room": "a", "reason": None},
                    {"id": "r3", "room": "a", "reason": None},
                ]
            },
        )
>>>
```
