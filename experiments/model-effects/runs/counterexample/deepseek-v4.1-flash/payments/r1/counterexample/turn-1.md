<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 1005, "completion_tokens": 20479, "total_tokens": 21484, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 13137, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01243815, "allowance": 0.00746289, "tokens": {"input": 1005, "output": 20479, "reasoning": 13137, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Платёж с уже встречавшимся id получает status=duplicate, reason=null и не изменяет остаток.",
      "check": "test",
      "why_check": "В логе есть результат повтора с обязательными полями, отсутствуют повторы с изменением остатка или другим статусом/причиной, а также отсутствует запись об изменении баланса для duplicate.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": false,
            "detail.status": "duplicate",
            "detail.reason": null,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": false,
            "detail.balance_changed": true
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": false,
            "detail.status": {
              "ne": "duplicate"
            }
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": false,
            "detail.reason": {
              "ne": null
            }
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "duplicate"
          }
        }
      ],
      "counterexample": {
        "text": "Повтор получил статус duplicate, но рядом с правильным повтором остаток всё-таки изменился.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-dup-ok",
              "first_occurrence": false,
              "status": "duplicate",
              "reason": null,
              "balance_changed": false
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-dup-bad",
              "first_occurrence": false,
              "status": "duplicate",
              "reason": null,
              "balance_changed": true
            }
          },
          {
            "event": "APP.BALANCE.CHANGED",
            "detail": {
              "id": "p-dup-bad",
              "payment_outcome": "duplicate",
              "amount": 10
            }
          }
        ]
      }
    },
    {
      "id": "C2",
      "text": "Если первый платёж с данным id был отклонён, его повтор всё равно получает status=duplicate и не меняет остаток.",
      "check": "test",
      "why_check": "В логе присутствует повтор после rejected с обязательным результатом, отсутствуют такие повторы с изменением баланса, иным статусом или записью об изменении остатка.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": false,
            "detail.prior_status": "rejected",
            "detail.status": "duplicate",
            "detail.reason": null,
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": false,
            "detail.prior_status": "rejected",
            "detail.balance_changed": true
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": false,
            "detail.prior_status": "rejected",
            "detail.status": {
              "ne": "duplicate"
            }
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "duplicate",
            "detail.prior_status": "rejected"
          }
        }
      ],
      "counterexample": {
        "text": "После ранее отклонённого платежа повтор не изменил статус на duplicate и списал деньги.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-rejected-first",
              "first_occurrence": false,
              "prior_status": "rejected",
              "status": "duplicate",
              "reason": null,
              "balance_changed": false
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-rejected-first-bad",
              "first_occurrence": false,
              "prior_status": "rejected",
              "status": "duplicate",
              "reason": null,
              "balance_changed": true
            }
          },
          {
            "event": "APP.BALANCE.CHANGED",
            "detail": {
              "id": "p-rejected-first-bad",
              "payment_outcome": "duplicate",
              "prior_status": "rejected",
              "amount": 10
            }
          }
        ]
      }
    }
  ],
  "REQ-0002": [
    {
      "id": "C3",
      "text": "Платёж с отсутствующим счётом списания отклоняется с reason=no_account.",
      "check": "test",
      "why_check": "В логе есть отклонение отсутствующего счёта списания с reason=no_account; нет записей, где такой платёж получил другую причину или изменил остаток.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": false,
            "detail.missing_role": "from",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.missing_role": "from",
            "detail.reason": {
              "ne": "no_account"
            }
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.missing_role": "from",
            "detail.balance_changed": true
          }
        }
      ],
      "counterexample": {
        "text": "При отсутствии счёта списания платёж отклонён с причиной limit вместо no_account.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-missing-from-ok",
              "first_occurrence": true,
              "accounts_exist": false,
              "missing_role": "from",
              "status": "rejected",
              "reason": "no_account",
              "balance_changed": false
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-missing-from-bad",
              "first_occurrence": true,
              "accounts_exist": false,
              "missing_role": "from",
              "status": "rejected",
              "reason": "limit",
              "balance_changed": false
            }
          }
        ]
      }
    },
    {
      "id": "C4",
      "text": "Платёж с отсутствующим счётом зачисления отклоняется с reason=no_account.",
      "check": "test",
      "why_check": "В логе есть отклонение отсутствующего счёта зачисления с reason=no_account; нет записей с другой причиной или изменением остатка для этого случая.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": false,
            "detail.missing_role": "to",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.missing_role": "to",
            "detail.reason": {
              "ne": "no_account"
            }
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.missing_role": "to",
            "detail.balance_changed": true
          }
        }
      ],
      "counterexample": {
        "text": "При отсутствии счёта зачисления платёж отклонён с причиной funds вместо no_account.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-missing-to-ok",
              "first_occurrence": true,
              "accounts_exist": false,
              "missing_role": "to",
              "status": "rejected",
              "reason": "no_account",
              "balance_changed": false
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-missing-to-bad",
              "first_occurrence": true,
              "accounts_exist": false,
              "missing_role": "to",
              "status": "rejected",
              "reason": "funds",
              "balance_changed": false
            }
          }
        ]
      }
    },
    {
      "id": "C5",
      "text": "При одновременном отсутствии счёта, превышении лимита и нехватке денег выбирается первая причина no_account.",
      "check": "test",
      "why_check": "В логе есть комбинированный случай с reason=no_account; отсутствуют такие же случаи с любой другой причиной или изменением остатка.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.missing_account": true,
            "detail.over_limit": true,
            "detail.funds_relation": "short",
            "detail.status": "rejected",
            "detail.reason": "no_account",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.missing_account": true,
            "detail.over_limit": true,
            "detail.funds_relation": "short",
            "detail.reason": {
              "ne": "no_account"
            }
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.missing_account": true,
            "detail.over_limit": true,
            "detail.funds_relation": "short",
            "detail.balance_changed": true
          }
        }
      ],
      "counterexample": {
        "text": "При отсутствии счёта и превышении лимита выбрана причина limit вместо no_account.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-priority-ok",
              "first_occurrence": true,
              "missing_account": true,
              "over_limit": true,
              "funds_relation": "short",
              "status": "rejected",
              "reason": "no_account",
              "balance_changed": false
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-priority-bad",
              "first_occurrence": true,
              "missing_account": true,
              "over_limit": true,
              "funds_relation": "short",
              "status": "rejected",
              "reason": "limit",
              "balance_changed": false
            }
          }
        ]
      }
    }
  ],
  "REQ-0003": [
    {
      "id": "C6",
      "text": "Платёж ровно на 1000 рублей при достаточных средствах проходит и не отклоняется по limit.",
      "check": "test",
      "why_check": "В логе есть успешный платёж ровно на 1000 и фактическое изменение баланса; отсутствуют отклонения такого платежа с reason=limit.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": 1000,
            "detail.funds_relation": "surplus",
            "detail.status": "done",
            "detail.reason": null,
            "detail.balance_changed": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "done",
            "detail.amount": 1000
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": 1000,
            "detail.funds_relation": "surplus",
            "detail.reason": "limit"
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с правильным платежом на 1000 рублей другой платёж ровно на 1000 рублей отклонён по limit.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-1000-ok",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 1000,
              "funds_relation": "surplus",
              "status": "done",
              "reason": null,
              "balance_changed": true
            }
          },
          {
            "event": "APP.BALANCE.CHANGED",
            "detail": {
              "id": "p-1000-ok",
              "payment_outcome": "done",
              "amount": 1000
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-1000-bad",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 1000,
              "funds_relation": "surplus",
              "status": "rejected",
              "reason": "limit",
              "balance_changed": false
            }
          }
        ]
      }
    },
    {
      "id": "C7",
      "text": "Платёж больше 1000 рублей при существующих счетах отклоняется с reason=limit и не меняет остаток.",
      "check": "test",
      "why_check": "В логе есть отклонение платежа больше 1000 с reason=limit; отсутствуют такие платежи с другой причиной, изменённым остатком или записью об успешном списании.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "gt": 1000
            },
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "gt": 1000
            },
            "detail.reason": {
              "ne": "limit"
            }
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "gt": 1000
            },
            "detail.balance_changed": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "done",
            "detail.amount": {
              "gt": 1000
            }
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с правильным отказом платёж больше 1000 рублей был проведён и списал остаток.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-over-ok",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 1001,
              "status": "rejected",
              "reason": "limit",
              "balance_changed": false
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-over-bad",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 1002,
              "status": "done",
              "reason": null,
              "balance_changed": true
            }
          },
          {
            "event": "APP.BALANCE.CHANGED",
            "detail": {
              "id": "p-over-bad",
              "payment_outcome": "done",
              "amount": 1002
            }
          }
        ]
      }
    },
    {
      "id": "C8",
      "text": "При превышении лимита и нехватке денег выбирается limit, а не funds.",
      "check": "test",
      "why_check": "В логе есть комбинированный случай с reason=limit; отсутствуют такие случаи с другой причиной или изменением остатка.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "gt": 1000
            },
            "detail.funds_relation": "short",
            "detail.status": "rejected",
            "detail.reason": "limit",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "gt": 1000
            },
            "detail.funds_relation": "short",
            "detail.reason": {
              "ne": "limit"
            }
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "gt": 1000
            },
            "detail.funds_relation": "short",
            "detail.balance_changed": true
          }
        }
      ],
      "counterexample": {
        "text": "При превышении лимита и нехватке денег выбрана причина funds вместо limit.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-limit-funds-ok",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 1500,
              "funds_relation": "short",
              "status": "rejected",
              "reason": "limit",
              "balance_changed": false
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-limit-funds-bad",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 1500,
              "funds_relation": "short",
              "status": "rejected",
              "reason": "funds",
              "balance_changed": false
            }
          }
        ]
      }
    }
  ],
  "REQ-0004": [
    {
      "id": "C9",
      "text": "Если денег ровно на сумму платежа, платёж проходит и списывает баланс до нуля.",
      "check": "test",
      "why_check": "В логе есть успешный платёж с точным остатком, запись об изменении баланса с итогом 0 и отсутствуют отказы по funds или ненулевой итог для этого случая.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.funds_relation": "exact",
            "detail.amount": {
              "lte": 1000
            },
            "detail.status": "done",
            "detail.reason": null,
            "detail.balance_changed": true
          },
          "min": 1
        },
        {
          "match": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "done",
            "detail.funds_relation": "exact",
            "detail.amount": {
              "lte": 1000
            },
            "detail.after_balance": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.funds_relation": "exact",
            "detail.amount": {
              "lte": 1000
            },
            "detail.reason": "funds"
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "done",
            "detail.funds_relation": "exact",
            "detail.after_balance": {
              "ne": 0
            }
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с правильным списанием до нуля другой платёж с точным остатком отклонён по funds.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-exact-ok",
              "first_occurrence": true,
              "accounts_exist": true,
              "funds_relation": "exact",
              "amount": 100,
              "status": "done",
              "reason": null,
              "balance_changed": true
            }
          },
          {
            "event": "APP.BALANCE.CHANGED",
            "detail": {
              "id": "p-exact-ok",
              "payment_outcome": "done",
              "funds_relation": "exact",
              "amount": 100,
              "after_balance": 0
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-exact-bad",
              "first_occurrence": true,
              "accounts_exist": true,
              "funds_relation": "exact",
              "amount": 100,
              "status": "rejected",
              "reason": "funds",
              "balance_changed": false
            }
          }
        ]
      }
    },
    {
      "id": "C10",
      "text": "При нехватке денег платёж отклоняется с reason=funds и не списывает остаток.",
      "check": "test",
      "why_check": "В логе есть отказ funds для нехватки средств; отсутствуют такие платежи с иной причиной, изменением остатка или успешным списанием.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "lte": 1000
            },
            "detail.funds_relation": "short",
            "detail.status": "rejected",
            "detail.reason": "funds",
            "detail.balance_changed": false
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "lte": 1000
            },
            "detail.funds_relation": "short",
            "detail.reason": {
              "ne": "funds"
            }
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "lte": 1000
            },
            "detail.funds_relation": "short",
            "detail.balance_changed": true
          }
        },
        {
          "none": {
            "event": "APP.BALANCE.CHANGED",
            "detail.payment_outcome": "done",
            "detail.funds_relation": "short"
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с правильным отказом funds другой платёж при нехватке денег был проведён.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-short-ok",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 500,
              "funds_relation": "short",
              "status": "rejected",
              "reason": "funds",
              "balance_changed": false
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-short-bad",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 500,
              "funds_relation": "short",
              "status": "done",
              "reason": null,
              "balance_changed": true
            }
          },
          {
            "event": "APP.BALANCE.CHANGED",
            "detail": {
              "id": "p-short-bad",
              "payment_outcome": "done",
              "funds_relation": "short",
              "amount": 500
            }
          }
        ]
      }
    },
    {
      "id": "C11",
      "text": "При достаточном остатке и сумме не больше 1000 рублей платёж проходит.",
      "check": "test",
      "why_check": "В логе есть успешный платёж с достаточным остатком; отсутствуют отказы таких платежей при существующих счетах и соблюдённом лимите.",
      "expect": [
        {
          "match": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "lte": 1000
            },
            "detail.funds_relation": "surplus",
            "detail.status": "done",
            "detail.reason": null,
            "detail.balance_changed": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "lte": 1000
            },
            "detail.funds_relation": "surplus",
            "detail.status": {
              "ne": "done"
            }
          }
        },
        {
          "none": {
            "event": "APP.PAYMENT.RESULT",
            "detail.first_occurrence": true,
            "detail.accounts_exist": true,
            "detail.amount": {
              "lte": 1000
            },
            "detail.funds_relation": "surplus",
            "detail.reason": {
              "ne": null
            }
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с правильным платежом другой платёж с достаточным остатком и суммой до 1000 отклонён.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-surplus-ok",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 500,
              "funds_relation": "surplus",
              "status": "done",
              "reason": null,
              "balance_changed": true
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-surplus-bad",
              "first_occurrence": true,
              "accounts_exist": true,
              "amount": 500,
              "funds_relation": "surplus",
              "status": "rejected",
              "reason": "funds",
              "balance_changed": false
            }
          }
        ]
      }
    }
  ],
  "REQ-0005": [
    {
      "id": "C12",
      "text": "Любой отклонённый платёж не изменяет остаток.",
      "check": "test",
      "why_check": "В логе есть отклонённые платежи с balance_changed=false; отсутствуют отклонённые платежи с balance_changed=true и записи об изменении баланса с outcome rejected.",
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
            "detail.payment_outcome": "rejected"
          }
        }
      ],
      "counterexample": {
        "text": "Рядом с правильным отклонением другой отклонённый платёж всё же изменил остаток.",
        "log": [
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-reject-ok",
              "status": "rejected",
              "reason": "funds",
              "balance_changed": false
            }
          },
          {
            "event": "APP.BALANCE.CHANGED",
            "detail": {
              "id": "p-done-other",
              "payment_outcome": "done",
              "amount": 100
            }
          },
          {
            "event": "APP.PAYMENT.RESULT",
            "detail": {
              "id": "p-reject-bad",
              "status": "rejected",
              "reason": "funds",
              "balance_changed": true
            }
          },
          {
            "event": "APP.BALANCE.CHANGED",
            "detail": {
              "id": "p-reject-bad",
              "payment_outcome": "rejected",
              "amount": 100
            }
          }
        ]
      }
    }
  ]
}
>>>
