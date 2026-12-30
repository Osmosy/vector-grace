def solve(data: dict) -> dict:
    by_day, bad = {}, []
    for n, r in enumerate(data["records"]):
        if r["to"] <= r["from"]:
            bad.append(n)
            continue
        days = by_day.setdefault(r["who"], {})
        days[r["day"]] = days.get(r["day"], 0) + r["to"] - r["from"]
    return {"people": {w: {"hours": sum(d.values()), "overtime": sum(max(0, h - data["norm"]) for h in d.values()), "days": len(d)}
                       for w, d in by_day.items()}, "bad": bad}
