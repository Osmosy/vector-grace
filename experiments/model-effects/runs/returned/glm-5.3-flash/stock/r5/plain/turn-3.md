<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 5456, "completion_tokens": 3548, "total_tokens": 9004, "prompt_tokens_details": {"cached_tokens": 3360}, "completion_tokens_details": {"reasoning_tokens": 833}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0021892, "allowance": 0.0021892, "tokens": {"input": 2096, "output": 3548, "reasoning": 833, "cache_read": 3360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция in увеличивает свободный остаток на qty, даже если товара раньше не было",
      "check": "test",
      "why_check": "В логе видно событие APP.IN с detail.qty и detail.free_after; для нового товара free_after равен qty",
      "expect": [
        {"match": {"event": "APP.IN", "detail.sku": "nut", "detail.qty": 2, "detail.free_after": 7}, "min": 1},
        {"match": {"event": "APP.IN", "detail.sku": "bolt", "detail.free_after": {"gte": 1}}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Операция out списывает только из свободного остатка и не трогает резерв",
      "check": "test",
      "why_check": "APP.OUT содержит free_before/free_after; резерв до и после списания совпадает",
      "expect": [
        {"match": {"event": "APP.OUT", "detail.sku": "nut", "detail.free_before": 7, "detail.free_after": 6, "detail.qty": 1}, "min": 1},
        {"match": {"event": "APP.OUT", "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C3",
      "text": "out при нехватке свободного остатка или отсутствии товара не проходит и ничего не меняет",
      "check": "test",
      "why_check": "APP.REJECT с op=out виден, а успешного APP.OUT с free_after<0 нет",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "out"}, "min": 1},
        {"none": {"event": "APP.OUT", "detail.free_after": {"lt": 0}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "reserve переносит qty из свободного остатка в резерв под данным id",
      "check": "test",
      "why_check": "APP.RESERVE показывает free_after = free_before - qty и reserved_after = reserved_before + qty",
      "expect": [
        {"match": {"event": "APP.RESERVE", "detail.id": "r1", "detail.sku": "nut", "detail.qty": 3, "detail.free_after": 3, "detail.reserved_after": 3}, "min": 1}
      ]
    },
    {
      "id": "C5",
      "text": "reserve не проходит при нехватке, отсутствии товара или дублирующемся id",
      "check": "test",
      "why_check": "APP.REJECT с op=reserve виден, дублирующего APP.RESERVE с тем же id нет",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "reserve"}, "min": 1},
        {"none": {"event": "APP.RESERVE", "detail.id": "r1", "detail.qty": {"ne": 3}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "cancel возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "APP.CANCEL показывает free_after = free_before + qty и reserved_after = 0",
      "expect": [
        {"match": {"event": "APP.CANCEL", "detail.id": "r1", "detail.qty": 3, "detail.free_after": 6, "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C7",
      "text": "cancel без действующего резерва с таким id не проходит",
      "check": "test",
      "why_check": "APP.REJECT с op=cancel виден, повторного APP.CANCEL с тем же id нет",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.op": "cancel"}, "min": 1},
        {"none": {"event": "APP.CANCEL", "detail.id": "r1", "detail.qty": {"ne": 3}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Каждая непрошедшая операция попадает в failed с её номером, прошедшие — нет",
      "check": "test",
      "why_check": "APP.REJECT содержит detail.index; итоговый APP.RESULT содержит failed",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.index": {"gte": 0}}, "min": 1},
        {"match": {"event": "APP.RESULT", "detail.failed": [1, 3]}, "min": 1},
        {"none": {"event": "APP.REJECT", "detail.index": 0}},
        {"none": {"event": "APP.REJECT", "detail.index": 2}}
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

    active = {}
    failed = []

    ops = data.get("ops", [])
    for i, op in enumerate(ops):
        kind = op.get("op")
        if kind == "in":
            sku, qty = op["sku"], op["qty"]
            s = stock.setdefault(sku, {"free": 0, "reserved": 0})
            before = s["free"]
            s["free"] += qty
            emit("M-APP", "APP.IN", "c-1", level="INFO", req=["REQ-0001"],
                 detail={"sku": sku, "qty": qty, "free_before": before,
                         "free_after": s["free"], "reserved_after": s["reserved"]})
        elif kind == "out":
            sku, qty = op["sku"], op["qty"]
            s = stock.get(sku)
            if s is not None and s["free"] >= qty:
                before = s["free"]
                s["free"] -= qty
                emit("M-APP", "APP.OUT", "c-1", level="INFO", req=["REQ-0002"],
                     detail={"sku": sku, "qty": qty, "free_before": before,
                             "free_after": s["free"], "reserved_after": s["reserved"]})
            else:
                failed.append(i)
                emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0002", "REQ-0005"],
                     detail={"op": "out", "sku": sku, "qty": qty, "index": i})
        elif kind == "reserve":
            rid, sku, qty = op["id"], op["sku"], op["qty"]
            s = stock.get(sku)
            if s is not None and s["free"] >= qty and rid not in active:
                fb, rb = s["free"], s["reserved"]
                s["free"] -= qty
                s["reserved"] += qty
                active[rid] = {"sku": sku, "qty": qty}
                emit("M-APP", "APP.RESERVE", "c-1", level="INFO", req=["REQ-0003"],
                     detail={"id": rid, "sku": sku, "qty": qty, "free_before": fb,
                             "free_after": s["free"], "reserved_before": rb,
                             "reserved_after": s["reserved"]})
            else:
                failed.append(i)
                emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0003", "REQ-0005"],
                     detail={"op": "reserve", "id": rid, "sku": sku, "qty": qty, "index": i})
        elif kind == "cancel":
            rid = op["id"]
            r = active.get(rid)
            if r is not None:
                s = stock[r["sku"]]
                fb, rb = s["free"], s["reserved"]
                s["free"] += r["qty"]
                s["reserved"] -= r["qty"]
                del active[rid]
                emit("M-APP", "APP.CANCEL", "c-1", level="INFO", req=["REQ-0004"],
                     detail={"id": rid, "sku": r["sku"], "qty": r["qty"], "free_before": fb,
                             "free_after": s["free"], "reserved_before": rb,
                             "reserved_after": s["reserved"]})
            else:
                failed.append(i)
                emit("M-APP", "APP.REJECT", "c-1", level="INFO", req=["REQ-0004", "REQ-0005"],
                     detail={"op": "cancel", "id": rid, "index": i})

    emit("M-APP", "APP.RESULT", "c-1", level="INFO", req=["REQ-0005"],
         detail={"failed": failed,
                 "stock": {k: {"free": v["free"], "reserved": v["reserved"]} for k, v in stock.items()}})

    return {"stock": {k: {"free": v["free"], "reserved": v["reserved"]} for k, v in stock.items()},
            "failed": failed}
>>>

<<<FILE scenario.json
[
  {"stock": {"nut": 5}, "ops": [
    {"op": "in", "sku": "nut", "qty": 2},
    {"op": "out", "sku": "nut", "qty": 1},
    {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
    {"op": "cancel", "id": "r1"}
  ]},
  {"stock": {"nut": 5}, "ops": [
    {"op": "in", "sku": "nut", "qty": 2},
    {"op": "out", "sku": "nut", "qty": 100},
    {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
    {"op": "reserve", "id": "r2", "sku": "nut", "qty": 100},
    {"op": "cancel", "id": "r1"}
  ]},
  {"stock": {}, "ops": [
    {"op": "in", "sku": "bolt", "qty": 4},
    {"op": "in", "sku": "bolt", "qty": 1},
    {"op": "out", "sku": "bolt", "qty": 5},
    {"op": "out", "sku": "bolt", "qty": 1},
    {"op": "out", "sku": "ghost", "qty": 1},
    {"op": "in", "sku": "bolt", "qty": 3}
  ]},
  {"stock": {"nut": 5}, "ops": [
    {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
    {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
    {"op": "reserve", "id": "r2", "sku": "nut", "qty": 3},
    {"op": "reserve", "id": "r3", "sku": "ghost", "qty": 1},
    {"op": "cancel", "id": "r1"},
    {"op": "cancel", "id": "r1"},
    {"op": "cancel", "id": "rX"}
  ]},
  {"stock": {"nut": 5}, "ops": [
    {"op": "out", "sku": "nut", "qty": 5},
    {"op": "out", "sku": "nut", "qty": 1},
    {"op": "in", "sku": "nut", "qty": 2}
  ]}
]
>>>
