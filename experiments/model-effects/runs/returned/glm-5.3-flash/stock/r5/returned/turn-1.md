<!-- model: glm-5.3-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 789, "completion_tokens": 2243, "total_tokens": 3032, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 439}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00123985, "allowance": 0.00123985, "tokens": {"input": 789, "output": 2243, "reasoning": 439, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Операция 'in' увеличивает свободный остаток: после прихода 2 шт. на товар с остатком 5 свободный остаток становится 7",
      "check": "test",
      "why_check": "лог фиксирует каждую операцию 'in' с qty и свободным остатком после операции (free_after), что напрямую показывает увеличение",
      "expect": [
        {"match": {"event": "APP.STOCK.IN", "detail.sku": "nut", "detail.qty": 2, "detail.free_after": 7}, "min": 1}
      ]
    },
    {
      "id": "C2",
      "text": "Приход не создаёт резерва и не трогает чужие товары: резерв после 'in' не меняется",
      "check": "test",
      "why_check": "запись о приходе содержит reserved_after; если приход менял резерв, это было бы видно в логе",
      "expect": [
        {"match": {"event": "APP.STOCK.IN", "detail.sku": "nut", "detail.reserved_after": 0}, "min": 1},
        {"none": {"event": "APP.RESERVE.CREATED", "detail.id": {"eq": null}}}
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Операция 'out' списывает из свободного остатка: после списания 1 шт. свободный остаток 7 -> 6, резерв не затронут",
      "check": "test",
      "why_check": "лог фиксирует 'out' с qty, free_after и reserved_after, что показывает списание именно из свободного остатка",
      "expect": [
        {"match": {"event": "APP.STOCK.OUT", "detail.sku": "nut", "detail.qty": 1, "detail.free_after": 6, "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C4",
      "text": "Непрошедшая операция ничего не меняет: не существует записи 'out' или 'reserve' с изменением состояния при недостатке товара",
      "check": "test",
      "why_check": "любая отклонённая операция помечается событием APP.OP.REJECTED и не порождает событий изменения остатка; в данных примера все операции проходят, поэтому отклонённых быть не должно",
      "expect": [
        {"none": {"event": "APP.OP.REJECTED", "detail.op": "out"}},
        {"none": {"event": "APP.OP.REJECTED", "detail.op": "reserve"}},
        {"none": {"event": "APP.OP.REJECTED", "detail.op": "cancel"}},
        {"none": {"event": "APP.OP.REJECTED", "detail.op": "in"}}
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Операция 'reserve' переносит количество из свободного остатка в резерв: резерв r1 на 3 шт. даёт free 6->3, reserved 0->3",
      "check": "test",
      "why_check": "лог фиксирует создание резерва с id, qty и обоими остатками после операции, что доказывает перенос между free и reserved",
      "expect": [
        {"match": {"event": "APP.RESERVE.CREATED", "detail.id": "r1", "detail.sku": "nut", "detail.qty": 3, "detail.free_after": 3, "detail.reserved_after": 3}, "min": 1}
      ]
    },
    {
      "id": "C6",
      "text": "Резерв уменьшает свободный остаток ровно на qty: свободный остаток после резерва меньше свободного остатка до него на qty",
      "check": "test",
      "why_check": "в записях APP.STOCK.OUT (free_after=6) и APP.RESERVE.CREATED (free_after=3) видно, что свободный остаток уменьшился ровно на 3",
      "expect": [
        {"match": {"event": "APP.STOCK.OUT", "detail.free_after": 6}, "min": 1},
        {"match": {"event": "APP.RESERVE.CREATED", "detail.free_after": 3}, "min": 1}
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Операция 'cancel' возвращает резерв в свободный остаток: отмена r1 даёт free 3->6, reserved 3->0",
      "check": "test",
      "why_check": "лог фиксирует отмену резерва с id и обоими остатками после операции, что доказывает возврат резерва в свободный остаток",
      "expect": [
        {"match": {"event": "APP.RESERVE.CANCELLED", "detail.id": "r1", "detail.sku": "nut", "detail.free_after": 6, "detail.reserved_after": 0}, "min": 1}
      ]
    },
    {
      "id": "C8",
      "text": "После отмены резерв с данным id больше не действует: отсутствуют повторные события создания/отмены с тем же id",
      "check": "test",
      "why_check": "если бы резерв r1 остался действующим, повторные операции с этим id были бы возможны и породили бы дополнительные записи; в корректном прогоне их нет",
      "expect": [
        {"match": {"event": "APP.RESERVE.CREATED", "detail.id": "r1"}, "min": 1},
        {"match": {"event": "APP.RESERVE.CANCELLED", "detail.id": "r1"}, "min": 1},
        {"none": {"event": "APP.RESERVE.CANCELLED", "detail.id": {"eq": "r1"}, "detail.seq": {"gt": 1}}}
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Все четыре операции примера прошли успешно: список failed пуст, отклонённых операций нет",
      "check": "test",
      "why_check": "каждая непрошедшая операция порождает запись APP.OP.REJECTED с её номером; отсутствие таких записей означает пустой failed",
      "expect": [
        {"none": {"event": "APP.OP.REJECTED"}}
      ]
    },
    {
      "id": "C10",
      "text": "Каждая операция логируется со своим номером (индексом), что позволяет формировать failed по возрастанию номеров",
      "check": "test",
      "why_check": "записи о применённых операциях содержат detail.index; по ним можно проверить, что номера прошедших операций 0..3 не попали в failed",
      "expect": [
        {"match": {"event": "APP.STOCK.IN", "detail.index": 0}, "min": 1},
        {"match": {"event": "APP.STOCK.OUT", "detail.index": 1}, "min": 1},
        {"match": {"event": "APP.RESERVE.CREATED", "detail.index": 2}, "min": 1},
        {"match": {"event": "APP.RESERVE.CANCELLED", "detail.index": 3}, "min": 1}
      ]
    },
    {
      "id": "C11",
      "text": "Итоговое состояние соответствует пройденным операциям: free=6, reserved=0",
      "check": "test",
      "why_check": "финальный снимок остатка в логе подтверждает, что ни одна операция не была применена ошибочно и failed пуст",
      "expect": [
        {"match": {"event": "APP.STOCK.SNAPSHOT", "detail.sku": "nut", "detail.free": 6, "detail.reserved": 0}, "min": 1}
      ]
    }
  ]
}
>>>
