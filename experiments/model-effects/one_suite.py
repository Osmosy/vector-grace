"""Запускает названные тесты набора на проекте и печатает список упавших. Отдельный процесс: код может зависнуть."""
import importlib.util
import json
import sys
import unittest

root, suite, *names = sys.argv[1:]
sys.path.insert(0, root)
spec = importlib.util.spec_from_file_location("suite", suite)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
bad = []
for name in names:
    res = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromName(name, mod).run(res)
    if not res.wasSuccessful() or res.testsRun == 0:
        bad.append(name)
print("\nИТОГ " + json.dumps(bad))
