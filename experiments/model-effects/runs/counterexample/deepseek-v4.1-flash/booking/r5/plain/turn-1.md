<!-- model: deepseek-v4.1-flash temperature: 0.7 finish: stop usage: {"prompt_tokens": 825, "completion_tokens": 7498, "total_tokens": 8323, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 6123}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00462255, "allowance": 0.00277353, "tokens": {"input": 825, "output": 7498, "reasoning": 6123, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": [
    {
      "id": "C1",
      "text": "Заявка с концом не позже начала получает решение rejected с причиной bad_time; такая заявка не назначается в комнату и не отклоняется по другой причине.",
      "check": "test",
      "why_check": "APP.DECISION фиксирует для каждой заявки вычисленный признак корректности времени, итог и причину; наличие bad_time и отсутствие иных исходов для time_valid=false доказывают правило и его приоритет.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.outcome": "rejected",
            "detail.reason": "bad_time"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.outcome": "rejected",
            "detail.reason": {
              "ne": "bad_time"
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": false,
            "detail.outcome": "assigned"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.outcome": "rejected",
            "detail.reason": "bad_time"
          }
        }
      ]
    }
  ],
  "REQ-0002": [
    {
      "id": "C2",
      "text": "Заявка с корректным временем, для которой ни одна комната не вмещает людей, получает rejected с причиной too_big; при достаточной вместимости too_big не используется.",
      "check": "test",
      "why_check": "APP.DECISION содержит вычисленный признак capacity_sufficient и причину отказа; проверка показывает отказ too_big именно при недостаточной вместимости и отсутствие такого отказа при достаточной.",
      "expect": [
        {
          "match": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": false,
            "detail.outcome": "rejected",
            "detail.reason": "too_big"
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": false,
            "detail.outcome": "rejected",
            "detail.reason": {
              "ne": "too_big"
            }
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.time_valid": true,
            "detail.capacity_sufficient": false,
            "detail.outcome": "assigned"
          }
        },
        {
          "none": {
            "event": "APP.DECISION",
            "detail.capacity_sufficient": true,
            "detail.outcome": "rejected",
            "detail.reason": "too_big"
          }
        }
      ]
    }
  ],
  "REQ-0003": [
    {
      "id": "C3",
      "text": "Ни одно назначение комнаты не создаёт пересечения с уже существующими назначениями в той же комнате.",
      "check": "test",
      "why_check": "При каждом назначении APP.ASSIGNMENT содержит вычисленное число пересекающихся существующих занятий; ноль у назначений и отсутствие положительных значений доказывают отсутствие пересечений.",
      "expect": [
        {
          "match": {
            "event": "APP.ASSIGNMENT",
            "detail.overlap_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNMENT",
            "detail.overlap_count": {
              "gt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C4",
      "text": "Касание границ интервалов разрешено: заявка, начинающаяся ровно в момент окончания существующей, считается совместимой и может быть назначена без пересечения.",
      "check": "test",
      "why_check": "APP.INTERVAL фиксирует граничное касание и результат проверки совместимости, а APP.ASSIGNMENT — фактическое назначение с касанием и нулевым числом пересечений.",
      "expect": [
        {
          "match": {
            "event": "APP.INTERVAL",
            "detail.boundary_touch": true,
            "detail.overlap": false,
            "detail.compatible": true
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.INTERVAL",
            "detail.boundary_touch": true,
            "detail.compatible": false
          }
        },
        {
          "none": {
            "event": "APP.INTERVAL",
            "detail.boundary_touch": true,
            "detail.overlap": true
          }
        },
        {
          "match": {
            "event": "APP.ASSIGNMENT",
            "detail.touches_existing": true,
            "detail.overlap_count": 0
          },
          "min": 1
        },
        {
          "none": {
            "event": "APP.ASSIGNMENT",
            "detail.touches_existing": true,
            "detail.overlap_count": {
              "gt": 0
            }
          }
        }
      ]
    },
    {
      "id": "C5",
      "text": "Реально пересекающийся интервал распознаётся как несовместимый.",
      "check": "test",
      "why_check": "APP.INTERVAL содержит независимо вычисленные признаки overlap и compatible; наличие несовместимого пересечения и отсутствие совместимого пересечения подтверждают правило.</｜DSML｜ parameter>
</｜DSML｜ invoke>
</｜DSML｜ calls>
