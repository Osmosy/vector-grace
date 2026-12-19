"""Синтетическая формализация «модели C» — написана для демонстрации, а не получена от модели."""
from datetime import datetime, time

READING = "просрочена, если ПОДАЧА строго позже действующего срока (с продлением); срок-дата — конец дня в поясе срока"


def reject(case: dict, tz) -> bool:
    raw = case.get("deadline_extended_to") or case.get("deadline")
    if raw is None:
        return False
    d = datetime.fromisoformat(raw)
    if len(raw) == 10:
        d = datetime.combine(d.date(), time(23, 59, 59, 999999))
    if d.tzinfo is None:
        d = d.replace(tzinfo=tz)
    return datetime.fromisoformat(case["submitted_at"]) > d
