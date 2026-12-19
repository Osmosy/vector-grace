"""Синтетическая формализация «модели B» — написана для демонстрации, а не получена от модели."""
from datetime import datetime

READING = "просрочена, если ПОДАЧА не раньше срока (включая равенство); время сравнивается по циферблату без поясов"


def reject(case: dict, tz) -> bool:
    if case.get("deadline") is None:
        return False
    d = datetime.fromisoformat(case["deadline"]).replace(tzinfo=None)
    s = datetime.fromisoformat(case["submitted_at"]).replace(tzinfo=None)
    return s >= d
