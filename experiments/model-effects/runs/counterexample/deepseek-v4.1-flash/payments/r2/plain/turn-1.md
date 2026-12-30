<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 848, "completion_tokens": 12283, "total_tokens": 13131, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 9317}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00745937, "allowance": 0.00447562, "tokens": {"input": 592, "output": 12283, "reasoning": 9317, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Платёж с повторным id получает статус duplicate, reason равен null и не изменяет остатки.",
      "check": "test",
      "why_check": "Итог каждого платежа фиксируется событием APP.PAYMENT_OUTCOME с числом изменённых счетов, а фактические изменения — отдельными событиями APP.BALANCE_CHANGED. Поэтому отсутствие ненулевых изменений у duplicate и отсутствие связанных с ним BALANCE_CHANGED доказывают, что остатки не изменились.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.is_duplicate": true,
            "detail.status": "duplicate",
            "detail.reason": {"eq": null},
            "detail.balance_changes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.is_duplicate": true,
            "detail.status": {"ne": "duplicate"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "duplicate",
            "detail.reason": {"ne": null}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "duplicate",
            "detail.balance_changes": {"gt": 0}
          }
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.payment_status": "duplicate"
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Повтор id после ранее отклонённого платежа всё равно получает duplicate и не меняет остатки.",
      "check": "test",
      "why_check": "В записи duplicate виден статус первого платежа previous_status=rejected и balance_changes=0; одновременно запрещены события изменения баланса с payment_status=duplicate.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.is_duplicate": true,
            "detail.status": "duplicate",
            "detail.previous_status": "rejected",
            "detail.reason": {"eq": null},
            "detail.balance_changes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.payment_status": "duplicate"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с отсутствующим счётом-источником отклоняется с reason=no_account и не меняет остатки.",
      "check": "test",
      "why_check": "В APP.PAYMENT_OUTCOME видны missing_account=from, status=rejected, reason=no_account и balance_changes=0; это фиксирует конкретный случай отсутствующего счёта списания.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.missing_account": "from",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.balance_changes": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C4",
      "text": "Платёж с отсутствующим счётом-получателем отклоняется с reason=no_account и не меняет остатки.",
      "check": "test",
      "why_check": "В APP.PAYMENT_OUTCOME видны missing_account=to, status=rejected, reason=no_account и balance_changes=0; это фиксирует конкретный случай отсутствующего счёта зачисления.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.missing_account": "to",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.balance_changes": 0
          },
          "min": 1
        }
      ]
    },
    {
      "id": "C5",
      "text": "no_account имеет приоритет над limit и funds, а платёж с отсутствующим счётом не может быть done.",
      "check": "test",
      "why_check": "Требуется запись с одновременными нарушениями account_exists=false, limit_exceeded=true, insufficient_funds=true и итогом no_account. Запрещены отклонения такого платежа по другой причине и успешные платежи с несуществующим счётом.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.account_exists": false,
            "detail.limit_exceeded": true,
            "detail.insufficient_funds": true,
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.balance_changes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.account_exists": false,
            "detail.reason": {"ne": "no_account"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "done",
            "detail.account_exists": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Платёж больше 1000 рублей отклоняется с reason=limit и не меняет остатки; платежи до 1000 включительно не отклоняются по limit.",
      "check": "test",
      "why_check": "События APP.PAYMENT_OUTCOME содержат сумму, флаг превышения лимита, итоговый reason и число изменений. Наличие отказа limit для суммы больше 1000 и отсутствие таких отказов для суммы <= 1000 доказывают границу лимита.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.limit_exceeded": true,
            "detail.amount": {"gt": 1000},
            "detail.balance_changes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.amount": {"lte": 1000}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "done",
            "detail.amount": {"gt": 1000}
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Платёж ровно на 1000 рублей допустим по лимиту и может завершиться успешно.",
      "check": "test",
      "why_check": "Запись об успешном платеже с amount=1000 и limit_exceeded=false непосредственно показывает, что ровно 1000 не считается превышением; отсутствие limit_exceeded=true на этой границе подтверждает условие.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "done",
            "detail.amount": 1000,
            "detail.limit_exceeded": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.amount": 1000,
            "detail.limit_exceeded": true
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "limit имеет приоритет над funds: при обоих нарушениях причина отказа — limit.",
      "check": "test",
      "why_check": "Запись с limit_exceeded=true и insufficient_funds=true должна иметь reason=limit; запрещены отказы funds при превышенном лимите.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.limit_exceeded": true,
            "detail.insufficient_funds": true,
            "detail.balance_changes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.limit_exceeded": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "При нехватке денег платёж отклоняется с reason=funds и не меняет остатки; при достаточных деньгах отказ funds не выдаётся.",
      "check": "test",
      "why_check": "APP.PAYMENT_OUTCOME фиксирует insufficient_funds/funds_sufficient, reason и balance_changes. Наличие отказа funds только при недостатке и отсутствие успеха при недостатке доказывают проверку средств.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.insufficient_funds": true,
            "detail.balance_changes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.funds_sufficient": true
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "done",
            "detail.funds_sufficient": false
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.limit_exceeded": true
          }
        }
      ]
    },
    {
      "id": "C10",
      "text": "Денег достаточно для списания всей суммы до нуля, и отрицательный остаток не возникает.",
      "check": "test",
      "why_check": "Событие APP.BALANCE_CHANGED с направлением debit, balance_after=0 и spent_everything=true показывает допустимость списания до нуля. Отсутствие любых balance_after<0 доказывает, что средства не уходили в минус.",
      "expect": [
        {
          "match": {
            "event": "APP.BALANCE_CHANGED",
            "detail.payment_status": "done",
            "detail.direction": "debit",
            "detail.balance_after": 0,
            "detail.spent_everything": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "done",
            "detail.funds_sufficient": true,
            "detail.balance_changes": {"gt": 0}
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.balance_after": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C11",
      "text": "Ни один отклонённый платёж не меняет остатки.",
      "check": "test",
      "why_check": "У всех записей APP.PAYMENT_OUTCOME со статусом rejected счётчик balance_changes обязан быть равен 0; кроме того, запрещены события APP.BALANCE_CHANGED, относящиеся к отклонённому платежу.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.balance_changes": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_OUTCOME",
            "detail.status": "rejected",
            "detail.balance_changes": {"ne": 0}
          }
        },
        {
          "none": {
            "event": "APP.BALANCE_CHANGED",
            "detail.payment_status": "rejected"
          }
        }
      ]
    }
  ]
}
>>>
