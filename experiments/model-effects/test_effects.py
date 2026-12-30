"""Самопроверка замеров на поддельных ответах: без сети, ключей и моделей."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common  # noqa: E402
import measure  # noqa: E402
import prompts  # noqa: E402
import run  # noqa: E402

REF = (HERE / "tasks/payments/reference.py").read_text(encoding="utf-8")
APP = "from src.log import emit\n" + REF.replace(
    '        results.append({"id": pid, "status": "rejected" if reason else "done", "reason": reason})\n',
    '        results.append({"id": pid, "status": "rejected" if reason else "done", "reason": reason})\n'
    '        emit("M-APP", "APP.PAY", "c-1", req=["REQ-0002"], detail={"known": p.get("from") in bal and p.get("to") in bal, "reason": reason,'
    ' "amount": float(amount or 0), "left": float(min(bal.values())), "moved": bal != before})\n').replace(
    "        pid, reason = p.get(\"id\"), None\n", "        pid, reason = p.get(\"id\"), None\n        before = dict(bal)\n").replace(
    '            results.append({"id": pid, "status": "duplicate", "reason": None})\n',
    '            results.append({"id": pid, "status": "duplicate", "reason": None})\n            emit("M-APP", "APP.DUP", "c-1", req=["REQ-0001"], detail={"moved": bal != before})\n')
SCENARIO = [{"accounts": {"A": 3000, "B": 0}, "payments": [dict(zip(("id", "from", "to", "amount"), p)) for p in (
    ("1", "A", "B", 1000), ("1", "A", "B", 1000), ("2", "A", "X", 1), ("3", "A", "B", 1001), ("4", "B", "A", 1000), ("5", "B", "A", 5))]}]


def claim(match, none, counter):
    c = {"id": "C1", "text": "x", "check": "test", "why_check": "видно в логе", "expect": [{"match": match, "min": 1}]}
    if none:
        c["expect"].append({"none": none})
        c["counterexample"] = {"text": "нарушено", "log": [counter]}
    return [c]


def claims(strong):
    pay = lambda **d: {"event": "APP.PAY", **{f"detail.{k}": v for k, v in d.items()}}
    rec = lambda **d: {"event": "APP.PAY", "detail": d}
    data = {"REQ-0001": ({"event": "APP.DUP"}, {"event": "APP.DUP", "detail.moved": True}, {"event": "APP.DUP", "detail": {"moved": True}}),
            "REQ-0002": (pay(reason="no_account"), pay(known=False, reason={"ne": "no_account"}), rec(known=False, reason=None)),
            "REQ-0003": (pay(reason="limit"), pay(amount={"gt": 1000}, moved=True), rec(amount=1001, moved=True)),
            "REQ-0004": (pay(reason="funds"), pay(left={"lt": 0}), rec(left=-1)),
            "REQ-0005": (pay(reason="limit", moved=False), pay(reason={"in": ["no_account", "limit", "funds"]}, moved=True), rec(reason="limit", moved=True))}
    return {r: claim(m, n if strong else None, c) for r, (m, n, c) in data.items()}


def block(path, body):
    return f"<<<FILE {path}\n{body}\n>>>\n"


CART = (HERE / "tasks/cart/reference.py").read_text(encoding="utf-8")
CART_PLAIN = "from src.log import emit\n" + CART.replace("    return {", '    emit("M-APP", "APP.CART", "c-1", req=["REQ-0001"], detail={"sum_ok": subtotal == sum(i["price"] * i["qty"] for i in data["items"]),'
                                                         ' "ship": shipping, "after": subtotal - discount})\n    return {')
CART_RETURNED = "from src.log import emit\n" + CART.replace("def solve", "def compute") + """

def prove(data, result):
    good = sum(i["price"] * i["qty"] for i in data["items"])
    emit("M-APP", "APP.CART", "c-1", req=["REQ-0001"], detail={"sum_ok": bool(result) and result["subtotal"] == good,
         "ship": result["shipping"] if result else None, "after": result["subtotal"] - result["discount"] if result else None})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
"""
CART_CLAIMS = {f"REQ-000{n}": claim({"event": "APP.CART", "detail.sum_ok": True}, {"event": "APP.CART", "detail.sum_ok": False},
                                    {"event": "APP.CART", "detail": {"sum_ok": False}}) for n in range(1, 6)}
CART_INPUTS = [{"items": [{"sku": "a", "price": 999, "qty": 2}], "coupon": c, "member": m} for c, m in ((None, False), ("SALE10", True), (None, True))]


TESTS = '''import unittest
from src.app import solve

class T(unittest.TestCase):
    def test_done(self):
        self.assertEqual(solve({"accounts": {"A": 5, "B": 0}, "payments": [{"id": "1", "from": "A", "to": "B", "amount": 5}]})["balances"], {"A": 0, "B": 5})
    def test_wrong_on_purpose(self):
        self.assertEqual(solve({"accounts": {}, "payments": []}), None)
'''


class FakeApi:
    def __init__(self, break_first=False, down=()):
        self.break_first, self.down, self.log = break_first, set(down), []

    def __call__(self, key, model, msgs, temperature, max_tokens, session):
        last = msgs[-1]["content"]
        self.log.append((model, last))
        if len(self.log) in self.down:
            raise RuntimeError("не дозвонились")
        strong = "counterexample" in msgs[0]["content"]
        if "Напиши тесты" in last:
            text = block("tests/test_app.py", TESTS)
        elif "до кода, опиши утверждения" in last:
            text = block("claims.json", json.dumps(claims(strong)))
        elif "# Что сдать" in last:
            text = block("src/app.py", "```python\n" + (REF if "## Паспорт" in last else REF.replace("not amount > 0", "amount is None")) + "\n```")
        else:
            broken = self.break_first and "Проверка нашла замечания" not in last
            text = block("src/app.py", "def solve(data):\n    return 1 / 0" if broken else APP) + block("scenario.json", json.dumps(SCENARIO))
        return {"model": model, "choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}


class CartApi(FakeApi):
    """Те же ответы для задачи cart; тесты в первый раз приходят битыми."""

    def __call__(self, key, model, msgs, temperature, max_tokens, session):
        last, self.log = msgs[-1]["content"], [*self.log, (model, msgs[-1]["content"])]
        if "Напиши тесты" in last:
            text = "<<<FILE tests/test_app.py\nimport unittest\n<<<EOF"
        elif "не разобрался" in last:
            text = block("tests/test_app.py", "import unittest\nfrom src.app import solve\n\nclass T(unittest.TestCase):\n    def test_empty(self):\n"
                                              "        self.assertEqual(solve({'items': [], 'coupon': None, 'member': False})['total'], 0)\n")
        elif "до кода, опиши утверждения" in last:
            text = block("claims.json", json.dumps(CART_CLAIMS))
        else:
            text = block("src/app.py", CART_RETURNED if "prove(data, result)" in last else CART_PLAIN) + block("scenario.json", json.dumps(CART_INPUTS))
        return {"model": model, "choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}


class Effects(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def go(self, what, api, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = run.main([what, "--models", "m1,m2", "--runs", "1", "--tasks", "payments", "--runs-dir", str(self.tmp), *args], call=api)
        return rc, out.getvalue()

    def measure(self, what):
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.dict(os.environ, {"X_API_KEY": "секрет"}), \
                mock.patch.object(measure, "SAMPLE", 25):  # самопроверке хватает части ошибок
            self.assertEqual(measure.main([what, "--runs-dir", str(self.tmp), "--out", str(self.tmp)]), 0)
        return json.loads((self.tmp / f"results-{what}.json").read_text(encoding="utf-8"))

    def test_counterexample_end_to_end(self):
        api = FakeApi()
        self.assertEqual(self.go("counterexample", api)[0], 0)
        self.assertEqual([m for m, text in api.log if "Напиши тесты" in text], ["m2", "m1"], "тесты пишет другая модель")
        data = self.measure("counterexample")
        rows = {(r["model"], r["arm"]): r for r in data["rows"]}
        weak, strong = rows["m1", "plain"], rows["m1", "counterexample"]
        self.assertTrue(weak["valid"] and strong["valid"], (weak, strong))
        self.assertEqual(weak["real"], strong["real"], "код в ветках одинаков")
        self.assertGreater(strong["trace"], weak["trace"])
        self.assertEqual((strong["oracle_ok"], strong["oracle_all"]), (11, 11))
        self.assertEqual((strong["tests_fair"], strong["tests_all"]), (1, 2), "тест, красный на эталоне, не засчитан")
        self.assertEqual(data["verdict"]["verdict"], "вывода нет: мало пригодных пар")

    def test_returned_end_to_end(self):
        api = CartApi()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run.main(["returned", "--models", "m1,m2", "--runs", "1", "--tasks", "cart", "--runs-dir", str(self.tmp)], call=api), 0)
        self.assertEqual(sum("не разобрался" in t for _, t in api.log), 2, "битые тесты переспрошены по разу")
        rows = {(r["model"], r["arm"]): r for r in self.measure("returned")["rows"]}
        plain, ret = rows["m1", "plain"], rows["m1", "returned"]
        self.assertTrue(plain["valid"] and ret["valid"], (plain, ret))
        self.assertEqual((plain["trace_of_lost_result"], ret["trace_of_lost_result"]), (0, 1), "return None виден только по ответу")
        self.assertEqual(ret["tests_fair"], 1)

    def test_returned_structure(self):
        self.assertEqual(run.structure(CART_RETURNED), [])
        for old, new, word in (("def prove(data, result)", "def prove(data, result, hint=None)", "два аргумента"), ("    prove(data, result)\n", "", "solve вызывает"),
                               ("    percent =", '    emit("M-APP", "APP.X", "c-1")\n    percent =', "только внутри prove"), ("def compute", "def calc", "нет функции compute")):
            self.assertIn(word, " ".join(run.structure(CART_RETURNED.replace(old, new))), old)
        self.assertEqual(prompts.code("returned").replace(prompts.RETURNED, ""), prompts.code("plain"))

    def test_repair_loop_and_resume(self):
        api = FakeApi(break_first=True, down={1})
        self.assertEqual(self.go("counterexample", api)[0], 1)
        calls = len(api.log)
        rc, out = self.go("counterexample", api)
        self.assertEqual((rc, len(api.log)), (0, calls + 1), "повторилась только недошедшая ветка")
        info = json.loads((self.tmp / "counterexample/m1/payments/r1/plain/done.json").read_text(encoding="utf-8"))
        self.assertEqual((info["repairs"], info["problems"], info["problems_first"]), (1, [], 1))
        self.assertIn("ZeroDivisionError", next(t for _, t in api.log if "Проверка нашла замечания" in t))

    def test_masked_counterexample_is_reported_but_does_not_disqualify(self):
        weak = claims(True)
        for cs in weak.values():
            cs[0]["expect"] = cs[0]["expect"][:1]
        weak["REQ-0001"][0]["counterexample"]["log"][0]["event"] = "APP.PAY"
        (self.tmp / "claims.json").write_text(json.dumps(weak), encoding="utf-8")
        (self.tmp / "app.raw.py").write_text(APP, encoding="utf-8")
        (self.tmp / "scenario.json").write_text(json.dumps(SCENARIO), encoding="utf-8")
        said = run.diagnose(self.tmp, "payments", "counterexample")
        self.assertTrue(said and all("рядом с правильной записью" in x for x in said), said)
        self.assertEqual(run.diagnose(self.tmp, "payments", "counterexample", final=True), [])
        self.assertEqual(run.diagnose(self.tmp, "payments", "plain"), [])

    def test_arms_differ_only_by_the_counterexample(self):
        for name in common.TASKS:
            plain, counter = prompts.claims(name, "plain"), prompts.claims(name, "counterexample")
            self.assertNotIn("counterexample", plain)
            self.assertEqual(counter.replace(prompts.COUNTER, ""), plain)

    def test_models_never_see_hidden_checks(self):
        for name in (*common.TASKS, *common.NEW_TASKS):
            shown = "\n".join([prompts.claims(name, "counterexample"), prompts.tests(name), prompts.code(), prompts.code("returned"),
                               *(prompts.passport(name, a) for a in run.ARMS["passport"])])
            for kind in ("oracle", "robust") if name in common.TASKS else ("oracle",):
                for m in common.methods(HERE / "tasks" / name / f"{kind}.py"):
                    self.assertNotIn(m.split(".")[1], shown)
            for hint in ("копейк", "битая", "не меняй вход", "пустой список"):
                self.assertNotIn(hint, shown.lower())

    def test_reference_passes_everything(self):
        for name in (*common.TASKS, *common.NEW_TASKS):
            root = measure.reference(self.tmp, name)
            for kind in ("oracle", "robust") if name in common.TASKS else ("oracle",):
                suite = HERE / "tasks" / name / f"{kind}.py"
                self.assertEqual(common.failed(root, suite, common.methods(suite)), set(), (name, kind))

    def test_passport_end_to_end(self):
        self.assertEqual(self.go("passport", FakeApi())[0], 0)
        data = self.measure("passport")
        robust = {r["arm"]: r["robust"] for r in data["rows"] if r["model"] == "m1"}
        self.assertEqual((robust["serious"], robust["toy"]), (1.0, 1.0))
        self.assertLess(robust["generic"], 1.0)
        self.assertGreater(data["against_generic"]["gain"], 0)

    def test_verdict_follows_the_rule(self):
        v = lambda pairs, total=30: measure.verdict(pairs, total)["verdict"]
        self.assertEqual(v([(0.4, 0.6)] * 24 + [(0.6, 0.5)] * 6), "помогает")
        self.assertEqual(v([(0.6, 0.4)] * 24 + [(0.5, 0.6)] * 6), "вредит")
        self.assertEqual(v([(0.5, 0.55)] * 30), "заметной разницы нет", "значимо, но меньше 10 пунктов")
        self.assertEqual(v([(0.3, 0.6)] * 18 + [(0.6, 0.5)] * 12), "заметной разницы нет", "много, но случайно")
        self.assertEqual(v([(0.4, 0.9)] * 19), "вывода нет: мало пригодных пар")
        self.assertEqual(v([(0.4, 0.9)] * 20, 31), "вывода нет: мало пригодных пар")

    def test_foreign_code_sees_no_keys_and_cannot_hang(self):
        (self.tmp / "x.py").write_text("import os, json\nprint(json.dumps(sorted(os.environ)))\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"OPENCODE_GO_API_KEY": "секрет"}):
            self.assertNotIn("OPENCODE", common.sh(["x.py"], self.tmp)[1])
        (self.tmp / "y.py").write_text("while True: pass\n", encoding="utf-8")
        self.assertIsNone(common.sh(["y.py"], self.tmp, timeout=1)[0])


if __name__ == "__main__":
    unittest.main()
