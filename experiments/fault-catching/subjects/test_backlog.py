"""Тесты примера backlog: обработка порциями и снимок очереди."""
import io
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.environ["GRACE_ROOT"])
import src.log as L  # noqa: E402
from src.worker import Worker  # noqa: E402

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


class WorkerTest(unittest.TestCase):
    def setUp(self):
        L.stream = io.StringIO()

    def test_queue_is_drained_within_capacity(self):
        w = Worker(5)
        rec = w.hour([T0] * 3, T0 + timedelta(hours=1))
        self.assertEqual(len(w.queue), 0)
        self.assertEqual((rec["detail"]["depth"], rec["detail"]["oldest_age_s"]), (0, 0))

    def test_overflow_stays_and_ages(self):
        w = Worker(2)
        rec = w.hour([T0 + timedelta(minutes=m) for m in (0, 10, 20)], T0 + timedelta(hours=1))
        self.assertEqual(list(w.queue), [T0 + timedelta(minutes=20)], "первыми уходят старые")
        self.assertEqual((rec["detail"]["processed"], rec["detail"]["oldest_age_s"]), (2, 2400))


if __name__ == "__main__":
    unittest.main()
