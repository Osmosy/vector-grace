"""Синтетическая формализация «модели A» — написана для демонстрации, а не получена от модели."""
from datetime import datetime, timedelta, timezone

READING = "просрочена, если ОБРАБОТКА позже срока; срок-дата — начало дня; продление не учитывается"


def _deadline(s, tz):
    if s is None:
        return None
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=tz)


def reject(case: dict, tz) -> bool:
    d = _deadline(case.get("deadline"), tz)
    return d is not None and datetime.fromisoformat(case["processed_at"]) > d
