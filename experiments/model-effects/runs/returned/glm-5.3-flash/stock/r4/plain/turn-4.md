<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 6416, "completion_tokens": 2968, "total_tokens": 9384, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 409}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0020432, "allowance": 0.0020432, "tokens": {"input": 3056, "output": 2968, "reasoning": 409, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток на qty",
      "check": "test",
      "why_check": "в логе видна запись APP.IN с дельтой free, равной qty",
      "expect": [
        {"match": {"event": "APP.IN", "detail.free_delta": {"eq": 2}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "in для товара, которого раньше не было, создаёт его",
      "check": "test",
      "why_check": "запись APP.IN с признаком created=true",
      "expect": [
        {"match": {"event": "APP.IN", "detail.created": true}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "out списывает из свободного остатка, до нуля включительно",
      "check": "test",
      "why_check": "запись APP.OUT с дельтой free, равной -qty",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.free_delta": {"lt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "out при нехватке или отсутствии товара не проходит и ничего не меняет",
      "check": "test",
      "why_check": "запись APP.REJECT с op=out; для отклонённых номеров нет записи APP.OUT",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "out"}, "min": 1},
        {"none": {"event": "APP.OUT", "detail.op_index": {"in": [2, 3]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "reserve переносит qty из free в reserved",
      "check": "test",
      "why_check": "запись APP.RESERVE с дельтами free=-qty и reserved=+qty",
      "expect": [
        {"match": {"event": "APP.RESERVE", "detail.free_delta": {"lt": 0}, "detail.reserved_delta": {"gt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "reserve при нехватке, отсутствии товара или занятом id не проходит",
      "check": "test",
      "why_check": "запись APP.REJECT с op=reserve",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "reserve"}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "cancel возвращает резерв в свободный остаток",
      "check": "test",
      "why_check": "запись APP.CANCEL с дельтами free=+qty и reserved=-qty",
      "expect": [
        {"match": {"event": "APP.CANCEL", "detail.free_delta": {"gt": 0}, "detail.reserved_delta": {"lt": 0}}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "cancel без действующего резерва с таким id не проходит",
      "check": "test",
      "why_check": "запись APP.REJECT с op=cancel и причиной unknown_id",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "cancel", "detail.reason": "unknown_id"}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "номер каждой непрошедшей операции попадает в failed, прошедшей — нет",
      "check": "test",
      "why_check": "каждой APP.REJECT соответствует detail.op_index и запись APP.FAILED; для номера, который во всех сценариях отклонён (5), записи APP.OK быть не должно",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op_index": {"exists": true}}, "min": 1},
        {"match": {"event": "APP.FAILED", "detail.op_index": {"eq": 5}}, "min": 1},
        {"none": {"event": "APP.OK", "detail.op_index": {"eq": 5}}}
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

    reserves = {}
    failed = []

    ops = data.get("ops", [])
    for i, op in enumerate(ops):
        kind = op.get("op")
        sku = op.get("sku")
        qty = op.get("qty")

        if kind == "in":
            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
                created = True
            else:
                created = False
            stock[sku]["free"] += qty
            emit("M-APP", "APP.IN", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"op_index": i, "sku": sku, "qty": qty,
                         "free_delta": qty, "created": created})
            emit("M-APP", "APP.OK", "c-9", level="INFO", req=["REQ-0005"],
                 detail={"op_index": i})
            continue

        if kind == "out":
            if sku not in stock or stock[sku]["free"] < qty:
                reason = "no_sku" if sku not in stock else "not_enough_free"
                emit("M-APP", "APP.REJECT", "c-4", level="WARN", req=["REQ-0002"],
                     detail={"op_index": i, "op": "out", "reason": reason})
                failed.append(i)
                emit("M-APP", "APP.FAILED", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            else:
                stock[sku]["free"] -= qty
                emit("M-APP", "APP.OUT", "c-3", level="INFO", req=["REQ-0002"],
                     detail={"op_index": i, "sku": sku, "qty": qty,
                             "free_delta": -qty})
                emit("M-APP", "APP.OK", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            continue

        if kind == "reserve":
            if sku not in stock:
                reason = "no_sku"
            elif stock[sku]["free"] < qty:
                reason = "not_enough_free"
            elif op.get("id") in reserves:
                reason = "duplicate_id"
            else:
                reason = None
            if reason is not None:
                emit("M-APP", "APP.REJECT", "c-6", level="WARN", req=["REQ-0003"],
                     detail={"op_index": i, "op": "reserve", "reason": reason})
                failed.append(i)
                emit("M-APP", "APP.FAILED", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            else:
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                reserves[op["id"]] = {"sku": sku, "qty": qty}
                emit("M-APP", "APP.RESERVE", "c-5", level="INFO", req=["REQ-0003"],
                     detail={"op_index": i, "id": op["id"], "sku": sku, "qty": qty,
                             "free_delta": -qty, "reserved_delta": qty})
                emit("M-APP", "APP.OK", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            continue

        if kind == "cancel":
            rid = op.get("id")
            if rid not in reserves:
                emit("M-APP", "APP.REJECT", "c-8", level="WARN", req=["REQ-0004"],
                     detail={"op_index": i, "op": "cancel", "reason": "unknown_id"})
                failed.append(i)
                emit("M-APP", "APP.FAILED", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            else:
                r = reserves.pop(rid)
                stock[r["sku"]]["free"] += r["qty"]
                stock[r["sku"]]["reserved"] -= r["qty"]
                emit("M-APP", "APP.CANCEL", "c-7", level="INFO", req=["REQ-0004"],
                     detail={"op_index": i, "id": rid, "sku": r["sku"], "qty": r["qty"],
                             "free_delta": r["qty"], "reserved_delta": -r["qty"]})
                emit("M-APP", "APP.OK", "c-9", level="INFO", req=["REQ-0005"],
                     detail={"op_index": i})
            continue

        emit("M-APP", "APP.REJECT", "c-9", level="WARN", req=["REQ-0005"],
             detail={"op_index": i, "op": kind, "reason": "unknown_op"})
        failed.append(i)
        emit("M-APP", "APP.FAILED", "c-9", level="INFO", req=["REQ-0005"],
             detail={"op_index": i})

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
      {"op": "in", "sku": "bolt", "qty": 4},
      {"op": "out", "sku": "bolt", "qty": 4},
      {"op": "out", "sku": "bolt", "qty": 1},
      {"op": "out", "sku": "ghost", "qty": 1}
    ]
  },
  {
    "stock": {"nut": 2},
    "ops": [
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 2},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r2", "sku": "nut", "qty": 1},
      {"op": "reserve", "id": "r3", "sku": "ghost", "qty": 1},
      {"op": "cancel", "id": "r1"},
      {"op": "cancel", "id": "r1"}
    ]
  }
]
>>>
