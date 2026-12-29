"""Тесты примера mini: настройки, хранилище, загрузка с повторами."""
import hashlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.environ["GRACE_ROOT"])
import src.log as L  # noqa: E402
import src.upload.storage as S  # noqa: E402
from src.config import load_config  # noqa: E402
from src.upload.upload import upload_file  # noqa: E402


class Backend(dict):
    def __init__(self, fails):
        super().__init__()
        self.fails, self.calls = fails, 0

    def __setitem__(self, k, v):
        self.calls += 1
        if self.calls <= self.fails:
            raise OSError("timeout")
        super().__setitem__(k, v)


class Base(unittest.TestCase):
    def setUp(self):
        L.stream = io.StringIO()
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def env(self, retries):
        p = mock.patch.dict(os.environ, {"UPLOAD_RETRIES": str(retries)})
        p.start()
        self.addCleanup(p.stop)

    def upload(self, fails):
        path = Path(self.dir.name) / "a.bin"
        path.write_bytes(b"data")
        S.backend = Backend(fails)
        return upload_file(str(path), "c-1"), path


class ConfigTest(Base):
    def test_defaults(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("UPLOAD_RETRIES", None)
            self.assertEqual(load_config("c").retries, 3)

    def test_bounds(self):
        for ok in (1, 10):
            self.env(ok)
            self.assertEqual(load_config("c").retries, ok)
        for bad in (0, 11):
            self.env(bad)
            with self.assertRaises(ValueError):
                load_config("c")


class StorageTest(Base):
    def test_put_returns_checksum(self):
        S.backend = {}
        self.assertEqual(S.put("k", b"x", "c"), hashlib.sha256(b"x").hexdigest())
        self.assertEqual(S.backend, {"k": b"x"})


class UploadTest(Base):
    def test_success_removes_file(self):
        res, path = self.upload(fails=0)
        self.assertEqual((res.ok, res.attempts), (True, 1))
        self.assertFalse(path.exists())
        self.assertEqual(S.backend["a.bin"], b"data")

    def test_retry_then_success(self):
        res, _ = self.upload(fails=1)
        self.assertEqual((res.ok, res.attempts), (True, 2))

    def test_at_least_three_retries_even_if_configured_less(self):
        self.env(1)
        res, path = self.upload(fails=99)
        self.assertFalse(res.ok)
        self.assertGreaterEqual(S.backend.calls, 4)
        self.assertTrue(path.exists(), "потерянный пакет не удаляют")

    def test_configured_retries_are_used(self):
        self.env(5)
        self.upload(fails=99)
        self.assertEqual(S.backend.calls, 6)


if __name__ == "__main__":
    unittest.main()
