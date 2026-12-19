"""Самопроверка обратной связи run_loop.py: замечания gate для модели."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_loop  # noqa: E402


class Feedback(unittest.TestCase):
    def test_keeps_blocks_and_drops_warnings(self):
        out = ("красный    lint                   (1 блок., 0 пред.) профиль strict\n"
               "зелёный    agents-md              (0 блок., 0 пред.) \n"
               "BLOCK code_not_emitted         [lint] src/uploader.py: M-UPLOAD: код UPL.START объявлен в <log-codes>, но в коде не эмитится\n"
               "WARN  event_never_seen         [trace] src/uploader.py: M-UPLOAD: событие UPL.START ни разу не встретилось в логе прогона\n"
               "пропущен   contract-diff          не задан --base-ref\n"
               "итог: блокирующих 1, предупреждений 1\n")
        lines = run_loop.feedback_lines(out)
        self.assertTrue(any(l.startswith("красный") for l in lines))
        self.assertTrue(any(l.startswith("BLOCK code_not_emitted") for l in lines))
        self.assertFalse(any(l.startswith("WARN") for l in lines))
        self.assertFalse(any(l.startswith("зелёный") for l in lines))
        self.assertEqual(lines[-1], "итог: блокирующих 1, предупреждений 1")

    def test_truncates_long_output(self):
        out = "\n".join(f"BLOCK c{i} [lint] a: m" for i in range(100)) + "\nитог: блокирующих 100"
        lines = run_loop.feedback_lines(out, limit=10)
        self.assertEqual(len(lines), 11)
        self.assertIn("показаны первые 10", lines[-1])

    def test_falls_back_to_tail_when_nothing_matched(self):
        self.assertEqual(run_loop.feedback_lines("boom\nboom2"), ["boom", "boom2"])


if __name__ == "__main__":
    unittest.main()
