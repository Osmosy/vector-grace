# <module-contract id="M-G7-FAULTS" version="1.0.0" role="lib">
#   <purpose>Вносит в код по одной ошибке и сравнивает, кто её поймал: тесты, доказательства или никто</purpose>
#   <depends>M-G7-CORE M-G7-HEADERS M-G7-TRACING</depends>
#   <export>mutants(source) -> list</export>
#   <export>collect</export>
#   <export>compare</export>
#   <export>summary</export>
# </module-contract>
"""Честное сравнение методов на внесённых ошибках (только Python).

В отличие от sabotage, ошибки вносятся во весь код, а не в строки с маркером REQ: иначе
доказательства проверялись бы ровно там, где за ними уже следят. Аргументы вызовов записи
в лог не портятся: это изменило бы отчёт кода о себе, а не его поведение.

Три датчика на каждую ошибку:
  smoke  — сценарий упал или завис; это заслуга запуска, а не доказательств;
  trace  — сценарий прошёл, но в trace появились блокировки, которых не было без ошибки;
  tests  — набор тестов завершился не с кодом 0.
"""
from __future__ import annotations

import ast
import os
import random
import re
import shlex
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .core import Finding
from .headers import iter_sources
from .tracing import trace

COMPARE = {ast.Lt: "<=", ast.LtE: "<", ast.Gt: ">=", ast.GtE: ">", ast.Eq: "!=", ast.NotEq: "==",
           ast.Is: "is not", ast.IsNot: "is", ast.In: "not in", ast.NotIn: "in"}
BINARY = {ast.Add: "-", ast.Sub: "+", ast.Mult: "/", ast.Div: "*", ast.Mod: "*", ast.FloorDiv: "*"}
FAILED_RE = re.compile(r"^(?:FAIL|ERROR): (\S+)", re.M)  # формат unittest


def mutants(source: str, skip_calls: tuple[str, ...] = ("emit",)) -> list[dict]:
    """Все одиночные ошибки файла: (вид, строка, было, стало, новый исходник), в порядке кода."""
    raw = source.encode("utf-8")
    starts = [0]
    for line in raw.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    out: list[dict] = []

    def pos(line: int, col: int) -> int:
        return starts[line - 1] + col

    def text(node) -> str:
        return raw[pos(node.lineno, node.col_offset):pos(node.end_lineno, node.end_col_offset)].decode("utf-8")

    def put(kind: str, node, new: str) -> None:
        a, b = pos(node.lineno, node.col_offset), pos(node.end_lineno, node.end_col_offset)
        changed = raw[:a] + new.encode("utf-8") + raw[b:]
        try:
            ast.parse(changed)
        except SyntaxError:
            return
        out.append({"kind": kind, "line": node.lineno, "before": " ".join(text(node).split()), "after": " ".join(new.split()),
                    "source": changed.decode("utf-8"), "_at": (a, len(out))})

    def called(node) -> str:
        f = node.func
        return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""

    def visit(node) -> None:
        if isinstance(node, ast.Call) and called(node) in skip_calls:
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in [*node.args.defaults, *[x for x in node.args.kw_defaults if x]]:
                visit(d)
            for child in node.body:
                visit(child)
            return
        if isinstance(node, ast.AnnAssign):
            if node.value:
                visit(node.value)
            return
        if isinstance(node, ast.JoinedStr):
            return  # текст для человека
        if isinstance(node, ast.Expr):
            if isinstance(node.value, ast.Constant):
                return
            if not (isinstance(node.value, ast.Call) and called(node.value) in skip_calls):
                put("удалён вызов", node, "pass")
        elif isinstance(node, ast.Compare) and len(node.ops) == 1:
            put("сравнение", node, f"{text(node.left)} {COMPARE[type(node.ops[0])]} {text(node.comparators[0])}")
        elif isinstance(node, ast.Compare):
            for i, op in enumerate(node.ops):
                sides, ops = [node.left, *node.comparators], [ast.unparse(ast.Compare(ast.Name("a"), [o], [ast.Name("b")]))[2:-2] for o in node.ops]
                ops[i] = COMPARE[type(op)]
                put("сравнение", node, text(sides[0]) + "".join(f" {o} {text(s)}" for o, s in zip(ops, sides[1:])))
        elif isinstance(node, ast.BinOp) and type(node.op) in BINARY:
            put("арифметика", node, f"({text(node.left)}) {BINARY[type(node.op)]} ({text(node.right)})")
        elif isinstance(node, ast.BoolOp):
            word = " or " if isinstance(node.op, ast.And) else " and "
            put("логика", node, word.join(f"({text(v)})" for v in node.values))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            put("логика", node, f"({text(node.operand)})")
        elif isinstance(node, ast.IfExp):
            put("логика", node.test, f"not ({text(node.test)})")
        elif isinstance(node, ast.If) and not (isinstance(node.test, ast.UnaryOp) and isinstance(node.test.op, ast.Not)):
            put("логика", node.test, f"not ({text(node.test)})")
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            put("константа", node, str(not node.value))
        elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            put("константа", node, repr(node.value + 1))
        elif isinstance(node, ast.Return) and node.value is not None and not isinstance(node.value, ast.Constant):
            put("возврат", node, "return None")
        elif isinstance(node, (ast.Continue, ast.Break)):
            put("цикл", node, "break" if isinstance(node, ast.Continue) else "continue")
        for child in ast.iter_child_nodes(node):
            visit(child)

    visit(ast.parse(source))
    out.sort(key=lambda m: m.pop("_at"))
    return out


def collect(root: Path, skip_calls: tuple[str, ...], exclude: tuple[str, ...], sample: int | None, seed: int) -> list[dict]:
    found = []
    for p in iter_sources(root):
        rel = p.relative_to(root).as_posix()
        if p.suffix != ".py" or rel in exclude or {"tests", "test"} & set(rel.split("/")[:-1]):  # тесты — судья, а не подсудимый
            continue
        for m in mutants(p.read_text(encoding="utf-8"), skip_calls):
            found.append({"file": rel, **m})
    for n, m in enumerate(found, 1):
        m["id"] = f"F{n:03d}"
    if sample is not None and sample < len(found):
        found = sorted(random.Random(seed).sample(found, sample), key=lambda m: m["id"])
    return found


def _sh(cmd: str, copy: Path, timeout: int) -> tuple[int | None, str]:
    try:
        pr = subprocess.run([x.replace("{root}", str(copy)) for x in shlex.split(cmd)], cwd=copy, capture_output=True, text=True,
                            timeout=timeout, env={**os.environ, "GRACE_ROOT": str(copy), "PYTHONDONTWRITEBYTECODE": "1"})
    except subprocess.TimeoutExpired:
        return None, ""
    return pr.returncode, pr.stdout + pr.stderr


def _observe(copy: Path, registry_rel: str, log_rel: str, scenario: str, tests: str, timeout: int) -> dict:
    log = copy / log_rel
    log.unlink(missing_ok=True)  # старое доказательство не должно пережить ошибку
    rc, _ = _sh(scenario, copy, timeout)
    ran = rc == 0 and log.is_file()
    blocks = set()
    if ran:
        _, f = trace(copy, copy / registry_rel, [log])
        blocks = {(x.code, x.where) for x in f if x.severity == "BLOCK"}
    trc, text = _sh(tests, copy, timeout)
    return {"ran": ran, "blocks": blocks, "tests_ok": trc == 0, "failed": sorted(set(FAILED_RE.findall(text)))}


def compare(root: Path, faults: list[dict], registry_rel: str, log_rel: str, scenario: str, tests: str,
            timeout: int = 20) -> tuple[list[dict], list[Finding]]:
    ignore = shutil.ignore_patterns("__pycache__")
    with tempfile.TemporaryDirectory() as td:
        def one(m: dict | None) -> dict:
            copy = Path(td) / (m["id"] if m else "base")
            shutil.copytree(root, copy, ignore=ignore)
            if m:
                (copy / m["file"]).write_text(m["source"], encoding="utf-8")
            try:
                return _observe(copy, registry_rel, log_rel, scenario, tests, timeout)
            finally:
                shutil.rmtree(copy, ignore_errors=True)
        base = one(None)
        if not base["ran"] or base["blocks"] or not base["tests_ok"]:
            why = "сценарий не прошёл" if not base["ran"] else "trace красный" if base["blocks"] else "тесты красные"
            return [], [Finding("BLOCK", "baseline_red", str(root), f"без внесённых ошибок {why}: сравнивать не с чем")]
        with ThreadPoolExecutor(os.cpu_count() or 1) as pool:
            seen = list(pool.map(one, faults))
    return [{**{k: m[k] for k in ("id", "file", "line", "kind", "before", "after")}, "smoke": not o["ran"], "trace": bool(o["blocks"]),
             "tests": not o["tests_ok"], "failed": o["failed"]} for m, o in zip(faults, seen)], []


def summary(rows: list[dict]) -> dict:
    """Счёт по датчикам. trace и smoke взаимоисключающие: если сценарий упал, сверять нечего."""
    def n(f):
        return sum(1 for r in rows if f(r))
    solo: dict[str, int] = {}
    names = {t for r in rows for t in r["failed"]}
    for r in rows:
        if len(r["failed"]) == 1:
            solo[r["failed"][0]] = solo.get(r["failed"][0], 0) + 1
    return {"faults": len(rows), "tests": n(lambda r: r["tests"]), "trace": n(lambda r: r["trace"]), "smoke": n(lambda r: r["smoke"]),
            "both": n(lambda r: r["tests"] and r["trace"]), "only_tests": n(lambda r: r["tests"] and not r["trace"] and not r["smoke"]),
            "only_trace": n(lambda r: r["trace"] and not r["tests"]), "only_smoke": n(lambda r: r["smoke"] and not r["tests"]),
            "tests_and_smoke": n(lambda r: r["tests"] and r["smoke"]),
            "none": n(lambda r: not (r["tests"] or r["trace"] or r["smoke"])),
            "tests_never_alone": sorted(names - set(solo))}
