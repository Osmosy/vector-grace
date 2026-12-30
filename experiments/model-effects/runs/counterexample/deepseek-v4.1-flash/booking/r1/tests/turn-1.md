<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 484, "completion_tokens": 1999, "total_tokens": 2483, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 3}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0010721, "allowance": 0.0010721, "tokens": {"input": 484, "output": 1999, "reasoning": 3, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE tests/test_app.py
import unittest

from src.app import solve


class TestBasic(unittest.TestCase):
    def test_example(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        result = solve(data)
        self.assertEqual(
            result,
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_empty_requests(self):
        result = solve({"rooms": [{"id": "a", "seats": 2}], "requests": []})
        self.assertEqual(result, {"bookings": []})

    def test_no_rooms(self):
        data = {
            "rooms": [],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 1}],
        }
        result = solve(data)
        self.assertEqual(
            result,
            {"bookings": [{"id": "r1", "room": None, "reason": "no_room"}]},
        )


class TestBadTime(unittest.TestCase):
    def test_end_equals_start(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [{"id": "r1", "start": 9, "end": 9, "people": 1}],
        }
        result = solve(data)
        self.assertEqual(
            result["bookings"][0],
            {"id": "r1", "room": None, "reason": "bad_time"},
        )

    def test_end_before_start(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [{"id": "r1", "start": 11, "end": 9, "people": 1}],
        }
        result = solve(data)
        self.assertEqual(
            result["bookings"][0],
            {"id": "r1", "room": None, "reason": "bad_time"},
        )


class TestTooBig(unittest.TestCase):
    def test_too_big(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 3}],
        }
        result = solve(data)
        self.assertEqual(
            result["bookings"][0],
            {"id": "r1", "room": None, "reason": "too_big"},
        )


class TestOverlap(unittest.TestCase):
    def test_overlap_rejected(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 1},
                {"id": "r2", "start": 10, "end": 12, "people": 1},
            ],
        }
        result = solve(data)
        self.assertEqual(
            result["bookings"][1],
            {"id": "r2", "room": None, "reason": "no_room"},
        )

    def test_back_to_back_allowed(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 1},
                {"id": "r2", "start": 11, "end": 13, "people": 1},
            ],
        }
        result = solve(data)
        self.assertEqual(result["bookings"][1]["room"], "a")
        self.assertIsNone(result["bookings"][1]["reason"])

    def test_containment_overlap(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [
                {"id": "r1", "start": 9, "end": 13, "people": 1},
                {"id": "r2", "start": 10, "end": 12, "people": 1},
            ],
        }
        result = solve(data)
        self.assertEqual(
            result["bookings"][1],
            {"id": "r2", "room": None, "reason": "no_room"},
        )


class TestRoomChoice(unittest.TestCase):
    def test_smallest_fits(self):
        data = {
            "rooms": [
                {"id": "big", "seats": 10},
                {"id": "small", "seats": 4},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 3}],
        }
        result = solve(data)
        self.assertEqual(result["bookings"][0]["room"], "small")

    def test_tie_earlier_in_list(self):
        data = {
            "rooms": [
                {"id": "b", "seats": 5},
                {"id": "a", "seats": 5},
            ],
            "requests": [{"id": "r1", "start": 9, "end": 10, "people": 3}],
        }
        result = solve(data)
        self.assertEqual(result["bookings"][0]["room"], "b")

    def test_smallest_free_when_smallest_busy(self):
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
        result = solve(data)
        self.assertEqual(result["bookings"][0]["room"], "small")
        self.assertEqual(result["bookings"][1]["room"], "big")


class TestReasonPriority(unittest.TestCase):
    def test_bad_time_before_too_big(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [{"id": "r1", "start": 11, "end": 9, "people": 10}],
        }
        result = solve(data)
        self.assertEqual(result["bookings"][0]["reason"], "bad_time")

    def test_too_big_before_no_room(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 1},
                {"id": "r2", "start": 9, "end": 11, "people": 10},
            ],
        }
        result = solve(data)
        self.assertEqual(result["bookings"][1]["reason"], "too_big")


class TestOrder(unittest.TestCase):
    def test_bookings_in_request_order(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 1},
                {"id": "r2", "start": 12, "end": 13, "people": 1},
                {"id": "r3", "start": 9, "end": 10, "people": 1},
            ],
        }
        result = solve(data)
        self.assertEqual(
            [b["id"] for b in result["bookings"]], ["r1", "r2", "r3"]
        )
        self.assertEqual(result["bookings"][2]["room"], None)

    def test_same_request_processed_first_wins(self):
        data = {
            "rooms": [{"id": "a", "seats": 2}],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 1},
                {"id": "r2", "start": 9, "end": 10, "people": 1},
            ],
        }
        result = solve(data)
        self.assertEqual(result["bookings"][0]["room"], "a")
        self.assertEqual(result["bookings"][1]["room"], None)
        self.assertEqual(result["bookings"][1]["reason"], "no_room")


class TestIndependentRooms(unittest.TestCase):
    def test_two_rooms_independent(self):
        data = {
            "rooms": [
                {"id": "a", "seats": 2},
                {"id": "b", "seats": 2},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 10, "people": 1},
                {"id": "r2", "start": 9, "end": 10, "people": 1},
            ],
        }
        result = solve(data)
        self.assertEqual(result["bookings"][0]["room"], "a")
        self.assertEqual(result["bookings"][1]["room"], "b")
>>>

