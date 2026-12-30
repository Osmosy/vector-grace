# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи booking</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes></log-codes>
# </module-contract>
"""Распределение заявок по переговорным комнатам."""

from typing import Dict, List, Optional


def _overlaps(s1: int, e1: int, s2: int, e2: int) -> bool:
    """Пересечение интервалов; встык (e1 == s2) не считается пересечением."""
    return s1 < e2 and s2 < e1


def _reason_for_rejection(
    request: Dict,
    rooms: List[Dict],
    bookings_by_room: Dict[str, List[Dict]],
) -> Optional[str]:
    """Возвращает причину отказа или None, если заявку можно разместить."""
    start = request["start"]
    end = request["end"]
    people = request["people"]

    if end <= start:
        return "bad_time"

    fitting = [r for r in rooms if r["seats"] >= people]

    if not fitting:
        return "too_big"

    free_fitting = []
    for room in fitting:
        busy = any(
            _overlaps(start, end, b["start"], b["end"])
            for b in bookings_by_room.get(room["id"], [])
        )
        if not busy:
            free_fitting.append(room)

    if not free_fitting:
        return "no_room"

    # REQ-0004: минимум мест, при равенстве — раньше в списке
    best = min(free_fitting, key=lambda r: (r["seats"], rooms.index(r)))
    bookings_by_room.setdefault(best["id"], []).append(
        {"start": start, "end": end}
    )
    request["_assigned_room"] = best["id"]
    return None


def solve(data: dict) -> dict:
    rooms: List[Dict] = data.get("rooms", [])
    requests: List[Dict] = data.get("requests", [])

    bookings_by_room: Dict[str, List[Dict]] = {}
    bookings: List[Dict] = []

    for request in requests:
        reason = _reason_for_rejection(request, rooms, bookings_by_room)
        if reason is None:
            bookings.append(
                {
                    "id": request["id"],
                    "room": request.pop("_assigned_room"),
                    "reason": None,
                }
            )
        else:
            bookings.append(
                {"id": request["id"], "room": None, "reason": reason}
            )

    return {"bookings": bookings}
