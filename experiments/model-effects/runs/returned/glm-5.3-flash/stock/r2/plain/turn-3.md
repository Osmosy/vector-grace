<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 4497, "completion_tokens": 3599, "total_tokens": 8096, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 183}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00247405, "allowance": 0.00247405, "tokens": {"input": 4497, "output": 3599, "reasoning": 183, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток на qty",
      "check": "test",
      "why_check": "В логе после APP.IN видны свободный остаток до и после; разность равна qty",
      "expect": [
        {"match": {"event": "APP.IN", "detail.after_free": {"gte": 1}}, "min": 1},
        {"match": {"event": "APP.IN", "detail.delta": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "in создаёт товар, которого раньше не было",
      "check": "test",
      "why_check": "В логе есть APP.IN с before_exists=false, после — товар существует",
      "expect": [
        {"match": {"event": "APP.IN", "detail.before_exists": false}, "min": 1},
        {"match": {"event": "APP.IN", "detail.before_exists": false, "detail.after_exists": true}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "out списывает из свободного остатка и не трогает резерв",
      "check": "test",
      "why_check": "В APP.OUT видны free до/после и reserved до/после; free падает на qty, reserved не меняется",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.delta": {"lt": 0}}, "min": 1},
        {"match": {"event": "APP.OUT", "detail.reserved_delta": 0}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "out может списать всё до нуля",
      "check": "test",
      "why_check": "Есть прошедший APP.OUT с after_free=0",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.after_free": 0}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "out не проходит, если не хватает свободного остатка или товара нет",
      "check": "test",
      "why_check": "Неудачные операции видны как APP.REJECT с reason insufficient (before_free=0, after_free=0 — ничего не списалось) и no_sku (товара нет, остатки нулевые)",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "insufficient"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "insufficient", "detail.before_free": 0, "detail.after_free": 0}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "no_sku"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "out", "detail.reason": "no_sku", "detail.before_free": 0, "detail.after_free": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "reserve переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "В APP.RESERVE видны free до/после и reserved до/после: free падает на qty, reserved растёт на qty",
      "expect": [
        {"match": {"event": "APP.RESERVE", "detail.free_delta": {"lt": 0}}, "min": 1},
        {"match": {"event": "APP.RESERVE", "detail.reserved_delta": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "reserve не проходит при нехватке, отсутствии товара или дублирующемся id",
      "check": "test",
      "why_check": "APP.REJECT с op=reserve и reasonами insufficient/no_sku/duplicate_id, при этом резервы и остатки не меняются",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "duplicate_id"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "insufficient"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.reason": "no_sku"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "reserve", "detail.free_delta": 0, "detail.reserved_delta": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C8",
      "text": "cancel возвращает резерв в свободный остаток",
      "check": "test",
      "why_check": "В APP.CANCEL видны free до/после и reserved до/после: free растёт на qty, reserved падает на qty",
      "expect": [
        {"match": {"event": "APP.CANCEL", "detail.free_delta": {"gt": 0}}, "min": 1},
        {"match": {"event": "APP.CANCEL", "detail.reserved_delta": {"lt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C9",
      "text": "cancel не проходит, если нет действующего резерва с таким id",
      "check": "test",
      "why_check": "APP.REJECT с op=cancel и reason=no_reservation; повторный cancel того же id отклоняется",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "cancel", "detail.reason": "no_reservation"}, "min": 1},
        {"match": {"event": "APP.REJECT", "detail.op": "cancel", "detail.free_delta": 0, "detail.reserved_delta": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C10",
      "text": "Каждая непрошедшая операция попадает в failed с её номером, прошедшие — нет",
      "check": "test",
      "why_check": "Каждая операция логируется с индексом; APP.REJECT несёт detail.index, APP.ACCEPTED — свой; итоговый APP.FAILED_LIST совпадает с набором индексов REJECT",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.index": {"exists": true}}, "min": 1},
        {"match": {"event": "APP.FAILED_LIST", "detail.failed": {"exists": true}}, "min": 1}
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
        stock[sku] = {"free": qty, "reserved": 0}

    reservations = {}
    failed = []

    for idx, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        cid = f"c-{idx}"
        ok = False
        detail = {"op": kind, "index": idx}

        if kind == "in":
            sku, qty = op["sku"], op["qty"]
            before = stock.get(sku)
            before_free = before["free"] if before else 0
            before_exists = sku in stock
            entry = stock.setdefault(sku, {"free": 0, "reserved": 0})
            entry["free"] += qty
            ok = True
            detail.update({
                "sku": sku, "qty": qty,
                "before_exists": before_exists, "after_exists": True,
                "before_free": before_free, "after_free": entry["free"],
                "delta": qty,
            })
            emit("M-APP", "APP.IN", cid, level="INFO", req=["REQ-0001"], detail=detail)

        elif kind == "out":
            sku, qty = op["sku"], op["qty"]
            entry = stock.get(sku)
            if entry is None:
                detail.update({"sku": sku, "qty": qty, "reason": "no_sku",
                               "before_free": 0, "after_free": 0,
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0002", "REQ-0005"], detail=detail)
            elif entry["free"] < qty:
                detail.update({"sku": sku, "qty": qty, "reason": "insufficient",
                               "before_free": entry["free"], "after_free": entry["free"],
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0002", "REQ-0005"], detail=detail)
            else:
                before_free = entry["free"]
                before_reserved = entry["reserved"]
                entry["free"] -= qty
                ok = True
                detail.update({"sku": sku, "qty": qty,
                               "before_free": before_free, "after_free": entry["free"],
                               "delta": -qty,
                               "before_reserved": before_reserved, "after_reserved": entry["reserved"],
                               "reserved_delta": 0})
                emit("M-APP", "APP.OUT", cid, level="INFO", req=["REQ-0002"], detail=detail)

        elif kind == "reserve":
            rid, sku, qty = op["id"], op["sku"], op["qty"]
            entry = stock.get(sku)
            if rid in reservations:
                detail.update({"id": rid, "sku": sku, "qty": qty, "reason": "duplicate_id",
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0003", "REQ-0005"], detail=detail)
            elif entry is None:
                detail.update({"id": rid, "sku": sku, "qty": qty, "reason": "no_sku",
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0003", "REQ-0005"], detail=detail)
            elif entry["free"] < qty:
                detail.update({"id": rid, "sku": sku, "qty": qty, "reason": "insufficient",
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0003", "REQ-0005"], detail=detail)
            else:
                before_free = entry["free"]
                before_reserved = entry["reserved"]
                entry["free"] -= qty
                entry["reserved"] += qty
                reservations[rid] = {"sku": sku, "qty": qty}
                ok = True
                detail.update({"id": rid, "sku": sku, "qty": qty,
                               "before_free": before_free, "after_free": entry["free"],
                               "free_delta": -qty,
                               "before_reserved": before_reserved, "after_reserved": entry["reserved"],
                               "reserved_delta": qty})
                emit("M-APP", "APP.RESERVE", cid, level="INFO", req=["REQ-0003"], detail=detail)

        elif kind == "cancel":
            rid = op["id"]
            res = reservations.get(rid)
            if res is None:
                detail.update({"id": rid, "reason": "no_reservation",
                               "free_delta": 0, "reserved_delta": 0})
                emit("M-APP", "APP.REJECT", cid, level="WARN", req=["REQ-0004", "REQ-0005"], detail=detail)
            else:
                sku, qty = res["sku"], res["qty"]
                entry = stock[sku]
                before_free = entry["free"]
                before_reserved = entry["reserved"]
                entry["free"] += qty
                entry["reserved"] -= qty
                del reservations[rid]
                ok = True
                detail.update({"id": rid, "sku": sku, "qty": qty,
                               "before_free": before_free, "after_free": entry["free"],
                               "free_delta": qty,
                               "before_reserved": before_reserved, "after_reserved": entry["reserved"],
                               "reserved_delta": -qty})
                emit("M-APP", "APP.CANCEL", cid, level="INFO", req=["REQ-0004"], detail=detail)

        if ok:
            emit("M-APP", "APP.ACCEPTED", cid, level="INFO", req=["REQ-0005"], detail={"index": idx, "op": kind})
        else:
            failed.append(idx)

    emit("M-APP", "APP.FAILED_LIST", "c-final", level="INFO", req=["REQ-0005"], detail={"failed": failed})

    return {"stock": stock, "failed": failed}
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
    "stock": {},
    "ops": [
      {"op": "in", "sku": "bolt", "qty": 3},
      {"op": "out", "sku": "bolt", "qty": 3},
      {"op": "out", "sku": "bolt", "qty": 1},
      {"op": "out", "sku": "screw", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1},
      {"op": "reserve", "id": "r2", "sku": "screw", "qty": 1},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {"nut": 5},
    "ops": [
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r2", "sku": "nut", "qty": 5},
      {"op": "cancel", "id": "r1"},
      {"op": "cancel", "id": "r1"},
      {"op": "out", "sku": "nut", "qty": 5},
      {"op": "out", "sku": "nut", "qty": 1}
    ]
  }
]
>>>
