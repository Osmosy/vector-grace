<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 484, "completion_tokens": 2515, "total_tokens": 2999, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0013301, "allowance": 0.0013301, "tokens": {"input": 484, "output": 2515, "reasoning": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasicBooking(unittest.TestCase):
    def test_single_request_single_room(self):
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

    def test_no_rooms(self):
        data = {"rooms": [], "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}]}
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

    def test_bad_time_checked_before_too_big(self):
        data = {
            "rooms": [{"id": "small", "seats": 2}],
            "requests": [{"id": "r1", "start": 11, "end": 9, "people": 10}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )


class TestTooBig(unittest.TestCase):
    def test_too_big_single_room(self):
        data = {
            "rooms": [{"id": "small", "seats": 2}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "too_big"}]},
        )

    def test_too_big_no_room_at_all(self):
        data = {"rooms": [], "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}]}
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "too_big"}]},
        )

    def test_exactly_fits(self):
        data = {
            "rooms": [{"id": "small", "seats": 3}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )


class TestNoOverlap(unittest.TestCase):
    def test_back_to_back_allowed(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 11, "end": 13, "people": 3},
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

    def test_overlap_rejected(self):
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

    def test_second_fits_other_room(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 2},
                {"id": "big", "seats": 6},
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
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "big", "reason": None},
                ]
            },
        )

    def test_containment_overlap(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 17, "people": 3},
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


class TestRoomChoice(unittest.TestCase):
    def test_smallest_suitable_room(self):
        data = {
            "rooms": [
                {"id": "big", "seats": 10},
                {"id": "small", "seats": 4},
                {"id": "mid", "seats": 6},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_tie_broken_by_order(self):
        data = {
            "rooms": [
                {"id": "second", "seats": 5},
                {"id": "first", "seats": 5},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "second", "reason": None}]},
        )

    def test_smallest_free_when_smallest_busy(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "mid", "seats": 6},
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
                    {"id": "r2", "room": "mid", "reason": None},
                ]
            },
        )


class TestNoRoom(unittest.TestCase):
    def test_all_suitable_busy(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "mid", "seats": 6},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 10, "end": 12, "people": 3},
                {"id": "r3", "start": 10, "end": 12, "people": 3},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "small", "reason": None},
                    {"id": "r2", "room": "mid", "reason": None},
                    {"id": "r3", "room": None, "reason": "no_room"},
                ]
            },
        )

    def test_too_big_takes_priority_over_no_room(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 3},
                {"id": "r2", "start": 10, "end": 12, "people": 100},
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


class TestOrderPreserved(unittest.TestCase):
    def test_mixed_results_in_order(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "big", "seats": 8},
            ],
            "requests": [
                {"id": "a", "start": 9, "end": 10, "people": 2},
                {"id": "b", "start": 9, "end": 10, "people": 50},
                {"id": "c", "start": 10, "end": 9, "people": 2},
                {"id": "d", "start": 9, "end": 10, "people": 2},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "a", "room": "small", "reason": None},
                    {"id": "b", "room": None, "reason": "too_big"},
                    {"id": "c", "room": None, "reason": "bad_time"},
                    {"id": "d", "room": "big", "reason": None},
                ]
            },
        )
>>>

