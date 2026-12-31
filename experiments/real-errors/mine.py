#!/usr/bin/env python3
"""Собирает случаи из истории: коммит исправления, код до него, какие модули и тесты он тронул.

    python3 mine.py --repo ../../../vector-geo-site      # перезаписывает cases.json
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from lab import CASES, git, related, save, show

HEAD = "454149e"
# Коммит исправления → номера из errata.md. Найдены по коммиту, где впервые появился тест, названный в записи.
FIXES = {
    "fbeaf18": "E-004 E-005", "0e34ad1": "E-001 E-002", "c80369c": "E-003", "5df3ecd": "E-006 E-007", "8c4de7d": "E-008", "d1849d5": "E-009",
    "cc22586": "E-010", "13ea7ca": "E-011 E-012 E-013", "7c29314": "E-014", "5556bfa": "E-015 E-016", "d6c4073": "E-017", "e34cda7": "E-018",
    "7b4ddf1": "E-020", "f212c11": "E-021", "64ac1cc": "E-022", "b4ce521": "E-023", "fde0a17": "E-024", "b1f7568": "E-025",
    "ae861a4": "E-026 E-032 E-033", "5eb073a": "E-027 E-028 E-029", "a96c479": "E-038", "e98b4f5": "E-034 E-039", "053cf5c": "E-035 E-037 E-040 E-041 E-042 E-043 E-044",
    "ba3f95f": "E-045", "caef949": "E-046", "e39cf20": "E-047", "0a98be6": "E-048"}
MAX_MODULES = 3


def docs_for(repo: Path, sha: str, modules: list[str]) -> list[str]:
    """README и описания расчёта этих модулей. Журнал ошибок и журнал правок не даём никогда."""
    stems = {Path(m).stem.split("_")[0] for m in modules}
    have = git(repo, "ls-tree", "-r", "--name-only", sha, "--", "README.md", "docs/calc").splitlines()
    return [d for d in have if d == "README.md" or d.endswith("/invariants.md")
            or (d.endswith(".md") and "errata" not in d and Path(d).stem.split("_")[0] in stems)]


def case(repo: Path, fix: str, errata: str) -> dict:
    fix = git(repo, "rev-parse", fix).strip()
    base = git(repo, "rev-parse", f"{fix}^").strip()
    rows = [x.split("\t") for x in git(repo, "diff", "--numstat", base, fix).splitlines()]
    src = sorted(((int(a) + int(d), p) for a, d, p in rows if re.fullmatch(r"src/geosite/\w+\.py", p) and a != "-" and show(repo, base, p)), reverse=True)
    modules = [p for n, p in src if n > 4][:MAX_MODULES]
    changed = [p for a, d, p in rows if re.fullmatch(r"tests/test_\w+\.py", p)]
    docs = docs_for(repo, base, modules)
    leak = [e for e in errata.split() if any(e in show(repo, base, p) for p in [*docs, *modules])]
    return {"id": fix[:7], "errata": errata.split(), "fix": fix, "base": base, "modules": modules, "docs": docs,
            "old_tests": related(repo, base, modules, changed), "fix_tests": changed, "leak": leak}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    a = ap.parse_args()
    out = [case(a.repo, f, e) for f, e in FIXES.items()]
    save(CASES, {"repo": "https://github.com/Osmosy/vector-geo-site", "head": git(a.repo, "rev-parse", HEAD).strip(), "cases": out})
    for c in out:
        print(c["id"], " ".join(c["errata"]), "|", " ".join(Path(m).stem for m in c["modules"]), "| тестов до:", len(c["old_tests"]),
              "| файлов с новыми тестами:", len(c["fix_tests"]), "| УТЕЧКА " + " ".join(c["leak"]) if c["leak"] else "")
    print("случаев:", len(out), "ошибок:", sum(len(c["errata"]) for c in out))


if __name__ == "__main__":
    main()
