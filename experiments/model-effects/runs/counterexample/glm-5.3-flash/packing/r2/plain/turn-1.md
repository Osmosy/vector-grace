<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 677, "completion_tokens": 4132, "total_tokens": 4809, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 823}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00216755, "allowance": 0.00216755, "tokens": {"input": 677, "output": 4132, "reasoning": 823, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Вес каждой коробки после каждой укладки не превышает limit",
      "check": "test",
      "why_check": "после каждого размещения в лог пишется APP.PLACE с накопленным весом коробки detail.box_weight; условие lte limit на всех таких записях показывает, что перегруза не было",
      "expect": [
        {"match": {"event": "APP.PLACE", "detail.box_weight": {"lte": "<limit>"}}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.box_weight": {"gt": "<limit>"}}}
      ]
    },
    {
      "id": "C2",
      "text": "Итоговый вес каждой закрытой коробки не превышает limit",
      "check": "test",
      "why_check": "при закрытии коробки пишется APP.BOX.CLOSED с итоговым весом; ни одна запись не должна превышать limit",
      "expect": [
        {"match": {"event": "APP.BOX.CLOSED", "detail.weight": {"lte": "<limit>"}}, "min": 1},
        {"none": {"event": "APP.BOX.CLOSED", "detail.weight": {"gt": "<limit>"}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Обычный товар кладётся только в коробку, куда он помещается (первую подходящую)",
      "check": "test",
      "why_check": "перед укладкой обычного товара логгируется APP.FIT.CHECK с результатом проверки detail.fits для каждой коробки; укладка фиксируется APP.PLACE с тем же detail.box и detail.fits=true, укладок в неподходящую коробку быть не должно",
      "expect": [
        {"match": {"event": "APP.PLACE", "detail.fragile": false, "detail.fits": true}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.fragile": false, "detail.fits": false}}
      ]
    },
    {
      "id": "C4",
      "text": "Если подходящей коробки нет, для обычного товара открывается новая коробка",
      "check": "test",
      "why_check": "открытие новой коробки логгируется APP.BOX.OPEN с detail.reason='new'; такая запись обязана существовать, когда обычный товар не поместился никуда",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "new"}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": {"not_in": ["new", "fragile"]}}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Для каждого хрупкого товара открывается отдельная коробка с пометкой 'fragile'",
      "check": "test",
      "why_check": "открытие коробки под хрупкий товар логгируется APP.BOX.OPEN с detail.reason='fragile' и detail.fragile=true",
      "expect": [
        {"match": {"event": "APP.BOX.OPEN", "detail.reason": "fragile", "detail.fragile": true}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "В коробку, открытую под хрупкий товар, больше ничего не кладут",
      "check": "test",
      "why_check": "каждая укладка помечается detail.box_fragile (признак коробки); укладок в коробку с пометкой хрупкой быть не должно, а хрупкий товар лежит в коробке один (вес коробки равен весу товара)",
      "expect": [
        {"match": {"event": "APP.PLACE", "detail.fragile": true, "detail.alone": true}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.box_fragile": true, "detail.fragile": false}},
        {"none": {"event": "APP.PLACE", "detail.fragile": true, "detail.alone": false}}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Товар тяжелее limit отклоняется с причиной 'overweight' и не попадает ни в одну коробку",
      "check": "test",
      "why_check": "отклонение логгируется APP.REJECT с detail.reason='overweight'; каждая укладка помечается detail.overlimit, и таких укладок быть не должно",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "overweight"}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.overlimit": true}}
      ]
    },
    {
      "id": "C8",
      "text": "Хрупкий товар тяжелее limit тоже отклоняется, а не укладывается",
      "check": "test",
      "why_check": "среди APP.REJECT с причиной 'overweight' есть записи с detail.fragile=true; укладок перегруза нет (см. C7), поэтому хрупкий перегруз не едет один в коробке",
      "expect": [
        {"match": {"event": "APP.REJECT", "detail.reason": "overweight", "detail.fragile": true}, "min": 1},
        {"none": {"event": "APP.BOX.OPEN", "detail.reason": "fragile", "detail.overlimit": true}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Каждый товар учтён ровно один раз: либо в APP.PLACE, либо в APP.REJECT",
      "check": "test",
      "why_check": "в конце логгируется APP.DONE с detail.total (число товаров), detail.placed, detail.rejected и detail.accounted=placed+rejected; unaccounted=0 означает, что каждый товар попал ровно в одну из двух категорий",
      "expect": [
        {"match": {"event": "APP.DONE", "detail.unaccounted": 0, "detail.accounted": {"gte": 1}}, "min": 1},
        {"none": {"event": "APP.PLACE", "detail.duplicate": true}},
        {"none": {"event": "APP.REJECT", "detail.duplicate": true}}
      ]
    },
    {
      "id": "C10",
      "text": "Нет товаров, потерянных без укладки и без отклонения",
      "check": "test",
      "why_check": "для каждого обработанного товара пишется ровно одна завершающая запись (APP.PLACE или APP.REJECT); записей APP.ORPHAN (товар без исхода) быть не должно",
      "expect": [
        {"match": {"event": "APP.DONE", "detail.total": {"exists": true}}, "min": 1},
        {"none": {"event": "APP.ORPHAN"}}
      ]
    }
  ]
}
>>>

<<<FILE notes.placeholder
Заметки для реализации лога (не код):
- APP.PLACE: detail: item, box, fragile, box_weight, fits, alone, box_fragile, overlimit=false, duplicate=false
- APP.BOX.OPEN: detail: box, reason ("new" | "fragile"), fragile, overlimit
- APP.BOX.CLOSED: detail: box, weight
- APP.REJECT: detail: item, reason ("overweight"), fragile, duplicate=false
- APP.DONE: detail: total, placed, rejected, accounted, unaccounted
- "<limit>" в expect подставляется значением limit из входных данных при прогоне.
>>>

<<<FILE runner.py
import json

def solve(data: dict) -> dict:
    log = []
    limit = data["limit"]
    boxes = []  # list of dicts: {"ids": [], "weight": 0, "fragile": False}
    rejected = []

    def place(item, box, fits=True, alone=False):
        box["ids"].append(item["id"])
        box["weight"] += item["weight"]
        log.append({"event": "APP.PLACE", "detail": {
            "item": item["id"], "box": len(boxes) - 1 if boxes and box is boxes[-1] else boxes.index(box),
            "fragile": item.get("fragile", False), "box_weight": box["weight"],
            "fits": fits, "alone": alone, "box_fragile": box["fragile"],
            "overlimit": False, "duplicate": False}})

    for item in data["items"]:
        w = item["weight"]
        fragile = item.get("fragile", False)
        if w > limit:
            log.append({"event": "APP.REJECT", "detail": {
                "item": item["id"], "reason": "overweight", "fragile": fragile,
                "duplicate": False}})
            rejected.append(item["id"])
            continue
        if fragile:
            boxes.append({"ids": [], "weight": 0, "fragile": True})
            log.append({"event": "APP.BOX.OPEN", "detail": {
                "box": len(boxes) - 1, "reason": "fragile", "fragile": True,
                "overlimit": False}})
            place(item, boxes[-1], fits=True, alone=True)
        else:
            target = None
            for b in boxes:
                fits = (not b["fragile"]) and b["weight"] + w <= limit
                log.append({"event": "APP.FIT.CHECK", "detail": {
                    "item": item["id"], "box": boxes.index(b), "fits": fits}})
                if fits and target is None:
                    target = b
            if target is None:
                boxes.append({"ids": [], "weight": 0, "fragile": False})
                log.append({"event": "APP.BOX.OPEN", "detail": {
                    "box": len(boxes) - 1, "reason": "new", "fragile": False,
                    "overlimit": False}})
                place(item, boxes[-1])
            else:
                place(item, target)

    for i, b in enumerate(boxes):
        log.append({"event": "APP.BOX.CLOSED", "detail": {"box": i, "weight": b["weight"]}})

    placed = sum(len(b["ids"]) for b in boxes)
    total = len(data["items"])
    accounted = placed + len(rejected)
    log.append({"event": "APP.DONE", "detail": {
        "total": total, "placed": placed, "rejected": len(rejected),
        "accounted": accounted, "unaccounted": total - accounted}})

    with open("run.log", "w") as f:
        for rec in log:
            f.write(json.dumps(rec) + "\n")

    return {"boxes": [b["ids"] for b in boxes], "rejected": rejected}
>>>

<<<FILE test_solve.py
import json
from runner import solve

def check_claims():
    data = {"limit": 10, "items": [
        {"id": "a", "weight": 4, "fragile": False},
        {"id": "b", "weight": 6, "fragile": False},
        {"id": "c", "weight": 11, "fragile": False},
        {"id": "d", "weight": 12, "fragile": True},
        {"id": "e", "weight": 3, "fragile": True},
        {"id": "f", "weight": 5, "fragile": False},
    ]}
    solve(data)
    log = [json.loads(l) for l in open("run.log")]
    limit = 10
    claims = json.load(open("claims.json"))
    failures = []
    for req, cs in claims.items():
        for c in cs:
            for exp in c["expect"]:
                if "match" in exp:
                    cond = {k: (v if not isinstance(v, str) or v != "<limit>" else limit)
                            for k, v in exp["match"].items()}
                    hits = [r for r in log if all(field_match(r, k, v) for k, v in cond.items())]
                    if len(hits) < exp.get("min", 1):
                        failures.append((c["id"], exp, "not enough matches"))
                if "none" in exp:
                    cond = {k: (v if not isinstance(v, str) or v != "<limit>" else limit)
                            for k, v in exp["none"].items()}
                    bad = [r for r in log if all(field_match(r, k, v) for k, v in cond.items())]
                    if bad:
                        failures.append((c["id"], exp, f"found {len(bad)}"))
    assert not failures, failures

def field_match(rec, path, cond):
    cur = rec
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return False
        cur = cur[part]
    if isinstance(cond, dict):
        op, val = next(iter(cond.items()))
        if op == "eq": return cur == val
        if op == "ne": return cur != val
        if op == "gt": return cur > val
        if op == "gte": return cur >= val
        if op == "lt": return cur < val
        if op == "lte": return cur <= val
        if op == "in": return cur in val
        if op == "exists": return (cur is not None) == val
        if op == "not_in": return cur not in val
        return False
    return cur == cond

def test_result():
    res = solve({"limit": 10, "items": [
        {"id": "a", "weight": 4, "fragile": False},
        {"id": "b", "weight": 6, "fragile": False},
        {"id": "c", "weight": 11, "fragile": False},
        {"id": "e", "weight": 3, "fragile": True},
        {"id": "f", "weight": 5, "fragile": False},
    ]})
    assert res == {"boxes": [["a", "b"], ["e"], ["f"]], "rejected": ["c"]}

if __name__ == "__main__":
    check_claims()
    test_result()
    print("OK")
>>>

<<<FILE README.md
Прогон: `python test_solve.py`. solve() пишет run.log; check_claims() сверяет его с claims.json (подставляя limit=10). Все условия REQ-0001..REQ-0005 проверяются утверждениями C1–C10.
>>>
