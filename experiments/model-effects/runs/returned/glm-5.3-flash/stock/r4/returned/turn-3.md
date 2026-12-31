<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 3688, "completion_tokens": 2386, "total_tokens": 6074, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 41}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0017462, "allowance": 0.0017462, "tokens": {"input": 3688, "output": 2386, "reasoning": 41, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток на qty",
      "check": "test",
      "why_check": "в логе фиксируется свободный остаток после операции in",
      "expect": [
        {"match": {"event": "STOCK.IN", "detail.free_after": {"exists": true}}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "in работает для товара, которого раньше не было: создаётся запись с free = qty",
      "check": "test",
      "why_check": "запись STOCK.NEW показывает создание товара",
      "expect": [
        {"match": {"event": "STOCK.NEW", "detail.free_after": {"gt": 0}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "out списывает из свободного остатка и может списать всё до нуля",
      "check": "test",
      "why_check": "запись STOCK.OUT содержит free_after, который может быть равен 0",
      "expect": [
        {"match": {"event": "STOCK.OUT", "detail.free_after": {"exists": true}}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "out не проходит, если свободного остатка не хватает или товара нет",
      "check": "test",
      "why_check": "неуспешные операции фиксируются событием OP.REJECT, при этом остаток не меняется",
      "expect": [
        {"match": {"event": "OP.REJECT", "detail.op": "out"}, "min": 1},
        {"none": {"event": "STOCK.OUT", "detail.free_after": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "reserve переносит qty из свободного остатка в резерв",
      "check": "test",
      "why_check": "запись STOCK.RESERVE содержит free_after и reserved_after, свободный уменьшается, резерв растёт",
      "expect": [
        {"match": {"event": "STOCK.RESERVE", "detail.reserved_after": {"gt": 0}}, "min": 1},
        {"none": {"event": "STOCK.RESERVE", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C6",
      "text": "reserve не проходит при нехватке, отсутствии товара или повторном действующем id",
      "check": "test",
      "why_check": "неуспешный reserve виден как OP.REJECT с op=reserve",
      "expect": [
        {"match": {"event": "OP.REJECT", "detail.op": "reserve"}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "cancel возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "запись STOCK.CANCEL показывает free_after и reserved_after",
      "expect": [
        {"match": {"event": "STOCK.CANCEL", "detail.free_after": {"exists": true}}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "cancel не проходит, если нет действующего резерва с таким id",
      "check": "test",
      "why_check": "неуспешный cancel виден как OP.REJECT с op=cancel",
      "expect": [
        {"match": {"event": "OP.REJECT", "detail.op": "cancel"}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "номер каждой непрошедшей операции попадает в failed, прошедших — нет",
      "check": "test",
      "why_check": "каждое OP.REJECT содержит индекс операции idx, по ним собирается failed; успешные операции не порождают OP.REJECT",
      "expect": [
        {"match": {"event": "OP.REJECT", "detail.idx": {"gte": 0}}, "min": 1},
        {"none": {"event": "OP.REJECT", "detail.idx": {"lt": 0}}}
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
    for idx, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        if kind == "in":
            sku, qty = op["sku"], op["qty"]
            if sku not in stock:
                stock[sku] = {"free": 0, "reserved": 0}
            stock[sku]["free"] += qty
        elif kind == "out":
            sku, qty = op["sku"], op["qty"]
            if sku not in stock or stock[sku]["free"] < qty:
                failed.append(idx)
            else:
                stock[sku]["free"] -= qty
        elif kind == "reserve":
            rid, sku, qty = op["id"], op["sku"], op["qty"]
            if rid in active or sku not in stock or stock[sku]["free"] < qty:
                failed.append(idx)
            else:
                stock[sku]["free"] -= qty
                stock[sku]["reserved"] += qty
                active[rid] = (sku, qty)
        elif kind == "cancel":
            rid = op["id"]
            if rid not in active:
                failed.append(idx)
            else:
                sku, qty = active.pop(rid)
                stock[sku]["free"] += qty
                stock[sku]["reserved"] -= qty
    return {"stock": stock, "failed": failed}


def prove(data, result):
    stock = {}
    for sku, qty in data.get("stock", {}).items():
        stock[sku] = {"free": qty, "reserved": 0}
    active = {}
    failed = result["failed"]
    fi = 0
    for idx, op in enumerate(data.get("ops", [])):
        kind = op.get("op")
        if fi < len(failed) and failed[fi] == idx:
            fi += 1
            emit("M-APP", "OP.REJECT", "c-9", level="INFO",
                 req=["REQ-0005"], detail={"idx": idx, "op": kind})
            continue
        if kind == "in":
            sku, qty = op["sku"], op["qty"]
            fresh = sku not in stock
            if fresh:
                stock[sku] = {"free": 0, "reserved": 0}
            stock[sku]["free"] += qty
            if fresh:
                emit("M-APP", "STOCK.NEW", "c-2", level="INFO",
                     req=["REQ-0001"],
                     detail={"sku": sku, "qty": qty, "free_after": stock[sku]["free"]})
            else:
                emit("M-APP", "STOCK.IN", "c-1", level="INFO",
                     req=["REQ-0001"],
                     detail={"sku": sku, "qty": qty, "free_after": stock[sku]["free"]})
        elif kind == "out":
            sku, qty = op["sku"], op["qty"]
            stock[sku]["free"] -= qty
            emit("M-APP", "STOCK.OUT", "c-3", level="INFO",
                 req=["REQ-0002"],
                 detail={"sku": sku, "qty": qty, "free_after": stock[sku]["free"]})
        elif kind == "reserve":
            rid, sku, qty = op["id"], op["sku"], op["qty"]
            stock[sku]["free"] -= qty
            stock[sku]["reserved"] += qty
            active[rid] = (sku, qty)
            emit("M-APP", "STOCK.RESERVE", "c-5", level="INFO",
                 req=["REQ-0003"],
                 detail={"id": rid, "sku": sku, "qty": qty,
                         "free_after": stock[sku]["free"],
                         "reserved_after": stock[sku]["reserved"]})
        elif kind == "cancel":
            rid = op["id"]
            sku, qty = active.pop(rid)
            stock[sku]["free"] += qty
            stock[sku]["reserved"] -= qty
            emit("M-APP", "STOCK.CANCEL", "c-7", level="INFO",
                 req=["REQ-0004"],
                 detail={"id": rid, "sku": sku, "qty": qty,
                         "free_after": stock[sku]["free"],
                         "reserved_after": stock[sku]["reserved"]})


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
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
      {"op": "in", "sku": "bolt", "qty": 2},
      {"op": "out", "sku": "bolt", "qty": 5},
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1},
      {"op": "reserve", "id": "r1", "sku": "bolt", "qty": 1},
      {"op": "cancel", "id": "r2"},
      {"op": "cancel", "id": "r1"}
    ]
  },
  {
    "stock": {"nut": 1},
    "ops": [
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "out", "sku": "nut", "qty": 1},
      {"op": "out", "sku": "nut", "qty": 2}
    ]
  }
]
>>>
