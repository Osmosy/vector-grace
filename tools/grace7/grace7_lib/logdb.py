# <module-contract id="M-G7-LOGDB" version="1.0.0" role="lib">
#   <purpose>Собирает лог, требования и шапки в базу SQLite</purpose>
#   <export>build</export>
#   <export>add_table</export>
#   <export>query</export>
#   <export>save</export>
# </module-contract>
"""logdb — лог, требования, утверждения и модули одной базой SQLite. Используется командой `grace7.py db`.

База — производная: её собирают заново из файлов, а не правят. Внешние ключи не навязаны
намеренно: висячая ссылка должна попасть в базу и найтись запросом, а не потеряться при вставке.
Исходная строка лога лежит в log.raw, поэтому `SELECT raw FROM log ORDER BY id` возвращает JSONL.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

QUERIES = Path(__file__).resolve().parent.parent / "queries"
APP_ID = 0x47523700  # метка в заголовке файла: чужую базу не перезаписываем

SCHEMA = """
CREATE TABLE requirement(req_id TEXT PRIMARY KEY, rev INTEGER, kind TEXT, status TEXT, live INTEGER, strength TEXT, raw_text TEXT);
CREATE TABLE claim(req_id TEXT, claim_id TEXT, text TEXT, check_kind TEXT, PRIMARY KEY(req_id, claim_id));
CREATE TABLE module(module_id TEXT PRIMARY KEY, path TEXT, purpose TEXT);
CREATE TABLE module_req(module_id TEXT, req_id TEXT);
CREATE TABLE module_dep(module_id TEXT, depends_on TEXT);
CREATE TABLE module_event(module_id TEXT, event TEXT);
CREATE TABLE log(id INTEGER PRIMARY KEY, file TEXT, line INTEGER, proc TEXT, seq INTEGER, ts TEXT, level TEXT,
                 module_id TEXT, event TEXT, cid TEXT, evidence INTEGER, human TEXT, build TEXT, substrate TEXT,
                 detail TEXT, raw TEXT);
CREATE TABLE log_req(log_id INTEGER, req_id TEXT);
CREATE TABLE log_claim(log_id INTEGER, req_id TEXT, claim_id TEXT);
CREATE INDEX log_event ON log(module_id, event);
CREATE INDEX log_cid ON log(cid);
CREATE INDEX log_req_req ON log_req(req_id);
"""


class DbError(Exception):
    pass


def _s(x):
    """Поле лога может прийти любого типа: в текстовую колонку — как есть или JSON-ом."""
    return x if x is None or isinstance(x, (str, int, float)) else json.dumps(x, ensure_ascii=False)


def _list(x) -> list:
    return x if isinstance(x, list) else []


def build(modules, reqs: dict, forms: dict, logs: list, live_statuses) -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    con.execute(f"PRAGMA application_id = {APP_ID}")
    con.executemany("INSERT INTO requirement VALUES(?,?,?,?,?,?,?)",
                    [(rid, r.get("rev"), r.get("kind", "requirement"), r.get("status"),
                      int(r.get("status") in live_statuses), r.get("strength"), r.get("raw_text")) for rid, r in reqs.items()])
    for rid, fz in forms.items():
        con.executemany("INSERT OR IGNORE INTO claim VALUES(?,?,?,?)",
                        [(rid, _s(c.get("id")), _s(c.get("text")), _s(c.get("check"))) for c in _list(fz.get("claims")) if isinstance(c, dict)])
    for m in modules:
        con.execute("INSERT OR IGNORE INTO module VALUES(?,?,?)", (m.id, m.path, m.purpose))
        con.executemany("INSERT INTO module_req VALUES(?,?)", [(m.id, x) for x in m.req])
        con.executemany("INSERT INTO module_dep VALUES(?,?)", [(m.id, x) for x in m.depends])
        con.executemany("INSERT INTO module_event VALUES(?,?)", [(m.id, x) for x in m.log_codes])
    for name, recs, _broken in logs:
        for line, r in recs:
            cur = con.execute(
                "INSERT INTO log(file,line,proc,seq,ts,level,module_id,event,cid,evidence,human,build,substrate,detail,raw)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (name, line, _s(r.get("proc")) or "", _s(r.get("seq")), _s(r.get("ts")), _s(r.get("level")), _s(r.get("module")),
                 _s(r.get("event")), _s(r.get("cid")), int(r.get("evidence") is True), _s(r.get("human")), _s(r.get("build")),
                 _s(r.get("substrate")) or "synthetic",
                 json.dumps(r["detail"], ensure_ascii=False) if "detail" in r else None, json.dumps(r, ensure_ascii=False)))
            for rid in _list(r.get("req")):
                con.execute("INSERT INTO log_req VALUES(?,?)", (cur.lastrowid, _s(rid)))
                con.executemany("INSERT INTO log_claim VALUES(?,?,?)",
                                [(cur.lastrowid, _s(rid), _s(c)) for c in _list(r.get("claims"))])
    con.commit()
    return con


def add_table(con: sqlite3.Connection, name: str, recs: list) -> None:
    """Промежуточные данные прогона (JSONL) — таблица trace_<имя>, связанная с логом через proc и cid."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise DbError(f"имя таблицы «{name}» — латиница в нижнем регистре, цифры и _")
    try:
        con.execute(f"CREATE TABLE trace_{name}(line INTEGER, proc TEXT, cid TEXT, data TEXT)")
    except sqlite3.Error as e:
        raise DbError(f"таблица {name}: {e}")
    con.executemany(f"INSERT INTO trace_{name} VALUES(?,?,?,?)",
                    [(n, _s(r.get("proc")) or "", _s(r.get("cid")), json.dumps(r, ensure_ascii=False)) for n, r in recs])
    con.commit()


def query(con: sqlite3.Connection, name: str) -> tuple[list[str], list[tuple]]:
    path = Path(name) if name.endswith(".sql") else QUERIES / f"{name}.sql"
    if not path.is_file():
        raise DbError(f"нет запроса {name}; готовые: {', '.join(sorted(p.stem for p in QUERIES.glob('*.sql')))}")
    try:
        cur = con.execute(path.read_text(encoding="utf-8"))
    except (sqlite3.Error, sqlite3.Warning) as e:
        raise DbError(f"{path.name}: {e}")
    return [d[0] for d in cur.description or []], cur.fetchall()


def save(con: sqlite3.Connection, out: Path) -> None:
    if out.exists():
        head = out.read_bytes()[:72] if out.is_file() else b""
        if head[:15] != b"SQLite format 3" or int.from_bytes(head[68:72], "big") != APP_ID:
            raise DbError(f"{out} уже есть и собран не этой командой — не перезаписываю")
    if not out.resolve().parent.is_dir():
        raise DbError(f"нет каталога {out.resolve().parent}")
    tmp = out.with_name(out.name + ".tmp")
    tmp.unlink(missing_ok=True)
    dst = sqlite3.connect(tmp)
    try:
        con.commit()
        con.backup(dst)
    finally:
        dst.close()
    tmp.replace(out)
