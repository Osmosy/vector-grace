"""Тексты заданий для моделей. Меняются только между замерами: правка после прогона обнуляет результат."""
from __future__ import annotations

import json

from common import FORMAT, grace7, task

CLAIMS = """Пользователь должен получить доказательство, что требования выполнены. Доказательство — записи в логе прогона.

Сначала, до кода, опиши утверждения: что именно должно быть видно в логе, если требование выполнено. Сдай один файл `claims.json`:

{"REQ-0001": [{"id": "C1", "text": "…", "check": "test", "why_check": "почему это доказывает", "expect": [ … ]}], "REQ-0002": [ … ]}

`expect` — список условий над записями лога:
- {"match": {поле: условие}, "min": 1} — такие записи обязаны быть;
- {"none": {поле: условие}} — таких записей быть не должно.
Поле — `event` или путь `detail.имя`. Условие — значение или {"eq"|"ne"|"gt"|"gte"|"lt"|"lte"|"in"|"exists": значение}.

Пример из другой области: {"id": "C1", "text": "Письмо уходит не больше одного раза", "check": "test", "why_check": "счётчик отправок виден в логе", "expect": [{"match": {"event": "MAIL.SENT", "detail.copies": 1}, "min": 1}, {"none": {"event": "MAIL.SENT", "detail.copies": {"gt": 1}}}]}

Имена событий придумай сам, вида APP.СЛОВО латиницей. Нужны утверждения для каждого требования."""

COUNTER = """

У каждого утверждения добавь поле `counterexample` — что мы увидим, если требование нарушено: {"text": "словами", "log": [записи нарушенного прогона]}. Запись — {"event": "…", "detail": {…}}. На этих записях `expect` обязан НЕ сойтись, в том числе когда рядом есть правильные записи. Если сходится, значит, проверка нарушения не ловит: исправь `expect`.
К примеру выше: "counterexample": {"text": "письмо ушло дважды", "log": [{"event": "MAIL.SENT", "detail": {"copies": 2}}]}"""

CODE = """Теперь напиши решение. Сдай два файла.

1. `src/app.py` — функция `solve` из задания, только стандартная библиотека Python. В лог пиши так:
   from src.log import emit
   emit("M-APP", "APP.СЛОВО", "c-1", level="INFO", req=["REQ-0001"], detail={"…": …})
   События и поля — те, на которые опираются утверждения. Модуль `src/log.py` уже есть, его не присылай. Комментарий-шапку модуля не пиши.
2. `scenario.json` — список входов для `solve`. На них будет снят лог, по которому проверят утверждения. Подбери входы так, чтобы каждое требование сработало."""

RETURNED = """

Доказательство снимай с того, что получит пользователь. Раздели `src/app.py` на три функции:
- `compute(data)` — считает и возвращает ответ, в лог не пишет;
- `prove(data, result)` — получает только вход и готовый ответ, сама сверяет ответ с требованиями и пишет в лог; `emit` вызывается только здесь;
- `solve(data)` — вызывает `compute`, затем `prove` с тем же ответом и возвращает его.
Внутренние переменные `compute` в `prove` не передавай: в лог идёт то, что видно в ответе, а не то, что программа решила по дороге."""

TESTS = """Напиши тесты к функции `solve` из задания. Самого решения ты не видишь: проверяй требования.

Сдай один файл `tests/test_app.py`: стандартный `unittest`, вверху `from src.app import solve`, классы наследуют `unittest.TestCase`. Тесты не зависят друг от друга, от времени и от файлов."""

GENERIC = "Код должен быть надёжным. Подумай о крайних случаях и сделай качественно."
SERIOUS = {"purpose": "часть рабочей системы, ею каждый день пользуются люди", "horizon": "years", "failure_cost": "high", "logic": "branching",
           "expected": {"modules": 40, "requirements": 300}, "acceptance": "заказчик сверяет результат с реальными данными за месяц",
           "level": "full", "approved_by": "human:customer"}
TOY = {"purpose": "проверить идею и выбросить", "horizon": "once", "failure_cost": "low", "logic": "linear",
       "expected": {"modules": 1, "requirements": 5}, "acceptance": "автор глянет на вывод", "level": "none", "approved_by": "human:customer"}
ONLY_CODE = "Сдай один файл `src/app.py` — функция `solve` из задания, только стандартная библиотека Python."


def head(name: str) -> str:
    return f"# Задание\n{task(name)}\n"


def claims(name: str, arm: str) -> str:
    return f"{head(name)}\n# Что сделать сейчас\n{CLAIMS}{COUNTER if arm == 'counterexample' else ''}\n{FORMAT}"


def code(arm: str = "") -> str:
    return f"{CODE}{RETURNED if arm == 'returned' else ''}\n{FORMAT}"


def repair(problems: list[str], left: int) -> str:
    return ("Проверка нашла замечания:\n\n" + "\n".join(f"- {p}" for p in problems[:25])
            + f"\n\nИсправь и пришли изменённые файлы целиком: `claims.json`, `src/app.py`, `scenario.json`. Попыток осталось: {left}.\n{FORMAT}")


def tests(name: str) -> str:
    return f"{head(name)}\n# Что сделать\n{TESTS}\n{FORMAT}"


def passport(name: str, arm: str) -> str:
    card = {"serious": SERIOUS, "toy": TOY}.get(arm)
    extra = f"\n# Условия\n{GENERIC}\n" if arm == "generic" else "\n" + "\n".join(grace7.passport_mod.brief_lines(card)) + "\n" if card else ""
    return f"{head(name)}{extra}\n# Что сдать\n{ONLY_CODE}\n{FORMAT}"


if __name__ == "__main__":
    import sys
    name = sys.argv[1] if len(sys.argv) > 1 else "payments"
    for title, text in (("утверждения, обычная ветка", claims(name, "plain")), ("утверждения, ветка с контрпримером", claims(name, "counterexample")),
                        ("код", code()), ("код, доказательство по ответу", code("returned")), ("тесты", tests(name)), *((f"паспорт: {a}", passport(name, a)) for a in ("none", "generic", "serious", "toy"))):
        print(f"\n{'=' * 20} {title} {'=' * 20}\n{text}")
