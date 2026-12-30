<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 848, "completion_tokens": 11077, "total_tokens": 11925, "prompt_tokens_details": {"cached_tokens": 512}, "completion_tokens_details": {"reasoning_tokens": 8312}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00669814, "allowance": 0.00401888, "tokens": {"input": 336, "output": 11077, "reasoning": 8312, "cache_read": 512, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Повторный id обрабатывается как duplicate с reason=null, не получает иной статус и не изменяет балансы.",
      "check": "test",
      "why_check": "APP.PAYMENT.RESULT фиксирует id_seen_before, статус, причину и balance_changed; каждое фактическое изменение баланса фиксируется событием APP.BALANCE.CHANGED с итоговым payment_status.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.reason": null,
            "detail.id_seen_before": true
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
            "detail.id_seen_before": true,
            "detail.status": {"ne": "duplicate"}
          }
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
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_status": "duplicate"
          }
        }
      ]
    },
    {
      "id": "C2",
      "text": "Повторный id, первый платёж по которому был отклонён, всё равно получает статус duplicate и не меняет балансы.",
      "check": "test",
      "why_check": "Для duplicate в логе сохраняется статус предыдущей обработки previous_status, поэтому случай rejected→duplicate виден отдельно от остальных повторов.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "duplicate",
            "detail.previous_status": "rejected",
            "detail.id_seen_before": true,
            "detail.reason": null,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_status": "duplicate",
            "detail.previous_status": "rejected"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Первый платёж с отсутствующим счётом списания или зачисления отклоняется с причиной no_account.",
      "check": "test",
      "why_check": "APP.PAYMENT.RESULT содержит флаги missing_from и missing_to, статус rejected и итоговую причину no_account.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.missing_from": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.missing_to": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.missing_from": true,
            "detail.status": {"ne": "rejected"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.missing_to": true,
            "detail.status": {"ne": "rejected"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.missing_from": true,
            "detail.status": "rejected",
            "detail.reason": {"ne": "no_account"}
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.missing_to": true,
            "detail.status": "rejected",
            "detail.reason": {"ne": "no_account"}
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "При одновременном отсутствии счёта, превышении лимита и нехватке денег выбирается no_account.",
      "check": "test",
      "why_check": "Запись показывает, что условия limit_exceeded и нехватки средств присутствовали, но итоговая reason равна no_account.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.missing_to": true,
            "detail.limit_exceeded": true,
            "detail.funds_sufficient": false
          },
          "min": 1
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C5",
      "text": "Платёж ровно на 1000 рублей может быть выполнен, а платёж больше 1000 не может получить статус done.",
      "check": "test",
      "why_check": "В APP.PAYMENT.RESULT видны сумма и статус; граница проверяется непосредственно по amount=1000 и отсутствию done при amount>1000.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.status": "done",
            "detail.amount": 1000,
            "detail.limit_exceeded": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.status": "done",
            "detail.amount": {"gt": 1000}
          }
        }
      ]
    },
    {
      "id": "C6",
      "text": "Платёж больше 1000 отклоняется с причиной limit, даже если денег также недостаточно.",
      "check": "test",
      "why_check": "Запись содержит одновременно limit_exceeded=true и funds_sufficient=false при reason=limit, а отсутствие иных причин для существующего счёта подтверждает приоритет limit над funds.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.account_exists": true,
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.limit_exceeded": true,
            "detail.amount": {"gt": 1000}
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.account_exists": true,
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.limit_exceeded": true,
            "detail.funds_sufficient": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.account_exists": true,
            "detail.status": "rejected",
            "detail.limit_exceeded": true,
            "detail.reason": {"ne": "limit"}
          }
        }
      ]
    }
  ],
  "REQ-0004": [
    {
      "id": "C7",
      "text": "При достаточных деньгах платёж выполняется, в том числе если списание оставляет ровно ноль; отрицательный остаток не возникает.",
      "check": "test",
      "why_check": "APP.PAYMENT.RESULT фиксирует funds_sufficient, exhausts_balance и остаток источника после операции; APP.BALANCE.CHANGED отдельно фиксирует фактическое изменение до нуля и отсутствие отрицательных остатков.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.status": "done",
            "detail.funds_sufficient": true,
            "detail.exhausts_balance": true,
            "detail.source_balance_after": 0
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_status": "done",
            "detail.account_role": "from",
            "detail.after_balance": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.after_balance": {"lt": 0}
          }
        }
      ]
    },
    {
      "id": "C8",
      "text": "При недостатке денег платёж отклоняется с причиной funds и не выполняется.",
      "check": "test",
      "why_check": "В результате платежа видны account_exists, limit_exceeded и funds_sufficient; при отсутствии более приоритетных причин нехватка средств даёт только reason=funds.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.account_exists": true,
            "detail.limit_exceeded": false,
            "detail.funds_sufficient": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.status": "done",
            "detail.funds_sufficient": false
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.id_seen_before": false,
            "detail.account_exists": true,
            "detail.limit_exceeded": false,
            "detail.funds_sufficient": false,
            "detail.status": "rejected",
            "detail.reason": {"ne": "funds"}
          }
        }
      ]
    }
  ],
  "REQ-0005": [
    {
      "id": "C9",
      "text": "Отклонённый платёж не изменяет остатки.",
      "check": "test",
      "why_check": "Для каждого результата пишется balance_changed, а каждое реальное изменение остатка порождает APP.BALANCE.CHANGED с payment_status; отсутствие таких записей и true-флагов для rejected доказывает отсутствие списаний и зачислений.",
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
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_status": "rejected"
          }
        }
      ]
    }
  ]
}
>>>
