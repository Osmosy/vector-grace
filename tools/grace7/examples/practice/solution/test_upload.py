import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import src.log as log
import src.upload.storage as storage
from src.upload.upload import upload_file


class FailsFirst(dict):
    """Хранилище, которое не принимает первые `fails` записей."""

    def __init__(self, fails):
        super().__init__()
        self.fails = fails

    def __setitem__(self, key, value):
        if self.fails:
            self.fails -= 1
            raise OSError("timeout")
        super().__setitem__(key, value)


class Upload(unittest.TestCase):
    def upload(self, fails, retries="3"):
        store = FailsFirst(fails)
        path = Path(tempfile.mkdtemp()) / "a.bin"
        path.write_bytes(b"data")
        with mock.patch.object(storage, "backend", store), mock.patch.object(log, "stream", io.StringIO()), \
                mock.patch.dict(os.environ, {"UPLOAD_RETRIES": retries}):
            return upload_file(str(path), "c-test"), store

    def test_file_is_in_storage_after_a_failed_attempt(self):
        result, store = self.upload(fails=1)
        self.assertTrue(result.ok)
        self.assertEqual(store["a.bin"], b"data")  # смотрим в хранилище, а не на слова программы о себе

    def test_three_retries_even_if_configured_less(self):
        result, _ = self.upload(fails=3, retries="1")
        self.assertTrue(result.ok)


if __name__ == "__main__":
    unittest.main()
