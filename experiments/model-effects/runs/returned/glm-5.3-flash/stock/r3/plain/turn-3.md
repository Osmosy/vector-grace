<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4959, "completion_tokens": 4439, "total_tokens": 9398, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 820}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00269455, "allowance": 0.00269455, "tokens": {"input": 2719, "output": 4439, "reasoning": 820, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция 'in' увеличивает свободный остаток на qty, и это видно в логе",
      "check": "test",
      "why_check": "в логе фиксируются event APP.IN с detail.qty и detail.free_after — свободный остаток после операции; сравнение с prior free доказывает прирост",
      "expect": [
        {"match": {"event": "APP.IN", "detail.sku": "nut", "detail.qty": 2, "detail.free_after": 7}, "min": 1},
        {"match": {"event": "APP.IN", "detail.sku": "nut", "detail.free_before": 5}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "'in' для товара, которого раньше не было, создаёт его",
      "check": "test",
      "why_check": "в логе для нового товара free_before = 0 и запись о добавлении SKU в stock",
      "expect": [
        {"match": {"event": "APP.IN", "detail.sku": "newsku", "detail.free_before": 0, "detail.free_after": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.STOCK_ADDED", "detail.sku": "newsku"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "'out' списывает только из свободного остатка, до нуля можно",
      "check": "test",
      "why_check": "в логе APP.OUT содержит detail.free_before, detail.free_after и detail.reserved_after; free_after = 0 допустимо, а reserved_after не меняется",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.sku": "x", "detail.free_after": 0}, "min": 1},
        {"none": {"event": "APP.OUT", "detail.free_after": {"lt": 0}}},
        {"none": {"event": "APP.OUT", "detail.reserved_delta": {"gt": 0}}}
      ]
    },
    {
      "id": "C4",
      "text": "'out' не проходит, если свободного остатка не хватает или товара нет",
      "check": "test",
      "why_check": "неудачная операция даёт APP.REJECT с detail.op='out' и detail.reason, и не даёт APP.OUT; номер попадает в failed",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "insufficient_free"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "unknown_sku"}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.accepted": true}},
        {"none": {"event": "APP.OUT", "detail.accepted": false}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "'reserve' переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "в логе APP.RESERVE видно detail.free_before, detail.free_after, detail.reserved_after; free уменьшился ровно на qty, резерв вырос на qty",
      "expect": [
        {"match": {"event": "APP.RESERVE", "detail.id": "r1", "detail.sku": "nut", "detail.qty": 3, "detail.free_before": 6, "detail.free_after": 3, "detail.reserved_after": 3}, "min": 1},
        {"none": {"event": "APP.RESERVE", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C6",
      "text": "'reserve' не проходит при нехватке, отсутствии товара или действующем id",
      "check": "test",
      "why_check": "APP.REJECT с detail.op='reserve' и соответствующими reason; повторный reserve с тем же id отклоняется с reason='duplicate_id'",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "insufficient_free"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "unknown_sku"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "duplicate_id", "detail.id": "r1"}, "min": 1},
        {"none": {"event": "APP.RESERVE", "detail.reason": {"exists": true}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "'cancel' возвращает резерв в свободный остаток",
      "check": "test",
      "why_check": "в логе APP.CANCEL видно detail.reserved_before, detail.reserved_after=0 и detail.free_after = free_before + qty",
      "expect": [
        {"match": {"event": "APP.CANCEL", "detail.id": "r1", "detail.sku": "nut", "detail.reserved_after": 0, "detail.free_after": 6}, "min": 1},
        {"match": {"event": "APP.CANCEL", "detail.reserved_before": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "'cancel' не проходит, если действующего резерва с таким id нет",
      "check": "test",
      "why_check": "APP.REJECT с detail.op='cancel', detail.reason='unknown_id'; APP.CANCEL для этого id отсутствует",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "cancel", "detail.reason": "unknown_id"}, "min": 1},
        {"none": {"event": "APP.CANCEL", "detail.id": "nope"}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Номер каждой непрошедшей операции есть в failed, номера прошедших — нет",
      "check": "test",
      "why_check": "каждая запись лога несёт detail.index; APP.REJECT помечен detail.accepted=false, APP.OP_DONE — accepted=true; наборы не пересекаются",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.index": {"gte": 0}, "detail.accepted": false}, "min": 1},
        {"match": {"event": "APP.OP_DONE", "detail.index": {"gte": 0}, "detail.accepted": true}, "min": 1},
        {"none": {"event": "APP.OP_DONE", "detail.accepted": false}},
        {"none": {"event": "APP.REJECT", "detail.accepted": true}}
      ]
    },
    {
      "id": "C10",
      "text": "Итоговый failed отсортирован по возрастанию и содержит ровно индексы отклонённых операций",
      "check": "test",
      "why_check": "в конце лога запись APP.RESULT с detail.failed; количество APP.REJECT совпадает с длиной failed",
      "expect": [
        {"match": {"event": "APP.RESULT", "detail.failed": [3, 5, 6]}, "min": 1},
        {"match": {"event": "APP.RESULT", "detail.stock.nut.reserved": 0, "detail.stock.nut.free": 6}, "min": 1}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
from src.log import emit


def solve(data: dict) -> dict:
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0, "reserves": []}
    failed = []

    def reject(index, op, reason, **extra):
        detail = {"index": index, "op": op, "reason": reason, "accepted": False}
        detail.update(extra)
        emit("M-APP", "APP.REJECT", "c-reject", level="INFO",
             req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"], detail=detail)
        failed.append(index)

    def done(index, op):
        emit("M-APP", "APP.OP_DONE", "c-done", level="INFO", req=["REQ-0005"],
             detail={"index": index, "op": op, "accepted": True})

    for i, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")
        if kind == "in":
            if sku in stock:
                free_before = stock[sku]["free"]
            else:
                free_before = 0
                emit("M-APP", "APP.STOCK_ADDED", "c-add", level="INFO", req=["REQ-0001"],
                     detail={"index": i, "sku": sku})
            stock.setdefault(sku, {"free": 0, "reserved": 0, "reserves": []})
            stock[sku]["free"] = free_before + qty
            emit("M-APP", "APP.IN", "c-in", level="INFO", req=["REQ-0001", "REQ-0005"],
                 detail={"index": i, "sku": sku, "qty": qty,
                         "free_before": free_before, "free_after": stock[sku]["free"]})
            done(i, "in")
        elif kind == "out":
            if sku not in stock:
                reject(i, "out", "unknown_sku", sku=sku, qty=qty)
            elif stock[sku]["free"] < qty:
                reject(i, "out", "insufficient_free", sku=sku, qty=qty, free=stock[sku]["free"])
            else:
                free_before = stock[sku]["free"]
                stock[sku]["free"] = free_before - qty
                emit("M-APP", "APP.OUT", "c-out", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"index": i, "sku": sku, "qty": qty, "free_before": free_before,
                             "free_after": stock[sku]["free"],
                             "reserved_after": stock[sku]["reserved"], "reserved_delta": 0})
                done(i, "out")
        elif kind == "reserve":
            rid = op.get("id")
            if sku not in stock:
                reject(i, "reserve", "unknown_sku", id=rid, sku=sku, qty=qty)
            elif rid in _active_ids(stock):
                reject(i, "reserve", "duplicate_id", id=rid, sku=sku, qty=qty)
            elif stock[sku]["free"] < qty:
                reject(i, "reserve", "insufficient_free", id=rid, sku=sku, qty=qty,
                       free=stock[sku]["free"])
            else:
                free_before = stock[sku]["free"]
                stock[sku]["free"] = free_before - qty
                stock[sku]["reserved"] += qty
                stock[sku]["reserves"].append({"id": rid, "qty": qty})
                emit("M-APP", "APP.RESERVE", "c-res", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"index": i, "id": rid, "sku": sku, "qty": qty,
                             "free_before": free_before, "free_after": stock[sku]["free"],
                             "reserved_after": stock[sku]["reserved"]})
                done(i, "reserve")
        elif kind == "cancel":
            rid = op.get("id")
            found = None
            for sku_key, rec in stock.items():
                for r in rec["reserves"]:
                    if r["id"] == rid:
                        found = (sku_key, r)
                        break
                if found:
                    break
            if found is None:
                reject(i, "cancel", "unknown_id", id=rid)
            else:
                sku_key, r = found
                rec = stock[sku_key]
                reserved_before = rec["reserved"]
                rec["reserved"] -= r["qty"]
                free_before = rec["free"]
                rec["free"] = free_before + r["qty"]
                rec["reserves"].remove(r)
                emit("M-APP", "APP.CANCEL", "c-can", level="INFO", req=["REQ-0004", "REQ-0005"],
                     detail={"index": i, "id": rid, "sku": sku_key, "qty": r["qty"],
                             "reserved_before": reserved_before,
                             "reserved_after": rec["reserved"],
                             "free_before": free_before, "free_after": rec["free"]})
                done(i, "cancel")

    result_stock = {sku: {"free": rec["free"], "reserved": rec["reserved"]}
                    for sku, rec in stock.items()}
    emit("M-APP", "APP.RESULT", "c-result", level="INFO", req=["REQ-0005"],
         detail={"failed": list(failed), "stock": result_stock})
    return {"stock": result_stock, "failed": failed}


def _active_ids(stock):
    ids = set()
    for rec in stock.values():
        for r in rec["reserves"]:
            ids.add(r["id"])
    return ids
>>>

<<<FILE scenario.json
[
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {"nut": 4},
    "ops": [
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "in", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 7},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 6},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
      {"op": "cancel", "id": "zz"},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {},
    "ops": [
      {"op": "in", "sku": "nut", "qty": 1},
      {"op": "in", "sku": "newsku", "qty": 3},
      {"op": "in", "sku": "nut", "qty": 5},
      {"op": "out", "sku": "ghost", "qty": 1},
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "out", "sku": "nut", "qty": 9},
      {"op": "reserve", "id": "r9", "sku": "ghost", "qty": 1}
    ]
  },
  {
    "stock": {},
    "ops": [
      {"op": "in", "sku": "x", "qty": 1},
      {"op": "out", "sku": "x", "qty": 1}
    ]
  },
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
      {"op": "cancel", "id": "r1"}
    ]
  }
]
>>>
