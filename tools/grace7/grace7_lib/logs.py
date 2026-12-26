# <module-contract id="M-G7-LOGS" version="1.0.0" role="lib">
#   <purpose>Читает лог, проверяет конверт, ссылки и потери записей</purpose>
#   <depends>M-G7-CORE M-G7-REGISTRY</depends>
#   <export>proof_findings</export>
#   <export>iter_lines</export>
#   <export>iter_log</export>
#   <export>read_log</export>
#   <export>log_losses</export>
#   <export>ref_findings</export>
#   <export>check_log</export>
#   <export>loss_findings</export>
# </module-contract>
"""Читает лог, проверяет конверт, ссылки и потери записей."""
from __future__ import annotations

import gzip
import json
import zlib
from datetime import datetime
from pathlib import Path

from .core import CODE_RE, DEAD_STATUSES, Finding, LEVELS, Module, REQ_RE, SUBSTRATES
from .registry import semantic_findings

REQUIRED = ("ts", "level", "module", "event", "cid")
PROOF_DECLARED = ("assumptions", "trusted_base", "not_covered")


def proof_findings(pr, where: str) -> list[Finding]:
    """Формальный вердикт без объявленного доверия не принимается (как proof-spec в Forge:
    «нет допущений» — тоже допущение и пишется явно)."""
    if not isinstance(pr, dict) or not isinstance(pr.get("tool"), str) or not isinstance(pr.get("verdict_sha256"), str):
        return [Finding("BLOCK", "bad_proof", where, "proof — объект {tool, verdict_sha256, spec_sha256, assumptions, trusted_base, not_covered}")]
    f = []
    if not isinstance(pr.get("spec_sha256"), str) or not pr["spec_sha256"].strip():
        f.append(Finding("BLOCK", "proof_unbound", where, "proof без spec_sha256: вердикт не привязан к спецификации"))
    for k in PROOF_DECLARED:
        v = pr.get(k)
        if not (isinstance(v, list) and v and all(isinstance(x, str) and x.strip() for x in v)):
            f.append(Finding("BLOCK", "proof_undeclared_trust", where,
                             f"proof.{k} пуст или не список строк: объяви явно (пустота — тоже утверждение, напиши его словами)"))
    if "axioms" in pr and not isinstance(pr["axioms"], list):
        f.append(Finding("BLOCK", "bad_proof", where, "proof.axioms — список"))
    return f


RECORD_LIMIT = 16 * 1024  # длиннее — Docker режет строку stdout на куски
DOCKER_PREFIX = '{"log":'


def _raw_lines(path: Path):
    """(номер, строка) по одной, без загрузки файла целиком; .gz читается так же, как обычный лог.

    None вместо строки — текст не читается: битая кодировка или оборванный архив."""
    n = 0
    with (gzip.open(path, "rb") if path.suffix == ".gz" else open(path, "rb")) as f:
        try:
            for n, raw in enumerate(f, 1):
                try:
                    line = raw.decode("utf-8")
                except UnicodeDecodeError:
                    yield n, None
                    continue
                if line.strip():
                    yield n, line
        except (EOFError, OSError, zlib.error):
            yield n + 1, None


def iter_lines(path: Path, foreign: list[int] | None = None):
    """Строки лога; файл Docker (драйвер json-file) разворачивается на лету.

    Обёртка — {"log": "…\\n", "stream": "stdout", "time": "…"}. Кусок без перевода строки в конце
    продолжается следующим куском того же потока. Текст, который в контейнере напечатал кто-то
    другой (баннер, traceback), — не запись лога: его номера складываются в foreign."""
    parts: dict[str, tuple[int, str]] = {}
    for n, line in _raw_lines(path):
        box = None
        if line is not None and line.startswith(DOCKER_PREFIX):
            try:
                box = json.loads(line)
            except json.JSONDecodeError:
                line = None  # оборвана сама обёртка
        if not (isinstance(box, dict) and isinstance(box.get("log"), str) and isinstance(box.get("stream"), str)):
            yield n, line
            continue
        first, text = parts.pop(box["stream"], (n, ""))
        text += box["log"]
        if not text.endswith("\n"):
            parts[box["stream"]] = (first, text)
        elif text.lstrip().startswith("{"):
            yield first, text
        elif text.strip() and foreign is not None:
            foreign.append(first)
    for first, text in parts.values():  # контейнер упал посреди строки
        if text.lstrip().startswith("{"):
            yield first, text
        elif foreign is not None:
            foreign.append(first)


def iter_log(path: Path):
    """(номер, запись); None вместо записи — строка не разбирается в объект."""
    for n, line in iter_lines(path):
        try:
            rec = json.loads(line) if line is not None else None
        except json.JSONDecodeError:
            rec = None
        yield n, rec if isinstance(rec, dict) else None


def read_log(path: Path) -> tuple[list[tuple[int, dict]], list[int]]:
    """Записи лога с номерами строк и номера строк, которые не разбираются в объект."""
    recs, broken = [], []
    for n, rec in iter_log(path):
        if rec is None:
            broken.append(n)
        else:
            recs.append((n, rec))
    return recs, broken


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _proc(rec: dict) -> str:
    return rec["proc"] if isinstance(rec.get("proc"), str) else ""


def log_losses(logs: list[Path], segment: bool = False) -> tuple[list[tuple[str, str, str]], bool]:
    """Доказанные потери записей: (код, где, что) и признак «конец подтверждён у всех».

    Процесс с proc прослеживается через все файлы: лог, разрезанный ротацией, — один лог.
    segment=True — передан заведомо кусок (начало уже в архиве, процесс ещё пишет): тогда
    проверяется только непрерывность внутри куска.

    seq непрерывен с 1 внутри proc, поэтому пропуск — потерянная запись. Хвост так не
    увидеть: его подтверждает последняя запись процесса с run_end. Если run_end есть хотя бы
    у одного процесса из переданных логов, он обязан быть у каждого, кто ведёт seq: процесс
    без него упал. Записи без seq (например, вердикт внешнего верификатора) учёта не ведут.
    Процесс, который не успел записать ничего, по логу не виден.
    """
    losses: list[tuple[str, str, str]] = []
    seqs: dict[tuple[str, str], set[int]] = {}
    ends: dict[tuple[str, str], list[tuple[int, dict]]] = {}
    names: dict[tuple[str, str], str] = {}
    for lp in logs:
        for n, rec in iter_log(lp):
            if rec is None:
                losses.append(("log_broken_line", f"{lp.name}:{n}", "строка не разбирается: запись потеряна"))
                continue
            key = ("" if _proc(rec) else str(lp), _proc(rec))  # без proc у каждого файла свой процесс
            names[key] = f"{lp.name}" + (f" [{key[1]}]" if key[1] else "")
            seqs.setdefault(key, set())
            if _int(rec.get("seq")):
                seqs[key].add(rec["seq"])
            if "run_end" in rec:
                ends.setdefault(key, []).append((n, rec))
    for key, got in seqs.items():
        if got:
            have = sorted(x for x in got if x >= 1)
            base = have[0] - 1 if segment and have else 0
            missing = (have[-1] - base if have else 0) - len(have)
            if missing > 0:
                prev = next(a for a, b in zip([base] + have, have) if b != a + 1)
                losses.append(("log_gap", names[key], f"потеряно записей: {missing}; первый пропуск — seq {prev + 1}"))
        for n, rec in ends.get(key, []):
            total = rec["run_end"].get("records") if isinstance(rec["run_end"], dict) else None
            if not (_int(total) and rec.get("seq") == total == max(got, default=None)):
                losses.append(("run_end_mismatch", names[key],
                               f"строка {n}: run_end.records={total}, seq={rec.get('seq')}, последний seq процесса {max(got, default='нет')}"))
        if ends and got and key not in ends and not segment:
            losses.append(("run_end_missing", names[key], "другие процессы прогона завершены, у этого записи run_end нет: хвост потерян"))
    return losses, bool(ends) and all(k in ends for k in seqs)


def ref_findings(rec: dict, where: str, reqs: dict[str, dict], forms: dict[str, dict]) -> list[Finding]:
    """Ссылки лога как внешние ключи: требование — в реестре, утверждение — в формализации."""
    f = []
    rids = [x for x in rec["req"] if isinstance(x, str)] if isinstance(rec.get("req"), list) else []
    for rid in rids:
        if rid not in reqs:
            f.append(Finding("BLOCK", "log_req_unknown", where, f"{rid} нет в реестре требований"))
        elif reqs[rid].get("status") in DEAD_STATUSES:
            f.append(Finding("WARN", "log_req_dead", where, f"{rid} в статусе {reqs[rid]['status']}: код ещё пишет о снятом требовании"))
    if isinstance(rec.get("claims"), list):
        known = {c.get("id") for rid in rids for c in (forms.get(rid) or {}).get("claims") or [] if isinstance(c, dict)}
        for c in rec["claims"]:
            if c not in known:
                f.append(Finding("BLOCK", "log_claim_unknown", where, f"утверждения {c} нет в формализациях {', '.join(rids) or '(нет req)'}"))
    return f


def check_log(path: Path, by_id: dict[str, Module] | None, reqs: dict[str, dict] | None = None,
              forms: dict[str, dict] | None = None, losses_too: bool = True) -> list[Finding]:
    findings: list[Finding] = []
    seqs: set[tuple[str, int]] = set()
    foreign: list[int] = []
    for n, line in iter_lines(path, foreign):
        where = f"{path.name}:{n}"
        if line is not None and len(line) > RECORD_LIMIT // 4 and (size := len(line.encode("utf-8"))) > RECORD_LIMIT:
            findings.append(Finding("WARN", "record_too_big", where, f"запись {size // 1024} КБ при пределе {RECORD_LIMIT // 1024}: "
                                    "Docker разрежет её на куски; строки данных — в таблицу (`db --table`), в запись — счётчики и ключ"))
        try:
            if line is None:
                raise ValueError("не читается: битая кодировка или оборванный архив")
            rec = json.loads(line)
        except ValueError as e:
            findings.append(Finding("BLOCK", "not_json", where, str(e)))
            continue
        if not isinstance(rec, dict):
            findings.append(Finding("BLOCK", "not_object", where, "запись — не JSON-объект"))
            continue
        for k in REQUIRED:
            if not isinstance(rec.get(k), str) or not rec[k].strip():
                findings.append(Finding("BLOCK", "missing_field", where, f"нет поля «{k}» (строка)"))
        ts = rec.get("ts")
        if isinstance(ts, str):
            try:
                datetime.fromisoformat(ts.replace("Z", "+00:00"))
            except ValueError:
                findings.append(Finding("BLOCK", "bad_ts", where, f"ts «{ts}» не ISO 8601"))
        if isinstance(rec.get("level"), str) and rec["level"] not in LEVELS:
            findings.append(Finding("BLOCK", "bad_level", where, f"level «{rec['level']}» вне {sorted(LEVELS)}"))
        ev = rec.get("event")
        if isinstance(ev, str) and ev and not CODE_RE.match(ev):
            findings.append(Finding("BLOCK", "bad_event_code", where, f"event «{ev}» не вида AREA.EVENT"))
        if "detail" in rec and not isinstance(rec["detail"], dict):
            findings.append(Finding("BLOCK", "bad_detail", where, "detail обязан быть объектом"))
        if "req" in rec and not (isinstance(rec["req"], list) and all(isinstance(r, str) and REQ_RE.match(r) for r in rec["req"])):
            findings.append(Finding("BLOCK", "bad_req", where, "req — список REQ-NNNN"))
        if "seq" in rec:
            if not isinstance(rec["seq"], int) or isinstance(rec["seq"], bool):
                findings.append(Finding("BLOCK", "bad_seq", where, "seq — целое"))
            elif rec["seq"] < 1:
                findings.append(Finding("BLOCK", "bad_seq", where, "seq начинается с 1"))
            elif (_proc(rec), rec["seq"]) in seqs:
                findings.append(Finding("BLOCK", "duplicate_seq", where, f"seq {rec['seq']} повторяется"
                                        + (f" в proc {_proc(rec)}" if _proc(rec) else
                                           ": если пишут несколько процессов, каждому нужен свой proc")))
            else:
                seqs.add((_proc(rec), rec["seq"]))
        if "proc" in rec and (not isinstance(rec["proc"], str) or not rec["proc"].strip()):
            findings.append(Finding("BLOCK", "bad_proc", where, "proc — непустая строка, своя у каждого запуска процесса"))
        if "run_end" in rec and not (isinstance(rec["run_end"], dict) and _int(rec["run_end"].get("records"))):
            findings.append(Finding("BLOCK", "bad_run_end", where, "run_end — {\"records\": N}, N — число записей процесса вместе с этой"))
        if "build" in rec and (not isinstance(rec["build"], str) or not rec["build"].strip()):
            findings.append(Finding("BLOCK", "bad_build", where, "build — непустая строка (коммит или хэш исходников)"))
        if "proof" in rec:
            findings += proof_findings(rec["proof"], where)
        if "semantic" in rec:
            findings += semantic_findings(rec["semantic"], where)
        if "substrate" in rec and rec["substrate"] not in SUBSTRATES:
            findings.append(Finding("BLOCK", "bad_substrate", where, f"substrate вне {list(SUBSTRATES)}"))
        if rec.get("evidence") is True:
            if not isinstance(rec.get("human"), str) or not rec["human"].strip():
                findings.append(Finding("BLOCK", "evidence_without_human", where,
                                        "запись-доказательство обязана иметь поле human для независимой проверки"))
            if not rec.get("req"):
                findings.append(Finding("BLOCK", "evidence_without_req", where, "запись-доказательство без ссылки на требование"))
        if by_id is not None and isinstance(rec.get("module"), str):
            m = by_id.get(rec["module"])
            if m is None:
                findings.append(Finding("BLOCK", "unknown_module", where, f"модуль {rec['module']} не объявлен в шапках"))
            elif m.log_codes and isinstance(ev, str) and ev not in m.log_codes:
                findings.append(Finding("BLOCK", "undeclared_event", where,
                                        f"{ev} не объявлен в <log-codes> модуля {m.id}"))
        if reqs is not None:
            findings += ref_findings(rec, where, reqs, forms or {})
    if foreign:
        findings.append(Finding("WARN", "foreign_output", f"{path.name}:{foreign[0]}", f"строк не из лога: {len(foreign)} (баннер, traceback, "
                                "print) — в проверки не попали, посмотри их отдельно"))
    return findings + (loss_findings([path]) if losses_too else [])


def loss_findings(logs: list[Path]) -> list[Finding]:
    losses, confirmed = log_losses(logs)
    out = [Finding("BLOCK", c, w, msg) for c, w, msg in losses if c != "log_broken_line"]  # это уже not_json
    if not confirmed and not losses:
        out.append(Finding("WARN", "tail_unconfirmed", ", ".join(p.name for p in logs),
                           "нет записи run_end: если прогон упал, потеря последних записей не видна"))
    return out
