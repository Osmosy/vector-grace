def solve(data: dict) -> dict:
    rooms, taken, out = list(data["rooms"]), {}, []
    for r in data["requests"]:
        room, reason = None, None
        start, end, people = r.get("start"), r.get("end"), r.get("people")
        if not all(isinstance(x, int) for x in (start, end, people)) or people < 1:
            reason = "bad_request"
        elif end <= start:
            reason = "bad_time"
        else:
            fit = [x for x in rooms if x["seats"] >= people]
            free = [x for x in fit if all(end <= s or start >= e for s, e in taken.get(x["id"], []))]
            if not fit:
                reason = "too_big"
            elif not free:
                reason = "no_room"
            else:
                room = min(free, key=lambda x: x["seats"])["id"]
                taken.setdefault(room, []).append((start, end))
        out.append({"id": r.get("id"), "room": room, "reason": reason})
    return {"bookings": out}
