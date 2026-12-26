"""Прогон примера mini: (1) одна неудачная попытка записи, затем успех; (2) хранилище недоступно —
попытки исчерпываются. Пишет mini/logs/run.jsonl.

python3 tools/grace7/examples/run_mini.py [КОРЕНЬ_ПРОЕКТА]

Корень можно передать аргументом: так `grace7.py sabotage` гоняет сценарий на копиях.
"""
import io
import os
import sys
import tempfile
from pathlib import Path

MINI = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent / "mini"
sys.path.insert(0, str(MINI))

import src.log as L  # noqa: E402
import src.upload.storage as S  # noqa: E402
from src.upload.upload import upload_file  # noqa: E402


class Down(dict):
    """Хранилище, которое недоступно всегда: так в логе есть исчерпание попыток."""

    def __setitem__(self, k, v):
        raise OSError("storage unavailable")


class Flaky(dict):
    """Хранилище, которое падает на первой записи: так в логе есть повтор."""
    fails = 1

    def __setitem__(self, k, v):
        if self.fails:
            self.fails -= 1
            raise OSError("timeout")
        super().__setitem__(k, v)


def main() -> None:
    # Оператор настроил 1 попытку; требование REQ-0001 обязано поднять её до трёх.
    # Без этого сценарий не проверял бы требование: при значении по умолчанию (3) защита не нужна.
    os.environ.setdefault("UPLOAD_RETRIES", "1")
    os.environ.setdefault("GRACE_SUBSTRATE", "test")  # прогон на подставном хранилище — не стенд и не прод
    buf = io.StringIO()
    L.stream = buf
    S.backend = Flaky()
    path = os.path.join(tempfile.mkdtemp(), "a.bin")
    Path(path).write_bytes(b"x" * 1024)
    print(upload_file(path, "c-7f3a"))
    if "down" not in os.environ.get("RUN_MINI_SCENARIOS", "flaky,down"):
        L.finish("c-run")
        (MINI / "logs" / "run.jsonl").write_text(buf.getvalue(), encoding="utf-8")
        return
    # второй сценарий: хранилище недоступно — попытки исчерпываются, пакет считается потерянным
    S.backend = Down()
    path2 = os.path.join(tempfile.mkdtemp(), "b.bin")
    Path(path2).write_bytes(b"y" * 512)
    print(upload_file(path2, "c-9b1e"))
    L.finish("c-run")
    (MINI / "logs" / "run.jsonl").write_text(buf.getvalue(), encoding="utf-8")


if __name__ == "__main__":
    main()
