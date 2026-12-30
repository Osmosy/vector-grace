<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 848, "completion_tokens": 8702, "total_tokens": 9550, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6111}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0053484, "allowance": 0.00320904, "tokens": {"input": 848, "output": 8702, "reasoning": 6111, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный id получает статус duplicate и reason null, не изменяет остатки; это соблюдается и когда первый платёж с этим id был отклонён, и когда повтор сам содержал бы условие отказа.",
      "check": "test",
      "why_check": "В логе результат платежа содержит статус duplicate и признак неизменности баланса. Отдельная запись подтверждает повтор после отклонённого платежа, а также приоритет duplicate над условиями отказа. Записи об изменении баланса для duplicate запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.reason": null,
            "detail.duplicate_of_rejected": true,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.duplicate_request_has_reject_condition": true,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.balance_changed": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.UPDATED",
            "detail.payment_status": "duplicate"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Платежи с отсутствующим счётом отправителя или получателя отклоняются с reason no_account и не меняют остатки.",
      "check": "test",
      "why_check": "В тестовом прогоне есть оба случая отсутствующего счёта; лог содержит rejected с reason no_account и сторона missing_side from и to. Успешных результатов и изменений баланса для таких платежей быть не должно.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.missing_side": "from",
            "detail.missing_account": true,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.missing_side": "to",
            "detail.missing_account": true,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.missing_account": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.UPDATED",
            "detail.payment_status": "rejected",
            "detail.reason": "no_account"
          }
        }
      ]
    },
    {
      "id": "C3",
      "text": "При одновременном отсутствии счёта, превышении лимита и нехватке средств выбирается первая причина no_account.",
      "check": "test",
      "why_check": "Специальный платёж нарушает все три условия; в логе его reason равен no_account, а записи с reason limit или funds для платежа с отсутствующим счётом запрещены.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.missing_account": true,
            "detail.amount_gt_limit": true,
            "detail.insufficient_funds": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.missing_account": true
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.missing_account": true
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C4",
      "text": "Платёж больше 1000 рублей отклоняется с reason limit, не меняет остатки и имеет приоритет над проверкой средств.",
      "check": "test",
      "why_check": "Для суммы выше лимита лог содержит rejected с reason limit и balance_changed false. Отдельный случай превышения лимита при недостатке средств подтверждает приоритет limit над funds; успешных результатов и обновлений баланса для превышения лимита быть не должно.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.amount_gt_limit": true,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.amount_gt_limit": true,
            "detail.insufficient_funds": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.amount_gt_limit": true
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.amount_gt_limit": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.UPDATED",
            "detail.amount_gt_limit": true
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей допускается и выполняется при достаточных средствах.",
      "check": "test",
      "why_check": "Тестовый платёж с amount_eq_limit true и достаточным балансом даёт результат done и фактическое обновление баланса; отклонения граничного платежа быть не должно.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.reason": null,
            "detail.amount_eq_limit": true,
            "detail.balance_changed": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE.UPDATED",
            "detail.amount_eq_limit": true,
            "detail.payment_status": "done"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.amount_eq_limit": true
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C6",
      "text": "Платёж при недостатке средств отклоняется с reason funds и не меняет остатки.",
      "check": "test",
      "why_check": "В логе платёж с insufficient_funds true получает rejected и reason funds с balance_changed false; успешного результата или обновления баланса для него нет.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.insufficient_funds": true,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.insufficient_funds": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.UPDATED",
            "detail.insufficient_funds": true
          }
        }
      ]
    },
    {
      "id": "C7",
      "text": "При балансе, точно равном сумме платежа, платёж выполняется и списывает счёт до нуля.",
      "check": "test",
      "why_check": "Граничный тест с exact_balance_used true даёт статус done, а лог обновления подтверждает нулевой остаток после списания. Отказ funds для такого платежа запрещён.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.reason": null,
            "detail.exact_balance_used": true,
            "detail.balance_after_zero": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE.UPDATED",
            "detail.exact_balance_used": true,
            "detail.new_balance": 0,
            "detail.payment_status": "done"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.exact_balance_used": true
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.exact_balance_used": true
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C8",
      "text": "Ни один отклонённый платёж не изменяет остатки счетов.",
      "check": "test",
      "why_check": "Все записи APP.PAYMENT.RESULT со статусом rejected обязаны иметь balance_changed false, а каждое фактическое изменение баланса несёт payment_status; запись обновления баланса с payment_status rejected запрещена для всего набора отклонённых случаев.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "rejected",
            "detail.balance_changed": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.UPDATED",
            "detail.payment_status": "rejected"
          }
        }
      ]
    }
  ]
}
>>>
