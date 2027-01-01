"""Общее: деревья проекта на нужных коммитах, запуск pytest с плагином, сверка утверждений."""
from __future__ import annotations

import io
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "grace7"))
sys.path.append(str(HERE.parent / "markup-stability"))  # в конец: там свой measure.py
from grace7_lib.claims import claim_findings, evaluate_claims  # noqa: E402
from grace7_lib.logs import log_losses, read_log  # noqa: E402

CASES = HERE / "cases.json"
CHECKED = HERE / "cases-checked.json"
MARK = "not network and not slow"


def git(repo: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout


def show(repo: Path, sha: str, path: str) -> str:
    p = subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{path}"], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else ""


def ls(repo: Path, sha: str, *paths: str) -> list[str]:
    return git(repo, "ls-tree", "-r", "--name-only", sha, "--", *paths).splitlines()


def _extract(repo: Path, sha: str, into: Path, *paths: str) -> None:
    raw = subprocess.run(["git", "-C", str(repo), "archive", sha, *paths], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        t.extractall(into, filter="data")


def tree(repo: Path, work: Path, code: str, tests: str) -> Path:
    """Код с одного коммита, каталог tests — с другого. Клон пользователя не трогается."""
    out = work / f"{code[:10]}-{tests[:10]}"
    if not (out / ".ready").is_file():
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        _extract(repo, code, out)
        if tests != code:
            shutil.rmtree(out / "tests", ignore_errors=True)
            _extract(repo, tests, out, "tests")
        (out / ".ready").touch()
    return out


def _limits() -> None:
    resource.setrlimit(resource.RLIMIT_FSIZE, (512 << 20, 512 << 20))


def run_tests(root: Path, tests: list[str], provers: list[Path] = (), wrap: str = "", timeout: int = 900,
              shim: bool = False) -> dict:
    """Итог прогона: исход каждого теста и записи каждого набора доказательств. Ключей в окружении нет.

    shim — новые тесты на старом коде: отсутствующее имя не мешает загрузить файл."""
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "HOME", "TMPDIR", "LANDFORM_REPO", "VIRTUAL_ENV")}
    with tempfile.TemporaryDirectory() as td:
        env |= {"PYTHONPATH": f"{root / 'src'}:{HERE}", "PROBE_OUT": td, "PROBE_DIRS": ":".join(str(Path(p).resolve()) for p in provers),
                "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", **({"PROBE_SHIM": "1"} if shim else {})}
        cmd = [*wrap.split(), sys.executable, "-m", "pytest", "-q", "-p", "probe", "-p", "no:cacheprovider", "--rootdir", str(root),
               "-m", MARK, "--continue-on-collection-errors", *tests]
        try:
            p = subprocess.run(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, preexec_fn=_limits)
        except subprocess.TimeoutExpired:
            return {"rc": None, "tests": {}, "logs": [None for _ in provers], "tail": "превышено время"}
        res = Path(td) / "tests.json"
        logs = []
        for i, _ in enumerate(provers):
            lp = Path(td) / f"log-{i}.jsonl"
            logs.append({"records": [r for _, r in read_log(lp)[0]], "lost": "; ".join(m for _, _, m in log_losses([lp])[0][:2])}
                        if lp.is_file() else None)
        return {"rc": p.returncode, "tests": json.loads(res.read_text(encoding="utf-8")) if res.is_file() else {}, "logs": logs,
                "tail": (p.stdout + p.stderr)[-1500:]}


def bad(outcomes: dict) -> set[str]:
    return {n for n, r in outcomes.items() if r["outcome"] == "failed"}


def forms(claims) -> tuple[dict[str, dict], list[str]]:
    """Формализации из claims.json модели и замечания к формату."""
    if not isinstance(claims, dict) or not claims:
        return {}, ["claims.json: нужен непустой объект «требование → источник и утверждения»"]
    out, notes = {}, []
    for rid, r in claims.items():
        if not re.fullmatch(r"REQ-\d{4}", str(rid)) or not isinstance(r, dict) or not str(r.get("text", "")).strip() \
                or not isinstance(r.get("claims"), list) or not r["claims"] or not all(isinstance(c, dict) for c in r["claims"]):
            notes.append(f"{rid}: нужны ключ REQ-0001, text и непустой claims")
            continue
        fz = {"req": rid, "_path": rid, "claims": [{"why_check": "—", **c, "check": "test"} for c in r["claims"]]}
        try:
            found = [x for x in claim_findings(fz) if x.severity == "BLOCK"]
        except Exception as e:  # noqa: BLE001 — кривой ответ модели
            notes.append(f"{rid}: {type(e).__name__}: {e}"[:200])
            continue
        notes += [f"{x.where}: {x.message}" for x in found]
        if not found:
            out[rid] = fz
    return out, notes


def verdict(fzs: dict[str, dict], logs: list[dict | None]) -> dict[str, tuple[bool, str]]:
    """Состояние каждого утверждения по записям всех переданных прогонов. Сверяет код grace7, а не этот файл."""
    recs = [r for lg in logs if lg for r in lg["records"]]
    lost = "; ".join([lg["lost"] for lg in logs if lg and lg["lost"]] + ["прогон не дал лога" for lg in logs if not lg])
    out = {}
    for rid, fz in fzs.items():
        try:
            rows = evaluate_claims(rid, fz, recs, {}, lost)
        except Exception as e:  # noqa: BLE001
            rows = [{"id": c.get("id"), "ok": False, "why": f"{type(e).__name__}"} for c in fz["claims"]]
        for c in rows:
            out[f"{rid}#{c['id']}"] = (bool(c["ok"]), c["why"])
    return out


def related(repo: Path, sha: str, modules: list[str], changed: list[str] = ()) -> list[str]:
    """Файлы тестов на этом коммите, которые правились вместе с исправлением или импортируют эти модули."""
    out = []
    names = "|".join(re.escape(Path(m).stem) for m in modules)
    for t in ls(repo, sha, "tests"):
        if not re.fullmatch(r"tests/test_\w+\.py", t):
            continue
        if t in changed or re.search(rf"^\s*(from geosite import .*\b({names})\b|(from|import) geosite\.({names})\b)", show(repo, sha, t), re.M):
            out.append(t)
    return out


def sign_test(wins: int, losses: int) -> float:
    from math import comb
    n = wins + losses
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2 ** n) if n else 1.0


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
