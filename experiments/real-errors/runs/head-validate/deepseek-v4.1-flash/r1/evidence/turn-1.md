<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 19640, "completion_tokens": 71745, "total_tokens": 91385, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 58422}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.045993, "allowance": 0.0275958, "tokens": {"input": 19640, "output": 71745, "reasoning": 58422, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля признаётся только при отношении длины по руслу к разрыву не меньше 3, повороте русла не меньше 180° и площади кольца не меньше 0.05·gap²; иначе это изгиб. Валидатор должен сообщать I-05 для петли, не удовлетворяющей критериям.",
    "source": "README.md, раздел «Вода», строка про петлю/изгиб; src/geosite/validate.py, CODES['I-05'] и константы LOOP_MIN_RATIO/LOOP_MIN_TURN_DEG/LOOP_MIN_AREA_K",
    "claims": [
      {
        "id": "C1",
        "text": "Петля с ratio >= 3, поворотом >= 180° и площадью >= 0.05·gap² не даёт I-05",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I05-OK", "detail.has_i05": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Петля с ratio < 3 даёт I-05",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I05-RATIO", "detail.has_i05": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Петля с поворотом < 180° при достаточной площади кольца даёт I-05",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I05-TURN", "detail.has_i05": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Петля с площадью кольца < 0.05·gap² при достаточном повороте даёт I-05",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I05-AREA", "detail.has_i05": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "I-07a: видимое линейное русло ближе 3 км, не петля, длиной не меньше 500 м в круге 2 км и углом входа/выхода не меньше 30° не должно иметь совпадающие in_mountain и out_mountain. Скрытой считается вода при visible=false или hidden_share >= 0.8; контуры водоёмов и короткие/касательные русла вне I-07a. Пакеты без length_2km_m проверяются по прежнему признаку crossings_2km >= 2.",
    "source": "docs/calc/invariants.md, I-07a; README.md, про скрытую воду hidden_share >= 0.8",
    "claims": [
      {
        "id": "C1",
        "text": "Видимое проходящее русло с одинаковыми горами входа и выхода даёт I-07",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I07-VISIBLE", "detail.has_i07": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "hidden_share = 0.2 не делает русло скрытым: одинаковые горы входа и выхода должны давать I-07",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I07-HIDDEN-MINOR", "detail.has_i07": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "hidden_share >= 0.8 исключает русло из I-07a",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I07-HIDDEN-MAX", "detail.has_i07": false}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Короткое русло (120 м) не даёт I-07",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I07-SHORT", "detail.has_i07": false}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Касательное русло с углом 4° не даёт I-07",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I07-TANGENT", "detail.has_i07": false}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Пакет без length_2km_m и без crossing_angle_deg с crossings_2km >= 2 проверяется по прежнему признаку и даёт I-07",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I07-OLD-NOANGLE", "detail.has_i07": true}, "min": 1}
        ]
      },
      {
        "id": "C7",
        "text": "Старый пакет с crossings_2km >= 2 и известным углом 90° даёт I-07",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I07-OLD-ANGLE", "detail.has_i07": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "I-07b: объяснимое совпадение гор входа и выхода даёт причину в самом объекте и строку в quality.warnings для причин «петля», «короткий кусок», «касательная»; «вне круга выборки» в предупреждения не попадает. Скрытая вода и контуры водоёмов вне обеих проверок I-07.",
    "source": "docs/calc/invariants.md, таблица I-07b и абзац про исключения; src/geosite/validate.py, warnings()",
    "claims": [
      {
        "id": "C1",
        "text": "Причина «короткий кусок» у линейного русла ближе 3 км даёт предупреждение",
        "expect": [
          {"match": {"event": "VALIDATE.WARNINGS", "detail.marker": "SCEN-WARN-SHORT", "detail.has_korotkiy": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Причина «касательная» даёт предупреждение",
        "expect": [
          {"match": {"event": "VALIDATE.WARNINGS", "detail.marker": "SCEN-WARN-TANGENT", "detail.has_tangent": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Русло дальше 3 км не даёт I-07b-предупреждения",
        "expect": [
          {"match": {"event": "VALIDATE.WARNINGS", "detail.marker": "SCEN-WARN-FAR", "detail.count": 0}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Причина «вне круга выборки» не попадает в warnings",
        "expect": [
          {"match": {"event": "VALIDATE.WARNINGS", "detail.marker": "SCEN-WARN-OUT", "detail.count": 0}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Контур водоёма geom=area не даёт I-07b-предупреждения",
        "expect": [
          {"match": {"event": "VALIDATE.WARNINGS", "detail.marker": "SCEN-WARN-AREA", "detail.count": 0}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Скрытая вода (visible=false) вне обеих проверок I-07 и не должна давать I-07b-предупреждение",
        "expect": [
          {"match": {"event": "VALIDATE.WARNINGS", "detail.marker": "SCEN-WARN-HIDDEN", "detail.count": 0}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "apply_to_pack записывает результат проверки в quality.valid и quality.violations: при нарушениях valid=false и список нарушений непуст, без нарушений valid=true и список пуст; I-07b-предупреждения добавляются в quality.warnings.",
    "source": "src/geosite/validate.py, docstring модуля и apply_to_pack(); tests/test_validate.py, test_apply_to_pack_marks_invalid",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии нарушения apply_to_pack ставит valid=false, сохраняет нарушения и добавляет I-07b-предупреждение",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.APPLY",
              "detail.marker": "SCEN-APPLY",
              "detail.valid": false,
              "detail.violation_count": {"gte": 1},
              "detail.warn_short": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Без нарушений apply_to_pack ставит valid=true и пустой список нарушений",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.APPLY",
              "detail.marker": "SCEN-APPLY-CLEAN",
              "detail.valid": true,
              "detail.violation_count": 0
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "I-10: поля с эвристикой flow_chosen, water_mouth.closure_index и water_mouth.enclosure обязаны иметь парную уверенность flow_confidence или closure_confidence; низкая уверенность flow_confidence обязана звучать в quality.warnings.",
    "source": "docs/calc/invariants.md, I-10; README.md, раздел «Защита от неверных расчётов»; src/geosite/validate.py, CONFIDENCE_PAIRS",
    "claims": [
      {
        "id": "C1",
        "text": "flow_chosen без flow_confidence даёт I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I10-FLOW-MISS", "detail.has_i10": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "water_mouth.closure_index без closure_confidence даёт I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I10-CLOSURE-MISS", "detail.has_i10": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "water_mouth.enclosure без closure_confidence даёт I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I10-ENCLOSURE-MISS", "detail.has_i10": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "flow_confidence=low без предупреждения в quality.warnings даёт I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I10-LOW", "detail.has_i10": true}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "flow_confidence=low с предупреждением water.flow не даёт I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I10-LOW-WARN", "detail.has_i10": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "I-11: версия модуля в блоке algo сверяется с версией кода; расхождение — нарушение с обеими версиями. Модуль, отсутствующий в старом пакете (например climate до 1.7.0), нарушением не считается.",
    "source": "docs/calc/invariants.md, I-11; tests/test_validate.py, test_i11_version_mismatch_is_violation и test_i11_ignores_modules_missing_from_old_pack",
    "claims": [
      {
        "id": "C1",
        "text": "Несовпадение версии water в пакете с версией кода даёт I-11",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I11-MISMATCH", "detail.has_i11": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Отсутствие climate в старом пакете не даёт I-11",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I11-MISSING-CLIMATE", "detail.has_i11": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "I-14: расхождение water_share_osm и water_share_wc выше допуска обязано иметь причину и не может иметь уверенность high; наличие причины при уверенности high само по себе нарушение.",
    "source": "src/geosite/validate.py, _check_water_calibration(); tests/test_calibrate.py, test_i14_requires_reason_above_tolerance и test_i14_rejects_high_confidence_with_reason",
    "claims": [
      {
        "id": "C1",
        "text": "Расхождение выше допуска без причины и с уверенностью high даёт два нарушения I-14",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I14-NOREASON", "detail.i14_count": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Расхождение выше допуска с причиной, но с уверенностью high даёт I-14",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I14-HIGH", "detail.has_i14": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Расхождение выше допуска с причиной и уверенностью low не даёт I-14",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I14-LOW", "detail.has_i14": false}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Причина при уверенности high даже в пределах допуска даёт I-14",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I14-WITHIN-REASONHIGH", "detail.has_i14": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "I-15: доли покрова должны быть в [0,1], а сумма групп WorldCover (без OSM-воды water) не должна превышать 1; OSM-вода water и снимок water_wc не складываются в одну сумму.",
    "source": "src/geosite/validate.py, _check_water_calibration(); tests/test_calibrate.py, test_i15_shares_and_sum",
    "claims": [
      {
        "id": "C1",
        "text": "Доля покрова вне [0,1] даёт I-15",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I15-RANGE", "detail.has_i15": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Сумма WorldCover-групп больше 1 даёт I-15",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I15-OVER", "detail.has_i15": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Большая OSM-вода water не прибавляется к сумме WorldCover-групп и не вызывает I-15",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-I15-OSM-EXCLUDED", "detail.has_i15": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Паспорт DEM-слоя: Copernicus — dsm_smoothed, 30 м, EGM2008; SRTM — тоже dsm_smoothed, но EGM96; при явном вызове DTM (gedtm30, kind=dtm) сохраняются переданные kind и resolution_m.",
    "source": "tests/test_dem_meta.py, test_file_block_copernicus, test_file_block_srtm_is_surface_too, test_file_block_keeps_explicit_kind; README.md, раздел «Рельеф»",
    "claims": [
      {
        "id": "C1",
        "text": "file_block('copernicus') возвращает kind=dsm_smoothed, resolution_m=30, vertical_datum=EGM2008",
        "expect": [
          {
            "match": {
              "event": "DEM.FILE_BLOCK",
              "detail.source": "copernicus",
              "detail.kind": "dsm_smoothed",
              "detail.resolution_m": 30.0,
              "detail.vertical_datum": "EGM2008"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "file_block('srtm') возвращает kind=dsm_smoothed и vertical_datum=EGM96",
        "expect": [
          {
            "match": {
              "event": "DEM.FILE_BLOCK",
              "detail.source": "srtm",
              "detail.kind": "dsm_smoothed",
              "detail.vertical_datum": "EGM96"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "file_block('gedtm30', kind='dtm', resolution_m=30) сохраняет kind=dtm и resolution_m=30",
        "expect": [
          {
            "match": {
              "event": "DEM.FILE_BLOCK",
              "detail.source": "gedtm30",
              "detail.kind": "dtm",
              "detail.resolution_m": 30.0
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "П7: уверенность полей по DSM падает с ростом застроенности: <0.2 — high, 0.2–<0.5 — medium, >=0.5 — low; DTM в плотной застройке не ниже medium; без данных покрова считается открытый случай и high.",
    "source": "tests/test_dem_meta.py, test_p7_dsm_confidence_by_built, test_p7_dtm_is_better_but_not_perfect_in_city, test_p7_without_land_cover_assumes_open; README.md, П7",
    "claims": [
      {
        "id": "C1",
        "text": "DSM при built=0.19 даёт high",
        "expect": [
          {"match": {"event": "DEM.CONFIDENCE", "detail.kind": "dsm_smoothed", "detail.built": 0.19, "detail.result": "high"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "DSM при built=0.2 даёт medium",
        "expect": [
          {"match": {"event": "DEM.CONFIDENCE", "detail.kind": "dsm_smoothed", "detail.built": 0.2, "detail.result": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "DSM при built=0.5 даёт low",
        "expect": [
          {"match": {"event": "DEM.CONFIDENCE", "detail.kind": "dsm_smoothed", "detail.built": 0.5, "detail.result": "low"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "DTM при built=0.82 даёт medium, а не low",
        "expect": [
          {"match": {"event": "DEM.CONFIDENCE", "detail.kind": "dtm", "detail.built": 0.82, "detail.result": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "DSM без данных о застройке даёт high",
        "expect": [
          {"match": {"event": "DEM.CONFIDENCE", "detail.kind": "dsm_smoothed", "detail.built_none": true, "detail.result": "high"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Если в пакете указан dem_kind, поля по рельефу обязаны называть dem_layer; при dem_confidence medium/low в quality.warnings должно быть предупреждение П7, иначе это I-10.",
    "source": "src/geosite/validate.py, _check_dem_layer(); tests/test_dem_meta.py, test_i10_requires_dem_layer_on_relief_fields и test_i10_requires_warning_when_relief_confidence_is_low",
    "claims": [
      {
        "id": "C1",
        "text": "point и dragon_vein без dem_layer при заданном dem_kind дают два I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-DEMLAYER-MISS", "detail.i10_count": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "point и dragon_vein с dem_layer не дают I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-DEMLAYER-OK", "detail.has_i10": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "dem_confidence=low без П7-предупреждения даёт I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-DEMLAYER-LOW", "detail.has_i10": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "dem_confidence=low с П7-предупреждением не даёт I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.marker": "SCEN-DEMLAYER-LOW-WARN", "detail.has_i10": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Калибровка воды: reason_for различает axis_line, stale_osm, shadow, tidal_flat; choose сохраняет OSM, кроме случаев слепого OSM; confidence_for даёт high/medium/low по допуску и ring_diff; коды причин — только из закрытого списка; explain('bridge') = 'мост', explain(None) = None.",
    "source": "tests/test_calibrate.py; README.md, раздел «Калибровка»",
    "claims": [
      {
        "id": "C1",
        "text": "reason_for(0.0, 0.35, linear_km=1.2) = axis_line",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.a": 0.0, "detail.b": 0.35, "detail.result": "axis_line"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "reason_for(0.001, 0.2, linear_km=0.0) = stale_osm",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.a": 0.001, "detail.b": 0.2, "detail.result": "stale_osm"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "reason_for(0.02, 0.09, built_share=0.8) = shadow",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.a": 0.02, "detail.b": 0.09, "detail.result": "shadow"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "reason_for(0.042, 0.194, built_share=0.8) = stale_osm, а не shadow",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.a": 0.042, "detail.b": 0.194, "detail.result": "stale_osm"}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "reason_for(0.49, 0.39, tidal=True) = tidal_flat",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.a": 0.49, "detail.b": 0.39, "detail.result": "tidal_flat"}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "reason_for(0.49, 0.39, tidal=False) = stale_osm",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.a": 0.49, "detail.b": 0.39, "detail.result": "stale_osm"}, "min": 1}
        ]
      },
      {
        "id": "C7",
        "text": "choose(0.49, 0.39, reason='tidal_flat') сохраняет OSM 0.49",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.a": 0.49, "detail.b": 0.39, "detail.reason": "tidal_flat", "detail.result": 0.49}, "min": 1}
        ]
      },
      {
        "id": "C8",
        "text": "choose(0.0, 0.35, reason='axis_line') берёт снимок 0.35",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.a": 0.0, "detail.b": 0.35, "detail.reason": "axis_line", "detail.result": 0.35}, "min": 1}
        ]
      },
      {
        "id": "C9",
        "text": "choose(0.004, 0.12, reason='stale_osm') берёт снимок 0.12 при слепом OSM",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.a": 0.004, "detail.b": 0.12, "detail.reason": "stale_osm", "detail.result": 0.12}, "min": 1}
        ]
      },
      {
        "id": "C10",
        "text": "choose(0.10, 0.20, reason='stale_osm') сохраняет OSM 0.10, когда OSM видит сопоставимо",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.a": 0.1, "detail.b": 0.2, "detail.reason": "stale_osm", "detail.result": 0.1}, "min": 1}
        ]
      },
      {
        "id": "C11",
        "text": "explain('bridge') = 'мост'",
        "expect": [
          {"match": {"event": "CAL.EXPLAIN", "detail.arg": "bridge", "detail.result": "мост"}, "min": 1}
        ]
      },
      {
        "id": "C12",
        "text": "explain(None) = None",
        "expect": [
          {"match": {"event": "CAL.EXPLAIN", "detail.arg_none": true, "detail.result_is_none": true}, "min": 1}
        ]
      },
      {
        "id": "C13",
        "text": "confidence_for(0.20, 0.215, ring_diff=0.002, reason=None) = high",
        "expect": [
          {"match": {"event": "CAL.CONFIDENCE", "detail.a": 0.2, "detail.b": 0.215, "detail.result": "high"}, "min": 1}
        ]
      },
      {
        "id": "C14",
        "text": "confidence_for(0.05, 0.06, ring_diff=0.02, reason=None) = medium",
        "expect": [
          {"match": {"event": "CAL.CONFIDENCE", "detail.a": 0.05, "detail.b": 0.06, "detail.result": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C15",
        "text": "confidence_for(0.0, 0.35, ring_diff=0.1, reason='axis_line') = low",
        "expect": [
          {"match": {"event": "CAL.CONFIDENCE", "detail.a": 0.0, "detail.b": 0.35, "detail.result": "low"}, "min": 1}
        ]
      },
      {
        "id": "C16",
        "text": "reason_for не возвращает кодов причин вне закрытого списка",
        "expect": [
          {"none": {"event": "CAL.REASON", "detail.result_known": false}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

_VALIDATE_REQS = [
    "REQ-0001",
    "REQ-0002",
    "REQ-0005",
    "REQ-0006",
    "REQ-0007",
    "REQ-0008",
    "REQ-0011",
]
_CAL_REQS = ["REQ-0012"]
_REASON_CODES = {
    "axis_line",
    "bridge",
    "dock_lock",
    "tidal_flat",
    "stale_osm",
    "shadow",
    "sea_in_ring",
}


def _flatten(obj):
    if isinstance(obj, dict):
        for value in obj.values():
            yield from _flatten(value)
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            yield from _flatten(value)
    else:
        yield obj


def _find_pack(obj):
    if isinstance(obj, dict):
        if "query" in obj and (
            "sectors" in obj or "water" in obj or "quality" in obj or "schema" in obj
        ):
            return obj
        if "sectors" in obj and "algo" in obj:
            return obj
        for value in obj.values():
            found = _find_pack(value)
            if found is not None:
                return found
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            found = _find_pack(value)
            if found is not None:
                return found
    return None


def _marker(pack):
    if isinstance(pack, dict):
        query = pack.get("query")
        if isinstance(query, dict) and query.get("input") is not None:
            return str(query.get("input"))
    return ""


def _numbers(args):
    nums = []
    if isinstance(args, dict):
        positional_key = None
        for key in ("args", "positional", "pos_args", "argv"):
            if key in args and isinstance(args[key], (list, tuple)):
                positional_key = key
                break
        if positional_key is not None:
            for value in _flatten(args[positional_key]):
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    nums.append(value)
            for key, value in args.items():
                if key == positional_key:
                    continue
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    nums.append(value)
                else:
                    for nested in _flatten(value):
                        if isinstance(nested, (int, float)) and not isinstance(nested, bool):
                            nums.append(nested)
            return nums
        for value in args.values():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                nums.append(value)
        if len(nums) >= 2:
            return nums
        for value in _flatten(args):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if not nums or value != nums[0]:
                    nums.append(value)
        return nums
    for value in _flatten(args):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            nums.append(value)
    return nums


def _first_scalar(args):
    for value in _flatten(args):
        if not isinstance(value, (dict, list, tuple)):
            return value
    return None


def _strings(args):
    return [value for value in _flatten(args) if isinstance(value, str)]


def _first_string(args):
    values = _strings(args)
    return values[0] if values else None


def _simple_result(value):
    if isinstance(value, str) or value is None or isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    return str(value)


def prove_validate(args, result):
    pack = _find_pack(args) or {}
    codes = []
    if isinstance(result, (list, tuple)):
        for item in result:
            if isinstance(item, dict) and item.get("code") is not None:
                codes.append(str(item.get("code")))
    detail = {
        "marker": _marker(pack),
        "count": len(codes),
        "codes": ",".join(codes),
        "i10_count": codes.count("I-10"),
        "i14_count": codes.count("I-14"),
        "i15_count": codes.count("I-15"),
    }
    for suffix in (
        "01",
        "02",
        "03",
        "04",
        "05",
        "06",
        "07",
        "08",
        "09",
        "10",
        "11",
        "12",
        "14",
        "15",
    ):
        detail["has_i" + suffix] = ("I-" + suffix) in codes
    emit("VALIDATE.DONE", req=list(_VALIDATE_REQS), detail=detail)


def prove_warnings(args, result):
    pack = _find_pack(args) or {}
    items = list(result) if isinstance(result, (list, tuple)) else []
    joined = " | ".join(str(item) for item in items)
    emit(
        "VALIDATE.WARNINGS",
        req=["REQ-0003"],
        detail={
            "marker": _marker(pack),
            "count": len(items),
            "has_korotkiy": "короткий кусок" in joined,
            "has_petlya": "петля" in joined,
            "has_tangent": "касательная" in joined,
        },
    )


def prove_apply(args, result):
    pack = result if isinstance(result, dict) else None
    if pack is None:
        pack = _find_pack(args) or {}
    quality = pack.get("quality") or {}
    warnings_list = quality.get("warnings") or []
    violations_list = quality.get("violations") or []
    joined = " | ".join(str(item) for item in warnings_list) if isinstance(
        warnings_list, (list, tuple)
    ) else str(warnings_list)
    emit(
        "VALIDATE.APPLY",
        req=["REQ-0004"],
        detail={
            "marker": _marker(pack),
            "valid": quality.get("valid"),
            "violation_count": len(violations_list)
            if isinstance(violations_list, (list, tuple))
            else 0,
            "warnings_count": len(warnings_list)
            if isinstance(warnings_list, (list, tuple))
            else 0,
            "warn_short": "короткий кусок" in joined,
        },
    )


def prove_reason_for(args, result):
    nums = _numbers(args)
    a = nums[0] if len(nums) > 0 else None
    b = nums[1] if len(nums) > 1 else None
    known = result is None or (
        isinstance(result, str) and result in _REASON_CODES
    )
    emit(
        "CAL.REASON",
        req=list(_CAL_REQS),
        detail={
            "a": a,
            "b": b,
            "result": _simple_result(result),
            "result_is_none": result is None,
            "result_known": bool(known),
        },
    )


def prove_confidence_for(args, result):
    nums = _numbers(args)
    a = nums[0] if len(nums) > 0 else None
    b = nums[1] if len(nums) > 1 else None
    emit(
        "CAL.CONFIDENCE",
        req=list(_CAL_REQS),
        detail={
            "a": a,
            "b": b,
            "result": _simple_result(result),
            "reason": _first_string(args),
        },
    )


def prove_choose(args, result):
    nums = _numbers(args)
    a = nums[0] if len(nums) > 0 else None
    b = nums[1] if len(nums) > 1 else None
    emit(
        "CAL.CHOOSE",
        req=list(_CAL_REQS),
        detail={
            "a": a,
            "b": b,
            "result": _simple_result(result),
            "reason": _first_string(args),
        },
    )


def prove_explain(args, result):
    arg = _first_scalar(args)
    emit(
        "CAL.EXPLAIN",
        req=list(_CAL_REQS),
        detail={
            "arg": _simple_result(arg),
            "arg_none": arg is None,
            "result": _simple_result(result),
            "result_is_none": result is None,
            "result_exists": result is not None,
        },
    )


def prove_file_block(args, result):
    block = result if isinstance(result, dict) else {}
    kind_value = block.get("kind")
    source = block.get("source")
    if source is None:
        strings = _strings(args)
        candidates = [item for item in strings if item != kind_value]
        source = candidates[0] if candidates else (strings[0] if strings else None)
    emit(
        "DEM.FILE_BLOCK",
        req=["REQ-0009"],
        detail={
            "source": str(source) if source is not None else "",
            "kind": block.get("kind"),
            "resolution_m": block.get("resolution_m"),
            "vertical_datum": block.get("vertical_datum"),
            "license": block.get("license"),
        },
    )


def prove_relief_confidence(args, result):
    values = list(_flatten(args))
    kind = None
    non_strings = []
    for value in values:
        if isinstance(value, str) and kind is None:
            kind = value
        elif not isinstance(value, str):
            non_strings.append(value)
    found_built = bool(non_strings)
    built_value = non_strings[0] if non_strings else None
    built = (
        built_value
        if isinstance(built_value, (int, float)) and not isinstance(built_value, bool)
        else None
    )
    emit(
        "DEM.CONFIDENCE",
        req=["REQ-0010"],
        detail={
            "kind": kind,
            "built": built,
            "built_none": found_built and built_value is None,
            "result": _simple_result(result),
        },
    )


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.validate:apply_to_pack": prove_apply,
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.calibrate:choose": prove_choose,
    "geosite.calibrate:explain": prove_explain,
    "geosite.dem:file_block": prove_file_block,
    "geosite.dem:relief_confidence": prove_relief_confidence,
}
>>>

<<<FILE test_scenario.py
from geosite import validate as V


def _pack(marker, *, water=None, sectors=None, land_cover=None, quality=None):
    pack = {
        "schema": "site_pack/1",
        "query": {"input": marker, "kind": "point", "resolved_by": "scenario"},
        "site": {
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 30.0,
            "precision": "point",
            "utm_epsg": 32630,
        },
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "model",
            "confidence": "low",
            "near_boundary": False,
        },
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [] if sectors is None else sectors,
        "water": [] if water is None else water,
        "quality": {"warnings": [], "notes": []} if quality is None else quality,
        "algo": dict(V.CODE_VERSIONS),
        "attribution": [],
    }
    if land_cover is not None:
        pack["land_cover"] = land_cover
    return pack


def _water(**over):
    item = {
        "id": "w-scenario",
        "name": "Scenario water",
        "kind": "river",
        "geom": "line",
        "nearest_m": 500.0,
        "in_mountain": "坤",
        "out_mountain": "坤",
        "visible": True,
        "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
        "crossings_2km": 2,
        "loop": None,
        "confluences": [],
        "flow_chosen": "downstream_toward_end",
        "flow_rule": 1,
        "flow_confidence": "high",
        "water_mouth": None,
    }
    item.update(over)
    return item


def _sector(**over):
    item = {"mountain": "子", "from_deg": 352.5, "to_deg": 7.5, "rings": []}
    item.update(over)
    return item


def test_scenario_i05_loop_rules():
    V.validate(
        _pack(
            "SCEN-I05-OK",
            water=[
                _water(
                    id="i05-ok",
                    loop={
                        "gap_m": 1000.0,
                        "along_m": 5000.0,
                        "ratio": 5.0,
                        "turn_deg": 200.0,
                        "area_k": 0.1,
                    },
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I05-RATIO",
            water=[
                _water(
                    id="i05-ratio",
                    loop={
                        "gap_m": 1000.0,
                        "along_m": 1500.0,
                        "ratio": 1.5,
                        "turn_deg": 270.0,
                        "area_k": 0.1,
                    },
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I05-TURN",
            water=[
                _water(
                    id="i05-turn",
                    loop={
                        "gap_m": 1000.0,
                        "along_m": 5000.0,
                        "ratio": 5.0,
                        "turn_deg": 90.0,
                        "area_k": 0.1,
                    },
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I05-AREA",
            water=[
                _water(
                    id="i05-area",
                    loop={
                        "gap_m": 1000.0,
                        "along_m": 5000.0,
                        "ratio": 5.0,
                        "turn_deg": 270.0,
                        "area_k": 0.01,
                    },
                )
            ],
        )
    )


def test_scenario_i07_rules():
    V.validate(_pack("SCEN-I07-VISIBLE", water=[_water(id="i07-vis", visible=True)]))
    V.validate(
        _pack(
            "SCEN-I07-HIDDEN-MINOR",
            water=[_water(id="i07-minor", visible=True, hidden_share=0.2)],
        )
    )
    V.validate(
        _pack(
            "SCEN-I07-HIDDEN-MAX",
            water=[_water(id="i07-max", visible=True, hidden_share=0.95)],
        )
    )
    V.validate(
        _pack(
            "SCEN-I07-SHORT",
            water=[
                _water(
                    id="i07-short",
                    visible=True,
                    length_2km_m=120.0,
                    crossing_angle_deg=90.0,
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I07-TANGENT",
            water=[
                _water(
                    id="i07-tan",
                    visible=True,
                    length_2km_m=900.0,
                    crossing_angle_deg=4.0,
                )
            ],
        )
    )

    old_no_angle = _water(id="i07-old-noangle", visible=True, crossings_2km=2)
    old_no_angle.pop("length_2km_m", None)
    old_no_angle.pop("crossing_angle_deg", None)
    V.validate(_pack("SCEN-I07-OLD-NOANGLE", water=[old_no_angle]))

    old_angle = _water(id="i07-old-angle", visible=True, crossings_2km=2)
    old_angle.pop("length_2km_m", None)
    V.validate(_pack("SCEN-I07-OLD-ANGLE", water=[old_angle]))


def test_scenario_i07b_warnings():
    base = _water(
        id="warn",
        visible=True,
        nearest_m=500.0,
        length_2km_m=120.0,
        same_mountain_reason="короткий кусок",
    )
    V.warnings(_pack("SCEN-WARN-SHORT", water=[base]))

    far = dict(base)
    far["nearest_m"] = 5000.0
    V.warnings(_pack("SCEN-WARN-FAR", water=[far]))

    outside = dict(base)
    outside["same_mountain_reason"] = "вне круга выборки"
    V.warnings(_pack("SCEN-WARN-OUT", water=[outside]))

    area = dict(base)
    area["same_mountain_reason"] = "петля"
    area["geom"] = "area"
    V.warnings(_pack("SCEN-WARN-AREA", water=[area]))

    tangent = dict(base)
    tangent["same_mountain_reason"] = "касательная"
    tangent["length_2km_m"] = 900.0
    tangent["crossing_angle_deg"] = 4.0
    V.warnings(_pack("SCEN-WARN-TANGENT", water=[tangent]))

    hidden = dict(base)
    hidden["same_mountain_reason"] = "петля"
    hidden["visible"] = False
    V.warnings(_pack("SCEN-WARN-HIDDEN", water=[hidden]))


def test_scenario_apply_to_pack():
    pack = _pack(
        "SCEN-APPLY",
        water=[
            _water(
                id="apply-w",
                nearest_m=-5.0,
                length_2km_m=120.0,
                same_mountain_reason="короткий кусок",
            )
        ],
    )
    violations = V.validate(pack)
    V.apply_to_pack(pack, violations)

    clean = _pack("SCEN-APPLY-CLEAN")
    clean_violations = V.validate(clean)
    V.apply_to_pack(clean, clean_violations)


def test_scenario_i10_rules():
    flow_missing = _water(id="i10-flow")
    flow_missing.pop("flow_confidence", None)
    V.validate(_pack("SCEN-I10-FLOW-MISS", water=[flow_missing]))

    V.validate(
        _pack(
            "SCEN-I10-CLOSURE-MISS",
            water=[_water(id="i10-closure", water_mouth={"closure_index": 0.5})],
        )
    )
    V.validate(
        _pack(
            "SCEN-I10-ENCLOSURE-MISS",
            water=[_water(id="i10-enclosure", water_mouth={"enclosure": True})],
        )
    )
    V.validate(
        _pack(
            "SCEN-I10-LOW",
            water=[_water(id="i10-low", flow_confidence="low")],
        )
    )
    V.validate(
        _pack(
            "SCEN-I10-LOW-WARN",
            water=[_water(id="i10-low-w", flow_confidence="low")],
            quality={"warnings": ["water.flow: low"], "notes": []},
        )
    )


def test_scenario_i11_rules():
    pack = _pack("SCEN-I11-MISMATCH", water=[_water(id="i11-w")])
    pack["algo"] = dict(V.CODE_VERSIONS)
    pack["algo"]["water"] = "0.0.0"
    V.validate(pack)

    old = _pack("SCEN-I11-MISSING-CLIMATE", water=[_water(id="i11-w2")])
    old["algo"].pop("climate", None)
    V.validate(old)


def test_scenario_i14_i15_rules():
    V.validate(
        _pack(
            "SCEN-I14-NOREASON",
            sectors=[
                _sector(
                    water_share=0.8,
                    water_share_osm=0.8,
                    water_share_wc=0.1,
                    water_share_confidence="high",
                    water_share_reason=None,
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I14-HIGH",
            sectors=[
                _sector(
                    water_share=0.8,
                    water_share_osm=0.8,
                    water_share_wc=0.1,
                    water_share_confidence="high",
                    water_share_reason="tidal_flat",
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I14-LOW",
            sectors=[
                _sector(
                    water_share=0.8,
                    water_share_osm=0.8,
                    water_share_wc=0.1,
                    water_share_confidence="low",
                    water_share_reason="tidal_flat",
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I14-WITHIN-REASONHIGH",
            sectors=[
                _sector(
                    water_share=0.2,
                    water_share_osm=0.2,
                    water_share_wc=0.2,
                    water_share_confidence="high",
                    water_share_reason="shadow",
                )
            ],
        )
    )

    V.validate(
        _pack(
            "SCEN-I15-RANGE",
            land_cover={
                "water": 1.4,
                "water_wc": 0.1,
                "built": 0.1,
                "tree": 0.1,
                "open": 0.1,
            },
        )
    )
    V.validate(
        _pack(
            "SCEN-I15-OVER",
            land_cover={
                "water": 0.30,
                "water_wc": 0.20,
                "built": 0.70,
                "tree": 0.10,
                "open": 0.05,
            },
        )
    )
    V.validate(
        _pack(
            "SCEN-I15-OSM-EXCLUDED",
            land_cover={
                "water": 0.9,
                "water_wc": 0.2,
                "built": 0.4,
                "tree": 0.2,
                "open": 0.1,
            },
        )
    )


def test_scenario_dem_layer_rules():
    miss = _pack(
        "SCEN-DEMLAYER-MISS",
        quality={
            "dem_kind": "dsm_smoothed",
            "dem_confidence": "high",
            "warnings": [],
            "notes": [],
        },
    )
    miss["point"] = {"slope_deg": 1.0}
    miss["dragon_vein"] = {"length_km": 1.0}
    V.validate(miss)

    ok = _pack(
        "SCEN-DEMLAYER-OK",
        quality={
            "dem_kind": "dsm_smoothed",
            "dem_confidence": "high",
            "warnings": [],
            "notes": [],
        },
    )
    ok["point"] = {"slope_deg": 1.0, "dem_layer": "dsm_smoothed"}
    ok["dragon_vein"] = {"length_km": 1.0, "dem_layer": "dsm_smoothed"}
    V.validate(ok)

    V.validate(
        _pack(
            "SCEN-DEMLAYER-LOW",
            quality={
                "dem_kind": "dsm_smoothed",
                "dem_confidence": "low",
                "warnings": [],
                "notes": [],
            },
        )
    )
    V.validate(
        _pack(
            "SCEN-DEMLAYER-LOW-WARN",
            quality={
                "dem_kind": "dsm_smoothed",
                "dem_confidence": "low",
                "warnings": [
                    "рельеф: уверенность полей по рельефу low (П7): слой dsm_smoothed"
                ],
                "notes": [],
            },
        )
    )
>>>

<<<FILE bugs.json
{
  "REQ-0001#C3": "validate проверяет критерии петли через AND (turn < 180 AND area < 0.05), поэтому петля с поворотом меньше 180° при достаточной площади кольца не получает I-05, хотя по требованию должны выполняться оба дополнительных критерия.",
  "REQ-0001#C4": "validate проверяет критерии петли через AND (turn < 180 AND area < 0.05), поэтому петля с площадью кольца меньше 0.05·gap² при достаточном повороте не получает I-05, хотя по требованию должны выполняться оба дополнительных критерия.",
  "REQ-0002#C2": "В I-07a условие исключения скрытой воды написано как `not water.get(\"hidden_share\")`, поэтому любое ненулевое значение hidden_share (например 0.2) исключает русло из проверки. По документации скрытой считается вода только при hidden_share >= 0.8 (или visible=false).",
  "REQ-0002#C6": "Для пакета без length_2km_m validate использует crossings_2km >= 2 как признак длины, но всё равно требует crossing_angle_deg >= 30° и при отсутствии угла считает его нулём. По документации старые пакеты без length_2km_m проверяются по прежнему признаку crossings_2km >= 2.",
  "REQ-0003#C6": "warnings() не исключает скрытую воду (visible=false или hidden_share >= 0.8): при наличии same_mountain_reason у скрытого линейного русла ближе 3 км всё равно добавляется строка I-07b, хотя по документации скрытая вода остаётся вне обеих проверок I-07."
}
>>>
