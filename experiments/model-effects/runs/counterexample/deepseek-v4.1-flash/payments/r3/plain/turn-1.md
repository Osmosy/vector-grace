<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 848, "completion_tokens": 12295, "total_tokens": 13143, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 9489}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0075042, "allowance": 0.00450252, "tokens": {"input": 848, "output": 12295, "reasoning": 9489, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повтор уже встречавшегося id получает статус duplicate и reason null, в том числе если первая попытка была отклонена.",
      "check": "test",
      "why_check": "APP.PAYMENT_RESULT содержит признак повтора, исход первой попытки, итоговый статус и reason; проверка требует пример повтора после отказа и запрещает любой другой статус или причину у повторов.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": true,
            "detail.original_outcome": "rejected",
            "detail.outcome": "duplicate",
            "detail.reason": {"eq": null}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.outcome": "rejected"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": true,
            "detail.outcome": {"ne": "duplicate"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.outcome": "duplicate",
            "detail.reason": {"ne": null}
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Повторный платёж не изменяет остатки, включая повтор ранее отклонённого платежа.",
      "check": "test",
      "why_check": "Флаг balance_changed в результате и отсутствие событий фактического изменения остатков с признаком повтора доказывают, что повтор ничего не списал и не зачислил.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": true,
            "detail.original_outcome": "rejected",
            "detail.outcome": "duplicate",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": true,
            "detail.balance_changed": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE_APPLIED",
            "detail.is_duplicate": true
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с отсутствующим счётом списания или зачисления отклоняется с причиной no_account и не меняет остатки.",
      "check": "test",
      "why_check": "APP.PAYMENT_RESULT фиксирует accounts_exist и причину; проверка требует отказ no_account при отсутствии счёта, запрещает иной результат для не-повтора и запрещает события изменения остатков для таких платежей.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": false,
            "detail.outcome": "rejected",
            "detail.reason": "no_account",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": false,
            "detail.outcome": {"ne": "rejected"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": false,
            "detail.reason": {"ne": "no_account"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": false,
            "detail.reason": {"in": ["limit", "funds"]}
          }
        },
        {
          "none": {
            "event": "APP.BALANCE_APPLIED",
            "detail.is_duplicate": false,
            "detail.accounts_exist": false
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Платёж больше 1000 рублей отклоняется с причиной limit и не применяется, даже если денег недостаточно.",
      "check": "test",
      "why_check": "Событие результата содержит сумму, состояние счетов и причину, а событие изменения остатков — сумму платежа. Проверка требует отказ limit для суммы больше 1000 при существующих счетах и запрещает иной исход, иную причину или применение такой суммы.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"gt": 1000},
            "detail.outcome": "rejected",
            "detail.reason": "limit",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"gt": 1000},
            "detail.outcome": {"ne": "rejected"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"gt": 1000},
            "detail.reason": {"ne": "limit"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"gt": 1000},
            "detail.reason": "funds"
          }
        },
        {
          "none": {
            "event": "APP.BALANCE_APPLIED",
            "detail.amount": {"gt": 1000}
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей не отклоняется по лимиту и может быть выполнен.",
      "check": "test",
      "why_check": "Проверка требует успешный результат для валидного платежа на 1000 рублей при достатке средств и запрещает причину limit для сумм не больше 1000.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": 1000,
            "detail.sufficient_funds": true,
            "detail.outcome": "done"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"lte": 1000},
            "detail.reason": "limit"
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": 1000,
            "detail.sufficient_funds": true,
            "detail.outcome": {"ne": "done"}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "При недостатке средств платёж отклоняется с причиной funds и не изменяет остатки.",
      "check": "test",
      "why_check": "Проверка связывает признак sufficient_funds с результатом и причиной funds при отсутствии более ранних причин отказа, а также запрещает применение такого платежа.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"lte": 1000},
            "detail.sufficient_funds": false,
            "detail.outcome": "rejected",
            "detail.reason": "funds",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"lte": 1000},
            "detail.sufficient_funds": false,
            "detail.outcome": {"ne": "rejected"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"lte": 1000},
            "detail.sufficient_funds": false,
            "detail.reason": {"ne": "funds"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.sufficient_funds": false,
            "detail.outcome": "done"
          }
        },
        {
          "none": {
            "event": "APP.BALANCE_APPLIED",
            "detail.sufficient_funds": false
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "Средств ровно на сумму платежа достаточно: списание может опустить баланс до нуля, но не ниже.",
      "check": "test",
      "why_check": "Событие результата с exact_funds=true должно быть done, событие списания должно показать balance_after=0, а события с отрицательным остатком запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.is_duplicate": false,
            "detail.accounts_exist": true,
            "detail.amount": {"lte": 1000},
            "detail.sufficient_funds": true,
            "detail.exact_funds": true,
            "detail.outcome": "done"
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE_APPLIED",
            "detail.side": "debit",
            "detail.exact_funds": true,
            "detail.balance_after": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE_APPLIED",
            "detail.balance_after": {"lt": 0}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Любой отклонённый платёж не изменяет остатки.",
      "check": "test",
      "why_check": "APP.PAYMENT_RESULT сообщает balance_changed для каждого отказа, а фактические изменения балансов возможны только через APP.BALANCE_APPLIED; запрет таких записей с исходом rejected доказывает отсутствие изменений.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT_RESULT",
            "detail.outcome": "rejected",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT_RESULT",
            "detail.outcome": "rejected",
            "detail.balance_changed": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE_APPLIED",
            "detail.payment_outcome": "rejected"
          }
        }
      ]
    }
  ]
}
>>>
