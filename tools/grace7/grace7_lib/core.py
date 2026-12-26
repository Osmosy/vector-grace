# <module-contract id="M-G7-CORE" version="1.0.0" role="lib">
#   <purpose>Общие типы и константы: модуль, находка, коды выхода, статусы требований</purpose>
#   <export>resolve_input</export>
#   <export>Module</export>
#   <export>Finding</export>
#   <export>text_sha256</export>
# </module-contract>
"""Общие типы и константы: модуль, находка, коды выхода, статусы требований."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

SOURCE_EXT = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".rs", ".java", ".kt",
    ".cs", ".rb", ".php", ".sql", ".sh", ".swift", ".scala", ".c", ".h", ".cpp", ".hpp",
}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".grace"}
HEADER_SCAN_LINES = 150
ID_RE = re.compile(r"^M-[A-Z0-9][A-Z0-9-]*$")
REQ_RE = re.compile(r"^REQ-\d+$")
CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]*(\.[A-Z0-9_]+)+$")
LEVELS = {"TRACE", "DEBUG", "INFO", "WARN", "ERROR", "FATAL"}
EXIT_OK, EXIT_BLOCK, EXIT_BAD_INPUT, EXIT_CANNOT_RUN = 0, 1, 2, 3


def resolve_input(root: Path, x: str) -> Path:
    """Входной путь: абсолютный — как есть; иначе относительно --root, как в registry/.
    Для обратной совместимости, если от --root файла нет, а от текущего каталога есть, — от текущего."""
    p = Path(x)
    if p.is_absolute():
        return p
    if (root / p).exists() or not p.exists():
        return root / p
    return p


@dataclass
class Module:
    id: str
    path: str  # относительный путь, POSIX
    lines: int
    version: str = ""
    role: str = ""
    purpose: str = ""
    scope: str = ""
    depends: list[str] = field(default_factory=list)
    exports: list[str] = field(default_factory=list)
    req: list[str] = field(default_factory=list)
    log_codes: list[str] = field(default_factory=list)
    assumes: list[str] = field(default_factory=list)
    decisions: list[str] = field(default_factory=list)
    body: str = field(default="", repr=False)  # код после шапки; в JSON не выводится


@dataclass
class Finding:
    severity: str  # BLOCK | WARN
    code: str
    where: str
    message: str

    def as_dict(self) -> dict:
        return {"severity": self.severity, "code": self.code, "where": self.where, "message": self.message}


def _split(text: str | None) -> list[str]:
    if not text:
        return []
    return [t for t in re.split(r"[\s,]+", text.strip()) if t]


SUBSTRATES = {"synthetic": 0, "test": 1, "staging": 2, "prod": 3}
OBLIGATION_KINDS = ("requirement", "constraint")
LIVE_STATUSES = ("elicited", "assumed")
DEAD_STATUSES = ("rejected", "superseded")
ERROR_LEVELS = ("ERROR", "FATAL")


def text_sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _short(s: str, n: int = 90) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


HUMAN_RE = re.compile(r"^human:[a-z0-9][a-z0-9-]*$")
AGENT_RE = re.compile(r"^agent:[a-z0-9][a-z0-9-]*$")
