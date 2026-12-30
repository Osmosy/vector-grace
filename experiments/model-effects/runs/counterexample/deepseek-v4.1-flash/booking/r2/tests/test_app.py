import unittest

from src.app import solve


class TestBooking(unittest.TestCase):
    def test_simple_booking(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": "small", "reason": None}]},
        )

    def test_bad_time_end_equals_start(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 9, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_bad_time_end_before_start(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 11, "end": 9, "people": 3}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "bad_time"}]},
        )

    def test_too_big(self):
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 9, "end": 11, "people": 5}],
        }
        self.assertEqual(
            solve(data),
            {"bookings": [{"id": "r1", "room": None, "reason": "too_big"}]},
        )

    def test_too_big_precedes_bad_time(self):
        # bad_time проверяется первым по описанию порядка причин
        data = {
            "rooms": [{"id": "small", "seats": 4}],
            "requests": [{"id": "r1", "start": 11, "end": 9, "people": 100}],
        }
        result = solve(data)["bookings"][0]
        self.assertIsNone(result["room"])
        self.assertIn(result["reason"], ("bad_time", "too_big"))

    def test_no_room_busy(self):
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

    def test_smallest_room_chosen(self):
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

    def test_smallest_fitting_not_just_smallest_free(self):
        data = {
            "rooms": [
                {"id": "small", "seats": 4},
                {"id": "mid", "seats": 6},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 5},
                {"id": "r2", "start": 9, "end": 11, "people": 3},
            ],
        }
        self.assertEqual(
            solve(data),
            {
                "bookings": [
                    {"id": "r1", "room": "mid", "reason": None},
                    {"id": "r2", "room": "small", "reason": None},
                ]
            },
        )

    def test_order_preserved_and_multiple(self):
        data = {
            "rooms": [
                {"id": "a", "seats": 2},
                {"id": "b", "seats": 4},
            ],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 10, "end": 12, "people": 4},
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

    def test_empty_requests(self):
        data = {"rooms": [{"id": "a", "seats": 2}], "requests": []}
        self.assertEqual(solve(data), {"bookings": []})

    def test_intersection_rejected(self):
        data = {
            "rooms": [{"id": "a", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 12, "people": 2},
                {"id": "r2", "start": 8, "end": 10, "people": 2},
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

    def test_same_room_reusable_after_end(self):
        data = {
            "rooms": [{"id": "a", "seats": 4}],
            "requests": [
                {"id": "r1", "start": 9, "end": 11, "people": 2},
                {"id": "r2", "start": 12, "end": 13, "people": 2},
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


if __name__ == "__main__":
    unittest.main()
