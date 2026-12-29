# <module-contract id="M-ETL-TEST" version="1.0.0" role="test">
#   <purpose>Пытается нарушить инвариант «ни один принятый счёт не пропал»</purpose>
#   <depends>M-ETL M-LOG</depends>
# </module-contract>
"""Тест в ответ на инвариант: не «загрузка работает», а «потеря видна».

python3 tools/grace7/examples/etl/tests/test_lost.py
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import src.log as L  # noqa: E402
from src import etl  # noqa: E402


class Forgetful:
    """Учётная система, которая отвечает успехом и теряет один счёт."""

    def __init__(self):
        self.ids = []

    def post(self, rows):
        self.ids += [r["id"] for r in rows]
        return 200

    def stored(self):
        return set(self.ids[1:])


class LostTest(unittest.TestCase):
    def test_lost_invoice_turns_the_claim_red(self):
        L.stream = io.StringIO()
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(etl.run([{"id": f"I{n}", "sum": 5} for n in range(3)], Forgetful(), Path(td)), 1)
        done = json.loads(L.stream.getvalue().splitlines()[-1])
        self.assertEqual((done["event"], done["detail"]["lost"]), ("ETL.DONE", 1), "успешный ответ API не прячет потерю")


if __name__ == "__main__":
    unittest.main()
