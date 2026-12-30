<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 848, "completion_tokens": 13301, "total_tokens": 14149, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 10354}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00803254, "allowance": 0.00481952, "tokens": {"input": 336, "output": 13301, "reasoning": 10354, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный id получает статус duplicate с reason=null, в том числе если первоначальный платёж был отклонён",
      "check": "test",
      "why_check": "В записи результата повторного платежа видны статус duplicate, исходный статус rejected и исходная причина отказа; duplicate-записей с непустой или отсутствующей причиной нет",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.reason": null,
            "detail.previous_status": "rejected",
            "detail.previous_reason": {
              "in": ["no_account", "limit", "funds"]
            }
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.reason": {"ne": null}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.reason": {"exists": false}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Повторный платёж не изменяет остатки",
      "check": "test",
      "why_check": "Для duplicate-платежа зафиксированы нулевые изменения обоих счетов, а событий изменения баланса с исходом duplicate нет",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.source_delta": 0,
            "detail.target_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.source_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.target_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.source_delta": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.target_delta": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "duplicate"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с отсутствующим счётом-источником или счётом-получателем отклоняется с причиной no_account",
      "check": "test",
      "why_check": "В логе есть отказы no_account для отсутствующей стороны from и для отсутствующей стороны to; отсутствующие счета не приводят к done",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.accounts_exist": false,
            "detail.missing_side": {"in": ["from", "both"]}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.accounts_exist": false,
            "detail.missing_side": {"in": ["to", "both"]}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.accounts_exist": false
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.accounts_exist": true
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Причина no_account имеет приоритет над limit и funds",
      "check": "test",
      "why_check": "При отсутствующих счетах в логе нет отказов с причинами limit или funds, поэтому эти проверки не подменяют no_account",
      "expect": [
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.accounts_exist": false
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.accounts_exist": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit, причём limit имеет приоритет над funds",
      "check": "test",
      "why_check": "Есть отказ limit для существующих счетов и суммы больше 1000; успешных платежей и отказов funds для таких сумм нет; суммы не больше 1000 не отклоняются по limit",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.accounts_exist": true,
            "detail.amount": {"gt": 1000}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.amount": {"gt": 1000}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.amount": {"lte": 1000}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.accounts_exist": true,
            "detail.amount": {"gt": 1000}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Платёж ровно на 1000 рублей допустим при существующих счетах и достатке средств",
      "check": "test",
      "why_check": "В логе есть успешный платёж ровно на 1000 рублей и нет отказа limit для суммы 1000",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.reason": null,
            "detail.accounts_exist": true,
            "detail.funds_sufficient": true,
            "detail.amount": 1000
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.amount": 1000
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "Платёж при недостатке средств отклоняется с причиной funds, а при достатке средств не отклоняется по funds",
      "check": "test",
      "why_check": "У отказа funds зафиксирован положительный дефицит и недостаток средств; отказов funds с достатком средств или неположительным дефицитом нет; недостаток средств не приводит к done",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.accounts_exist": true,
            "detail.funds_sufficient": false,
            "detail.shortfall": {"gt": 0},
            "detail.amount": {"lte": 1000}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.funds_sufficient": true
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.shortfall": {"lte": 0}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.shortfall": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.funds_sufficient": false
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "Списание всего остатка до нуля разрешено, если суммы на счёте ровно хватает",
      "check": "test",
      "why_check": "В логе есть успешный платёж с точным совпадением суммы и остатка, после которого остаток источника равен нулю; отказов funds для точного совпадения нет",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.reason": null,
            "detail.accounts_exist": true,
            "detail.funds_sufficient": true,
            "detail.exact_balance": true,
            "detail.amount": {"lte": 1000},
            "detail.source_balance_after": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.exact_balance": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не изменяет остатки",
      "check": "test",
      "why_check": "Для всех rejected-платежей зафиксированы нулевые изменения обоих счетов, а событий изменения баланса с исходом rejected нет; успешный платёж создаёт событие изменения баланса, подтверждая работоспособность журнала изменений",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": {"in": ["no_account", "limit", "funds"]},
            "detail.source_delta": 0,
            "detail.target_delta": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.source_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.target_delta": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.source_delta": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.target_delta": {"exists": false}
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "rejected"
          }
        },
        {
          "match": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "done"
          },
          "min": 1
        }
      ]
    }
  ]
}
>>>
