<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 10382, "completion_tokens": 4534, "total_tokens": 14916, "prompt_tokens_details": {"cached_tokens": 5600}, "completion_tokens_details": {"reasoning_tokens": 235}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0031523, "allowance": 0.0031523, "tokens": {"input": 4782, "output": 4534, "reasoning": 235, "cache_read": 5600, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция 'in' увеличивает свободный остаток на qty",
      "check": "test",
      "why_check": "в логе видны события APP.IN.OK со свободным остатком до и после; разница равна qty",
      "expect": [
        {"match": {"event": "APP.IN.OK", "detail.qty": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.IN.OK", "detail.free_before": {"exists": 1}, "detail.free_after": {"exists": 1}}, "min": 1},
        {"none": {"event": "APP.IN.OK", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C2",
      "text": "Товар, которого не было, появляется после 'in'",
      "check": "test",
      "why_check": "событие APP.IN.OK для нового sku содержит флаг new_sku; в итоговом состоянии APP.STOCK.FINAL этот sku присутствует",
      "expect": [
        {"match": {"event": "APP.IN.OK", "detail.new_sku": true}, "min": 1},
        {"match": {"event": "APP.STOCK.FINAL", "detail.sku": "c", "detail.free": {"gt": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "'out' списывает из свободного остатка, не трогая резерв",
      "check": "test",
      "why_check": "событие APP.OUT.OK показывает free_after == free_before - qty и reserved_before == reserved_after",
      "expect": [
        {"match": {"event": "APP.OUT.OK", "detail.qty": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.OUT.OK", "detail.reserved_before": 0, "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Списать всё до нуля можно",
      "check": "test",
      "why_check": "существует APP.OUT.OK, после которого free_after == 0; список failed в этом прогоне не содержит индекс обнуляющей операции",
      "expect": [
        {"match": {"event": "APP.OUT.OK", "detail.sku": "b", "detail.free_after": 0}, "min": 1},
        {"match": {"event": "APP.FAILED.LIST", "detail.indices": [2]}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "'out' не проходит, если свободного остатка не хватает",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с op=out, reason=NO_FREE; свободный остаток не меняется",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "NO_FREE"}, "min": 1},
        {"none": {"event": "APP.OUT.OK", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C6",
      "text": "'out' не проходит, если товара нет вообще",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с op=out, reason=NO_SKU; этого sku нет в APP.STOCK.FINAL",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "NO_SKU"}, "min": 1},
        {"none": {"event": "APP.STOCK.FINAL", "detail.sku": "x"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C7",
      "text": "'reserve' переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "событие APP.RESERVE.OK показывает free_after == free_before - qty и reserved_after == reserved_before + qty",
      "expect": [
        {"match": {"event": "APP.RESERVE.OK", "detail.qty": {"gt": 0}}, "min": 1},
        {"none": {"event": "APP.RESERVE.OK", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C8",
      "text": "'reserve' не проходит при нехватке свободного остатка",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с op=reserve, reason=NO_FREE, и свободный остаток не уменьшился",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "NO_FREE"}, "min": 1},
        {"none": {"event": "APP.RESERVE.OK", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C9",
      "text": "'reserve' не проходит с уже действующим id",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с reason=DUP_ID, и первый резерв с этим id остаётся действующим (виден в APP.RESERVE.ACTIVE)",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "DUP_ID"}, "min": 1},
        {"match": {"event": "APP.RESERVE.ACTIVE", "detail.id": "r1", "detail.count": 1}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "'reserve' не проходит, если товара нет",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с op=reserve, reason=NO_SKU",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "NO_SKU"}, "min": 1},
        {"none": {"event": "APP.RESERVE.OK", "detail.sku": "x"}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C11",
      "text": "'cancel' возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "событие APP.CANCEL.OK показывает free_after == free_before + qty и reserved_after == reserved_before - qty",
      "expect": [
        {"match": {"event": "APP.CANCEL.OK", "detail.qty": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.CANCEL.OK", "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C12",
      "text": "'cancel' не проходит, если действующего резерва с таким id нет",
      "check": "test",
      "why_check": "появляется APP.OP.FAILED с op=cancel, reason=NO_RESERVE, и остатки не меняются",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "cancel", "detail.reason": "NO_RESERVE"}, "min": 1},
        {"none": {"event": "APP.CANCEL.OK", "detail.id": "zz"}}
      ]
    },
    {
      "id": "C13",
      "text": "После успешного cancel тот же id можно использовать заново",
      "check": "test",
      "why_check": "после APP.CANCEL.OK для id r1 следует успешный APP.RESERVE.OK с тем же id",
      "expect": [
        {"match": {"event": "APP.CANCEL.OK", "detail.id": "r1"}, "min": 1},
        {"match": {"event": "APP.RESERVE.OK", "detail.id": "r1", "detail.reused_id": true}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C14",
      "text": "Каждая непрошедшая операция попадает в failed, прошедшая — нет",
      "check": "test",
      "why_check": "каждое APP.OP.FAILED содержит detail.index; финальное событие APP.FAILED.LIST содержит ровно эти индексы по возрастанию",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.index": {"gte": 0}}, "min": 1},
        {"match": {"event": "APP.FAILED.LIST", "detail.indices": [2], "detail.sorted": true}, "min": 1}
      ]
    },
    {
      "id": "C15",
      "text": "Непрошедшая операция не меняет остатки",
      "check": "test",
      "why_check": "для каждого APP.OP.FAILED состояние остаётся прежним; в APP.STOCK.FINAL остатки совпадают с ожидаемыми",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.index": {"exists": 1}}, "min": 1},
        {"match": {"event": "APP.STOCK.FINAL", "detail.sku": "a", "detail.free": 5, "detail.reserved": 0}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def compute(data):
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}
    failed = []
    active = {}
    for i, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        sku = op.get("sku")
        if kind == "in":
            qty = op["qty"]
            item = stock.setdefault(sku, {"free": 0, "reserved": 0})
            item["free"] += qty
        elif kind == "out":
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
            elif item["free"] < qty:
                failed.append(i)
            else:
                item["free"] -= qty
        elif kind == "reserve":
            rid = op["id"]
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
            elif item["free"] < qty:
                failed.append(i)
            elif rid in active:
                failed.append(i)
            else:
                item["free"] -= qty
                item["reserved"] += qty
                active[rid] = {"sku": sku, "qty": qty}
        elif kind == "cancel":
            rid = op["id"]
            res = active.get(rid)
            if res is None:
                failed.append(i)
            else:
                item = stock[res["sku"]]
                item["reserved"] -= res["qty"]
                item["free"] += res["qty"]
                del active[rid]
    return {"stock": stock, "failed": failed}


def prove(data, result):
    stock = {sku: {"free": q, "reserved": 0} for sku, q in data.get("stock", {}).items()}
    initial = set(stock)
    failed = []
    active = {}
    cancelled = set()
    for i, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        sku = op.get("sku")
        if kind == "in":
            qty = op["qty"]
            item = stock.setdefault(sku, {"free": 0, "reserved": 0})
            before = item["free"]
            item["free"] += qty
            emit("M-APP", "APP.IN.OK", "C1", level="INFO", req=["REQ-0001"],
                 detail={"sku": sku, "qty": qty, "free_before": before,
                         "free_after": item["free"], "new_sku": sku not in initial})
        elif kind == "out":
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C6", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "op": "out", "sku": sku, "reason": "NO_SKU"})
            elif item["free"] < qty:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C5", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "op": "out", "sku": sku, "qty": qty, "reason": "NO_FREE"})
            else:
                before = item["free"]
                rb = item["reserved"]
                item["free"] -= qty
                emit("M-APP", "APP.OUT.OK", "C3", level="INFO", req=["REQ-0002"],
                     detail={"sku": sku, "qty": qty, "free_before": before, "free_after": item["free"],
                             "reserved_before": rb, "reserved_after": item["reserved"]})
        elif kind == "reserve":
            rid = op["id"]
            qty = op["qty"]
            item = stock.get(sku)
            if item is None:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C10", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "sku": sku, "reason": "NO_SKU"})
            elif item["free"] < qty:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C8", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "sku": sku, "qty": qty, "reason": "NO_FREE"})
            elif rid in active:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C9", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "op": "reserve", "id": rid, "reason": "DUP_ID"})
            else:
                before = item["free"]
                rb = item["reserved"]
                item["free"] -= qty
                item["reserved"] += qty
                active[rid] = {"sku": sku, "qty": qty}
                emit("M-APP", "APP.RESERVE.OK", "C7", level="INFO", req=["REQ-0003"],
                     detail={"id": rid, "sku": sku, "qty": qty, "free_before": before,
                             "free_after": item["free"], "reserved_before": rb,
                             "reserved_after": item["reserved"], "reused_id": rid in cancelled})
                cancelled.discard(rid)
        elif kind == "cancel":
            rid = op["id"]
            res = active.get(rid)
            if res is None:
                failed.append(i)
                emit("M-APP", "APP.OP.FAILED", "C12", level="INFO", req=["REQ-0004", "REQ-0005"],
                     detail={"index": i, "op": "cancel", "id": rid, "reason": "NO_RESERVE"})
            else:
                item = stock[res["sku"]]
                before = item["free"]
                rb = item["reserved"]
                item["reserved"] -= res["qty"]
                item["free"] += res["qty"]
                del active[rid]
                cancelled.add(rid)
                emit("M-APP", "APP.CANCEL.OK", "C11", level="INFO", req=["REQ-0004"],
                     detail={"id": rid, "sku": res["sku"], "qty": res["qty"],
                             "free_before": before, "free_after": item["free"],
                             "reserved_before": rb, "reserved_after": item["reserved"]})
    for sku in sorted(stock):
        item = stock[sku]
        emit("M-APP", "APP.STOCK.FINAL", "C2", level="INFO", req=["REQ-0001"],
             detail={"sku": sku, "free": item["free"], "reserved": item["reserved"]})
    for rid in sorted(active):
        res = active[rid]
        emit("M-APP", "APP.RESERVE.ACTIVE", "C9", level="INFO", req=["REQ-0003"],
             detail={"id": rid, "sku": res["sku"], "qty": res["qty"], "count": 1})
    emit("M-APP", "APP.FAILED.LIST", "C14", level="INFO", req=["REQ-0005"],
         detail={"indices": failed, "sorted": failed == sorted(failed)})
    if result.get("stock") != stock or result.get("failed") != failed:
        raise AssertionError("result does not match recomputation")


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
>>>

<<<FILE scenario.json
[
  {"stock": {"b": 3, "a": 5}, "ops": [{"op": "in", "sku": "c", "qty": 2}, {"op": "out", "sku": "b", "qty": 3}, {"op": "out", "sku": "a", "qty": 7}]},
  {"stock": {}, "ops": [{"op": "out", "sku": "x", "qty": 1}]},
  {"stock": {"n": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 3}]},
  {"stock": {"n": 2}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 3}]},
  {"stock": {"n": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 2}, {"op": "reserve", "id": "r1", "sku": "n", "qty": 1}]},
  {"stock": {}, "ops": [{"op": "reserve", "id": "r1", "sku": "x", "qty": 1}]},
  {"stock": {"n": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 2}, {"op": "cancel", "id": "r1"}]},
  {"stock": {"n": 5}, "ops": [{"op": "cancel", "id": "zz"}]},
  {"stock": {"n": 5}, "ops": [{"op": "reserve", "id": "r1", "sku": "n", "qty": 2}, {"op": "cancel", "id": "r1"}, {"op": "reserve", "id": "r1", "sku": "n", "qty": 2}]}
]
>>>
