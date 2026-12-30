# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.DECISION</log-codes>
# </module-contract>
from src.log import emit


def _overlaps(a_start, a_end, b_start, b_end):
    return a_start < b_end and b_start < a_end


def solve(data: dict) -> dict:
    rooms = list(data.get("rooms", []))
    requests = list(data.get("requests", []))

    occupancy = {room["id"]: [] for room in rooms}
    bookings = []

    for index, req in enumerate(requests, 1):
        request_id = req["id"]
        start = req["start"]
        end = req["end"]
        people = req["people"]

        time_valid = end > start

        suitable = [
            (room_index, room)
            for room_index, room in enumerate(rooms)
            if room["seats"] >= people
        ]
        suitable_total_count = len(suitable)
        fits_any_room = suitable_total_count > 0

        if time_valid:
            free_rooms = [
                (room_index, room)
                for room_index, room in suitable
                if not any(
                    _overlaps(start, end, booked_start, booked_end)
                    for booked_start, booked_end in occupancy[room["id"]]
                )
            ]
        else:
            free_rooms = []

        suitable_free_count = len(free_rooms)

        reason = None
        room_id = None
        overlap_count = 0
        touching_existing = False
        candidate_rank = None
        best_tie_count = 0

        if not time_valid:
            reason = "bad_time"
        elif not fits_any_room:
            reason = "too_big"
        elif suitable_free_count == 0:
            reason = "no_room"
        else:
            free_rooms.sort(key=lambda item: (item[1]["seats"], item[0]))
            chosen_index, chosen = free_rooms[0]
            room_id = chosen["id"]

            candidate_rank = 1
            best_seats = chosen["seats"]
            best_tie_count = sum(
                1 for _, room in free_rooms if room["seats"] == best_seats
            )

            existing = occupancy[room_id]
            overlap_count = sum(
                1
                for booked_start, booked_end in existing
                if _overlaps(start, end, booked_start, booked_end)
            )
            touching_existing = any(
                booked_end == start or booked_start == end
                for booked_start, booked_end in existing
            )

            existing.append((start, end))

        if reason is None:
            outcome = "booked"
            bookings.append(
                {
                    "id": request_id,
                    "room": room_id,
                    "reason": None,
                }
            )
            req_tags = ["REQ-0003", "REQ-0004"]
        else:
            outcome = "rejected"
            bookings.append(
                {
                    "id": request_id,
                    "room": None,
                    "reason": reason,
                }
            )
            if reason == "bad_time":
                req_tags = ["REQ-0001"]
            elif reason == "too_big":
                req_tags = ["REQ-0002"]
            else:
                req_tags = ["REQ-0005"]

        detail = {
            "request_id": request_id,
            "start": start,
            "end": end,
            "people": people,
            "time_valid": time_valid,
            "fits_any_room": fits_any_room,
            "suitable_total_count": suitable_total_count,
            "suitable_free_count": suitable_free_count,
            "outcome": outcome,
            "reason": reason,
            "room": room_id,
            "overlap_count": overlap_count,
            "touching_existing": touching_existing,
            "candidate_rank": candidate_rank,
            "best_tie_count": best_tie_count,
        }

        emit(
            "M-APP",
            "APP.DECISION",
            f"c-{index}",
            level="INFO",
            req=req_tags,
            detail=detail,
        )

    return {"bookings": bookings}
