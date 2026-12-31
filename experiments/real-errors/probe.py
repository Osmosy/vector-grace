"""Плагин pytest: снимает доказательства с готовых ответов функций и записывает исход каждого теста.

Код проекта не меняется. Функции из PROVE оборачиваются снаружи: после вызова `prove(args, result)` видит
аргументы и ответ и пишет записи в лог. Утверждения над этими записями сверяет lab.py.
Переменные окружения: PROBE_OUT — каталог вывода, PROBE_DIRS — каталоги с provers.py через `:`.
"""
from __future__ import annotations

import functools
import importlib
import importlib.util
import inspect
import json
import os
import pkgutil
import sys
import threading
import uuid
from pathlib import Path

LIMIT = 100_000
OUT = Path(os.environ["PROBE_OUT"])
PACKAGE = os.environ.get("PROBE_PACKAGE", "geosite")
_state = threading.local()
_lock = threading.Lock()
_logs: list["Log"] = []
_tests: dict[str, dict] = {}


def plain(x):
    for name in ("item", "tolist"):
        if hasattr(x, name):
            try:
                return getattr(x, name)()
            except (TypeError, ValueError):
                pass
    return sorted(x, key=str) if isinstance(x, (set, frozenset)) else str(x)[:300]


class Log:
    def __init__(self, path: Path):
        self.f, self.seq, self.proc, self.full = open(path, "w", encoding="utf-8"), 0, "p" + uuid.uuid4().hex[:8], False

    def emit(self, event: str, req=(), detail=None, **more) -> None:
        with _lock:
            if self.full:
                return
            self.seq += 1
            if self.seq >= LIMIT and event != "LOG.END":
                self.full, event, req, detail = True, "PROBE.LIMIT", (), {"limit": LIMIT}
            rec = {"level": "INFO", "module": "M-PROBE", "event": event, "cid": "c-1", "proc": self.proc, "seq": self.seq,
                   "req": [req] if isinstance(req, str) else list(req), "detail": detail or {}, **more}
            self.f.write(json.dumps(rec, ensure_ascii=False, default=plain, skipkeys=True) + "\n")

    def close(self) -> None:
        if not self.full:
            self.emit("LOG.END", run_end={"records": self.seq + 1})
        self.f.close()


def emit(event: str, req=(), detail=None) -> None:
    """Её вызывает provers.py: `from probe import emit`."""
    _state.log.emit(str(event), req, detail)


def wrap(fn, prove, log: Log, target: str):
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        sig = None

    @functools.wraps(fn)
    def inner(*a, **k):
        result = fn(*a, **k)
        if getattr(_state, "log", None) is not None:  # вызов из самого доказательства — не работа программы
            return result
        _state.log = log
        try:
            bound = sig.bind(*a, **k) if sig else None
            if bound:
                bound.apply_defaults()
            prove(dict(bound.arguments) if bound else {"args": a, "kwargs": k}, result)
        except Exception as e:  # noqa: BLE001 — доказательство не должно ронять программу
            log.emit("PROBE.ERROR", detail={"target": target, "error": f"{type(e).__name__}: {e}"[:300]})
        finally:
            _state.log = None
        return result
    return inner


class NewInterface(Exception):
    """Тест обратился к имени, которого в этом коде ещё нет."""


class Absent:
    """Стоит на месте отсутствующего имени: файл тестов загружается, а любое обращение падает по NewInterface, не по assert."""

    def __init__(self, name):
        self.__dict__["_name"] = name

    def _no(self, *a, **k):
        raise NewInterface(self.__dict__["_name"])

    __call__ = __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __bool__ = __iter__ = __len__ = __getitem__ = __contains__ = _no
    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __float__ = __int__ = __str__ = __format__ = __hash__ = __enter__ = _no

    def __getattr__(self, key):
        if key.startswith("__") or key.startswith("pytest"):
            raise AttributeError(key)
        self._no()


def shim() -> None:
    def missing(where):
        def get(name):
            if name.startswith("_") or name.startswith("pytest"):
                raise AttributeError(name)
            return Absent(f"{where}.{name}")
        return get
    for n, m in list(sys.modules.items()):
        if m and n.startswith(PACKAGE + ".") and "__getattr__" not in vars(m):
            m.__getattr__ = missing(n)


def install(folder: Path, log: Log) -> None:
    spec = importlib.util.spec_from_file_location(f"provers_{uuid.uuid4().hex[:8]}", folder / "provers.py")
    mod = importlib.util.module_from_spec(spec)
    _state.log = log  # emit на верхнем уровне файла не должен падать
    try:
        spec.loader.exec_module(mod)
        targets = dict(mod.PROVE)
    except Exception as e:  # noqa: BLE001
        log.emit("PROBE.BROKEN", detail={"error": f"{type(e).__name__}: {e}"[:300]})
        return
    finally:
        _state.log = None
    for target, prove in targets.items():
        try:
            where, name = str(target).split(":")
            fn = getattr(importlib.import_module(where), name)
            if not inspect.isfunction(inspect.unwrap(fn)) or inspect.isgeneratorfunction(fn) or not callable(prove):
                raise TypeError("нужна обычная функция модуля")
        except Exception as e:  # noqa: BLE001
            log.emit("PROBE.MISSING", detail={"target": str(target), "error": f"{type(e).__name__}: {e}"[:300]})
            continue
        new = wrap(fn, prove, log, target)
        for m in [m for n, m in list(sys.modules.items()) if m and (n == PACKAGE or n.startswith(PACKAGE + "."))]:
            for key, val in list(vars(m).items()):
                if val is fn:  # `from .water import f` держит свою ссылку
                    setattr(m, key, new)


def pytest_configure(config):
    sys.modules.setdefault("probe", sys.modules[__name__])
    OUT.mkdir(parents=True, exist_ok=True)
    folders = [Path(x) for x in os.environ.get("PROBE_DIRS", "").split(":") if x]
    if folders or os.environ.get("PROBE_SHIM"):
        pkg = importlib.import_module(PACKAGE)
        for m in pkgutil.walk_packages(pkg.__path__, PACKAGE + "."):
            if not m.name.endswith("__main__"):
                try:
                    importlib.import_module(m.name)
                except Exception:  # noqa: BLE001 — необязательная зависимость
                    pass
    for i, d in enumerate(folders):
        _logs.append(Log(OUT / f"log-{i}.jsonl"))
        install(d, _logs[-1])
    if os.environ.get("PROBE_SHIM"):
        shim()


def pytest_runtest_logreport(report):
    old = _tests.get(report.nodeid)
    if report.when == "call" or report.outcome != "passed":
        if not (old and old["outcome"] == "failed"):
            _tests[report.nodeid] = {"outcome": report.outcome, "error": dict(report.user_properties).get("probe_error", "")}


def pytest_runtest_makereport(item, call):
    if call.excinfo is not None:
        item.user_properties.append(("probe_error", call.excinfo.type.__name__))


def pytest_collectreport(report):
    if report.failed:
        _tests[report.nodeid] = {"outcome": "failed", "error": "CollectError"}


def pytest_sessionfinish(session, exitstatus):
    for log in _logs:
        log.close()
    (OUT / "tests.json").write_text(json.dumps(_tests, ensure_ascii=False), encoding="utf-8")
