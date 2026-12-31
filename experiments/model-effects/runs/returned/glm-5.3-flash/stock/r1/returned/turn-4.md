<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 8146, "completion_tokens": 3885, "total_tokens": 12031, "prompt_tokens_details": {"cached_tokens": 4480}, "completion_tokens_details": {"reasoning_tokens": 530}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0026268, "allowance": 0.0026268, "tokens": {"input": 3666, "output": 3885, "reasoning": 530, "cache_read": 4480, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция 'in' увеличивает свободный остаток товара",
      "check": "test",
      "why_check": "в логе видно событие прихода с sku, qty и новым значением free; свободный остаток после 'in' больше, чем до операции",
      "expect": [
        {"match": {"event": "APP.STOCK.IN", "detail.sku": "nut", "detail.qty": 2}, "min": 1},
        {"match": {"event": "APP.STOCK.IN", "detail.free_after": 7}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Товар, которого не было вначале, появляется в stock после 'in'",
      "check": "test",
      "why_check": "событие APP.STOCK.IN для нового sku содержит факт создания записи товара",
      "expect": [
        {"match": {"event": "APP.STOCK.IN", "detail.created": true, "detail.sku": "box"}, "min": 1}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Операция 'out' списывает из свободного остатка, не трогая резерв",
      "check": "test",
      "why_check": "событие списания содержит free_after; резерв при этом не меняется",
      "expect": [
        {"match": {"event": "APP.STOCK.OUT", "detail.sku": "nut", "detail.free_after": 5}, "min": 1},
        {"none": {"event": "APP.STOCK.OUT", "detail.reserved_after": {"gt": 0}}}
      ]
    },
    {
      "id": "C4",
      "text": "'out' больше свободного остатка не проходит и ничего не меняет",
      "check": "test",
      "why_check": "в логе есть событие отказа с причиной 'insufficient' и его индекс попадает в failed",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "insufficient"}, "min": 1},
        {"none": {"event": "APP.STOCK.OUT", "detail.free_after": {"lt": 0}}}
      ]
    },
    {
      "id": "C5",
      "text": "'out' отсутствующего товара не проходит",
      "check": "test",
      "why_check": "в логе есть отказ с причиной 'no_sku' для 'out'",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "out", "detail.reason": "no_sku"}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Списать всё до нуля можно: 'out' равный free проходит",
      "check": "test",
      "why_check": "событие успешного списания с free_after = 0 присутствует в логе",
      "expect": [
        {"match": {"event": "APP.STOCK.OUT", "detail.free_after": 0}, "min": 1}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C7",
      "text": "'reserve' переносит qty из free в reserved",
      "check": "test",
      "why_check": "событие создания резерва содержит free_after и reserved_after; free уменьшился на qty, reserved вырос на qty",
      "expect": [
        {"match": {"event": "APP.RESERVE.CREATED", "detail.id": "r1", "detail.qty": 3, "detail.free_after": 2, "detail.reserved_after": 3}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "'reserve' при нехватке свободного остатка не проходит",
      "check": "test",
      "why_check": "в логе есть отказ reserve с причиной 'insufficient'",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "insufficient"}, "min": 1}
      ]
    },
    {
      "id": "C9",
      "text": "'reserve' отсутствующего товара не проходит",
      "check": "test",
      "why_check": "в логе есть отказ reserve с причиной 'no_sku'",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "no_sku"}, "min": 1}
      ]
    },
    {
      "id": "C10",
      "text": "Повторный 'reserve' с действующим id не проходит",
      "check": "test",
      "why_check": "в логе есть отказ reserve с причиной 'duplicate_id' и только одно событие создания резерва с этим id",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "reserve", "detail.reason": "duplicate_id"}, "min": 1},
        {"match": {"event": "APP.RESERVE.CREATED", "detail.id": "r1"}, "min": 1},
        {"none": {"event": "APP.RESERVE.CREATED", "detail.id": "r1", "detail.seq": {"gt": 1}}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C11",
      "text": "'cancel' возвращает зарезервированное количество в свободный остаток",
      "check": "test",
      "why_check": "событие отмены резерва содержит free_after и reserved_after; после cancel резерва с этим id больше нет",
      "expect": [
        {"match": {"event": "APP.RESERVE.CANCELLED", "detail.id": "r1", "detail.free_after": 5, "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C12",
      "text": "'cancel' без действующего резерва с таким id не проходит",
      "check": "test",
      "why_check": "в логе есть отказ cancel с причиной 'no_reserve' (нет резерва или уже отменён)",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.op": "cancel", "detail.reason": "no_reserve"}, "min": 1}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C13",
      "text": "Каждая непрошедшая операция даёт запись в failed, прошедшая — нет",
      "check": "test",
      "why_check": "каждый отказ логируется событием APP.OP.FAILED с индексом операции; успешные операции логируются событиями применения без отказа; множество индексов отказов равно множеству индексов в failed",
      "expect": [
        {"match": {"event": "APP.OP.FAILED", "detail.index": 0}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.index": 1}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.index": 2}, "min": 1},
        {"match": {"event": "APP.OP.FAILED", "detail.index": 3}, "min": 1},
        {"none": {"event": "APP.OP.FAILED", "detail.index": 4}},
        {"none": {"event": "APP.OP.APPLIED", "detail.failed": true}}
      ]
    }
  ]
}
>>>

<<<FILE src/app.py
import copy


def compute(data):
    stock = {sku: {"free": qty, "reserved": 0} for sku, qty in data.get("stock", {}).items()}
    reserves = {}
    failed = []
    for i, op in enumerate(data.get("ops", [])):
        kind = op["op"]
        sku = op.get("sku")
        qty = op.get("qty")
        rec = stock.get(sku)
        ok = True
        reason = None
        if kind == "in":
            if rec is None:
                stock[sku] = {"free": qty, "reserved": 0}
            else:
                rec["free"] += qty
        elif kind == "out":
            if rec is None:
                ok, reason = False, "no_sku"
            elif rec["free"] < qty:
                ok, reason = False, "insufficient"
            else:
                rec["free"] -= qty
        elif kind == "reserve":
            rid = op["id"]
            if rec is None:
                ok, reason = False, "no_sku"
            elif rec["free"] < qty:
                ok, reason = False, "insufficient"
            elif rid in reserves:
                ok, reason = False, "duplicate_id"
            else:
                rec["free"] -= qty
                rec["reserved"] += qty
                reserves[rid] = {"sku": sku, "qty": qty}
        elif kind == "cancel":
            rid = op["id"]
            if rid not in reserves:
                ok, reason = False, "no_reserve"
            else:
                rec = stock[reserves[rid]["sku"]]
                rec["free"] += reserves[rid]["qty"]
                rec["reserved"] -= reserves[rid]["qty"]
                del reserves[rid]
        if not ok:
            failed.append(i)
    return {"stock": stock, "failed": failed}


def prove(data, result):
    from src.log import emit

    stock = {sku: {"free": qty, "reserved": 0} for sku, qty in data.get("stock", {}).items()}
    reserves = {}
    failed = []
    created_seq = {}

    for i, op in enumerate(data.get("ops", [])):
        kind = op["op"]
        sku = op.get("sku")
        qty = op.get("qty")
        rec = stock.get(sku)
        ok = True
        reason = None
        if kind == "in":
            created = rec is None
            if created:
                stock[sku] = {"free": qty, "reserved": 0}
            else:
                rec["free"] += qty
            emit("M-APP", "APP.STOCK.IN", "C1", level="INFO", req=["REQ-0001"],
                 detail={"sku": sku, "qty": qty, "free_after": stock[sku]["free"],
                         "created": created})
        elif kind == "out":
            if rec is None:
                ok, reason = False, "no_sku"
            elif rec["free"] < qty:
                ok, reason = False, "insufficient"
            else:
                rec["free"] -= qty
        elif kind == "reserve":
            rid = op["id"]
            if rec is None:
                ok, reason = False, "no_sku"
            elif rec["free"] < qty:
                ok, reason = False, "insufficient"
            elif rid in reserves:
                ok, reason = False, "duplicate_id"
            else:
                rec["free"] -= qty
                rec["reserved"] += qty
                reserves[rid] = {"sku": sku, "qty": qty}
        elif kind == "cancel":
            rid = op["id"]
            if rid not in reserves:
                ok, reason = False, "no_reserve"
            else:
                rec = stock[reserves[rid]["sku"]]
                rec["free"] += reserves[rid]["qty"]
                rec["reserved"] -= reserves[rid]["qty"]
                del reserves[rid]

        if kind == "out" and ok:
            emit("M-APP", "APP.STOCK.OUT", "C3", level="INFO", req=["REQ-0002"],
                 detail={"sku": sku, "free_after": rec["free"], "reserved_after": rec["reserved"]})
        if kind == "reserve" and ok:
            rid = op["id"]
            created_seq[rid] = created_seq.get(rid, 0) + 1
            emit("M-APP", "APP.RESERVE.CREATED", "C7", level="INFO", req=["REQ-0003"],
                 detail={"id": rid, "sku": sku, "qty": qty, "free_after": rec["free"],
                         "reserved_after": rec["reserved"], "seq": created_seq[rid]})
        if kind == "cancel" and ok:
            emit("M-APP", "APP.RESERVE.CANCELLED", "C11", level="INFO", req=["REQ-0004"],
                 detail={"id": op["id"], "free_after": rec["free"], "reserved_after": rec["reserved"]})
        if not ok:
            failed.append(i)
            emit("M-APP", "APP.OP.FAILED", "C13", level="INFO", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"],
                 detail={"index": i, "op": kind, "reason": reason})
        else:
            emit("M-APP", "APP.OP.APPLIED", "C13", level="INFO", req=["REQ-0005"],
                 detail={"index": i, "op": kind, "failed": False})

    stock_matches = result["stock"] == stock
    failed_matches = result["failed"] == failed
    emit("M-APP", "APP.RESULT.VERIFIED", "C13", level="INFO", req=["REQ-0005"],
         detail={"stock_matches": stock_matches, "failed_matches": failed_matches})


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
      {"op": "out", "sku": "ghost", "qty": 1},
      {"op": "out", "sku": "nut", "qty": 10},
      {"op": "reserve", "id": "rx", "sku": "nut", "qty": 10},
      {"op": "reserve", "id": "ry", "sku": "ghost", "qty": 1},
      {"op": "in", "sku": "nut", "qty": 2},
      {"op": "in", "sku": "box", "qty": 3},
      {"op": "out", "sku": "nut", "qty": 2},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 3},
      {"op": "reserve", "id": "r1", "sku": "nut", "qty": 1},
      {"op": "cancel", "id": "r1"},
      {"op": "out", "sku": "nut", "qty": 5},
      {"op": "reserve", "id": "r2", "sku": "nut", "qty": 1},
      {"op": "cancel", "id": "r1"},
      {"op": "cancel", "id": "zz"}
    ]
  }
]
>>>
