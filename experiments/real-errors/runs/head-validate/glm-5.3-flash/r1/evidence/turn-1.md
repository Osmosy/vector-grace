<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 18427, "completion_tokens": 26072, "total_tokens": 44499, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01580005, "allowance": 0.01580005, "tokens": {"input": 18427, "output": 26072, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "I-07a (E-020): видимое проходящее русло (geom=line, не скрытое, без петли) ближе 3 км с длиной в круге 2 км >= 500 м и углом вход/выход >= 30 градусов, у которого in_mountain == out_mountain, даёт нарушение I-07.",
    "source": "docs/calc/invariants.md, раздел I-07a",
    "claims": [
      {"id": "C1", "text": "длинное видимое русло с одинаковыми горами входа и выхода — нарушение I-07", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i07a-long", "detail.has_i07": true}, "min": 1}
      ]},
      {"id": "C2", "text": "у того же русла без совпадения гор нарушения I-07 нет", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i07a-different", "detail.has_i07": true}, "min": 1},
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07a-different", "detail.has_i07": true}}
      ]}
    ]
  },
  "REQ-0002": {
    "text": "I-07b (E-020): короткий кусок (<500 м), касательная (угол < 30 градусов) и петля — не нарушение, а предупреждение с причиной (same_mountain_reason превращается в строку quality.warnings); совпадение гор у них не даёт I-07.",
    "source": "docs/calc/invariants.md, раздел I-07b; validate.warnings docstring",
    "claims": [
      {"id": "C1", "text": "короткий кусок с причиной «короткий кусок» — без I-07, предупреждение присутствует", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i07b-short", "detail.has_i07": true}, "min": 1},
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07b-short", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07b-short", "detail.has_short": true}, "min": 1}
      ]},
      {"id": "C2", "text": "касательная с причиной «касательная» — без I-07, предупреждение присутствует", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07b-tangent", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07b-tangent", "detail.has_tangent": true}, "min": 1}
      ]},
      {"id": "C3", "text": "петля с причиной «петля» — без I-07, предупреждение присутствует", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-loop", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-loop", "detail.has_loop": true}, "min": 1}
      ]},
      {"id": "C4", "text": "скрытая вода (visible: false) вне проверки I-07 — ни нарушения, ни предупреждения", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-hidden", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-hidden", "detail.empty": true}, "min": 1}
      ]},
      {"id": "C5", "text": "контур водоёма (geom: area) вне проверки I-07 — ни нарушения, ни предупреждения", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-area", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-area", "detail.empty": true}, "min": 1}
      ]},
      {"id": "C6", "text": "вода дальше 3 км вне проверки I-07 и вне предупреждений", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-far", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-far", "detail.empty": true}, "min": 1}
      ]},
      {"id": "C7", "text": "причина «вне круга выборки» пишется в объекте, но в quality.warnings не попадает (граница замера, а не исключение)", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-outside-ring", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-outside-ring", "detail.empty": true}, "min": 1},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-outside-ring", "detail.has_outside": true}, "min": 1},
        {"none": {"event": "V.WARN", "detail.scenario": "i07-outside-ring", "detail.has_outside": true}}
      ]}
    ]
  },
  "REQ-0003": {
    "text": "I-05: петля обязана иметь отношение (ratio) и порог: без ratio — нарушение; ratio < 3 — нарушение; поворот русла < 180 градусов вместе с площадью < 0.05*gap^2 — нарушение даже при большом ratio; корректная петля (ratio >= 3, поворот >= 180, площадь >= 0.05*gap^2) — нарушения нет.",
    "source": "docs/calc/invariants.md I-05; README.md (критерий петли: ratio >= 3 вместе с поворотом >= 180 и площадью >= 0.05*gap^2)",
    "claims": [
      {"id": "C1", "text": "петля без ratio — нарушение I-05", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i05-no-ratio", "detail.has_i05": true}, "min": 1}
      ]},
      {"id": "C2", "text": "ratio 1.5 < 3 — нарушение I-05", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i05-low-ratio", "detail.has_i05": true}, "min": 1}
      ]},
      {"id": "C3", "text": "поворот 170 градусов и площадь 0.01*gap^2 при ratio 6.7 — нарушение I-05", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i05-turn-area", "detail.has_i05": true}, "min": 1}
      ]},
      {"id": "C4", "text": "корректная петля (ratio 6.7, поворот 200, площадь 0.1*gap^2) — без I-05", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i05-ok", "detail.has_i05": true}}
      ]}
    ]
  },
  "REQ-0004": {
    "text": "I-04/I-12: при width_capped = true и обеих сторонах, упёршихся в предел (capped_sides >= 2), closure_index не может быть задан (I-04); при флаге предела поля closure_index/width_m/left_hill_m/right_hill_m не могут быть нулём (I-12).",
    "source": "docs/calc/invariants.md, коды I-04 и I-12; README (width_capped и null с причиной flat_valley)",
    "claims": [
      {"id": "C1", "text": "closure_index задан при двух упёртых сторонах — I-04", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i04-capped", "detail.has_i04": true}, "min": 1}
      ]},
      {"id": "C2", "text": "closure_index = 0 при флаге предела — I-12", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i12-zero", "detail.has_i12": true}, "min": 1}
      ]},
      {"id": "C3", "text": "closure_index задан при одной упёртой стороне (capped_sides = 1) — нарушения I-04 нет", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i04-one-side", "detail.has_i04": true}}
      ]}
    ]
  },
  "REQ-0005": {
    "text": "I-01/I-02/I-03: имя горы должно быть из набора 24 гор, азимуты — в [0,360); расстояния неотрицательны и не дальше радиуса выборки; доли (hill_share, water_share, continuity, closure_index) — в [0,1].",
    "source": "docs/calc/invariants.md I-01…I-03; README (24 горы, кольца)",
    "claims": [
      {"id": "C1", "text": "недопустимое имя горы — I-01", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i01-bad-mountain", "detail.has_i01": true}, "min": 1}
      ]},
      {"id": "C2", "text": "азимут 400 — I-01", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i01-azimuth", "detail.has_i01": true}, "min": 1}
      ]},
      {"id": "C3", "text": "отрицательное nearest_m — I-02", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i02-neg", "detail.has_i02": true}, "min": 1}
      ]},
      {"id": "C4", "text": "nearest_m дальше радиуса выборки (50 км при радиусе 20 км) — I-02", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i02-far", "detail.has_i02": true}, "min": 1}
      ]},
      {"id": "C5", "text": "hill_share 1.4 — I-03", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i03-share", "detail.has_i03": true}, "min": 1}
      ]},
      {"id": "C6", "text": "continuity 1.4 у духа — I-03", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i03-continuity", "detail.has_i03": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0006": {
    "text": "I-06: слияния одной пары водотоков не дублируются — два слияния с одним «with» ближе 50 м друг к другу дают I-06; разнесённые дальше 50 м — не дают.",
    "source": "docs/calc/invariants.md I-06; README (у реки одна запись, слияния собираются по всем кускам)",
    "claims": [
      {"id": "C1", "text": "дубль слияния (500 и 510 м) — I-06", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i06-dup", "detail.has_i06": true}, "min": 1}
      ]},
      {"id": "C2", "text": "два разных слияния (500 и 900 м) — без I-06", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i06-distinct", "detail.has_i06": true}}
      ]}
    ]
  },
  "REQ-0007": {
    "text": "I-09: высоты вне диапазона [-430, 8850] м — нарушение; высота точки обязана совпадать с DEM в пределах 1 м, когда точка DEM передана.",
    "source": "docs/calc/invariants.md I-09",
    "claims": [
      {"id": "C1", "text": "elev_m 12000 — I-09", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i09-range", "detail.has_i09": true}, "min": 1}
      ]},
      {"id": "C2", "text": "elev_m 30 против dem_point 35 — I-09", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i09-dem", "detail.has_i09": true}, "min": 1}
      ]},
      {"id": "C3", "text": "elev_m 30 против dem_point 30.5 — нарушения I-09 нет", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i09-dem-ok", "detail.has_i09": true}}
      ]}
    ]
  },
  "REQ-0008": {
    "text": "I-08: если выбрано направление течения (flow_chosen), в пакете обязано быть правило выбора flow_rule; I-10: flow_confidence = low обязано звучать в quality.warnings (упоминание water.flow или flow_conflict).",
    "source": "docs/calc/invariants.md I-08, I-10; README (flow_chosen, flow_rule, flow_confidence)",
    "claims": [
      {"id": "C1", "text": "flow_chosen без flow_rule — I-08", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i08-flow", "detail.has_i08": true}, "min": 1}
      ]},
      {"id": "C2", "text": "flow_confidence low без предупреждения — I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i10-low-flow", "detail.has_i10": true}, "min": 1}
      ]},
      {"id": "C3", "text": "flow_confidence low с предупреждением water.flow — без I-10", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i10-low-flow-warn", "detail.has_i10": true}}
      ]}
    ]
  },
  "REQ-0009": {
    "text": "I-10 (R1): эвристическое поле обязано нести парную уверенность — flow_chosen требует flow_confidence, water_mouth.closure_index и water_mouth.enclosure требуют water_mouth.closure_confidence; отсутствие пары — нарушение.",
    "source": "docs/calc/invariants.md, таблица CONFIDENCE_PAIRS",
    "claims": [
      {"id": "C1", "text": "closure_index без closure_confidence — I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i10-pair-closure", "detail.has_i10": true}, "min": 1}
      ]},
      {"id": "C2", "text": "closure_index с closure_confidence — без I-10", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i10-pair-closure-ok", "detail.has_i10": true}}
      ]},
      {"id": "C3", "text": "flow_chosen без flow_confidence — I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i10-pair-flow", "detail.has_i10": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0010": {
    "text": "I-11: версии алгоритмов в пакете сверяются с версиями кода; расхождение — нарушение с обоими числами; модуль, которого в пакете нет вовсе (старый пакет до 1.7.0), нарушением не считается; пустой блок algo — нарушение.",
    "source": "docs/calc/invariants.md, раздел I-11",
    "claims": [
      {"id": "C1", "text": "версия water в пакете 6.0.0 против версии кода — I-11, в сообщении оба числа", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i11-mismatch", "detail.has_i11_water": true, "detail.msg_has_old": true, "detail.msg_has_code": true}, "min": 1}
      ]},
      {"id": "C2", "text": "старый пакет без climate в algo — нарушений нет вовсе", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i11-old-pack", "detail.empty": true}, "min": 1}
      ]},
      {"id": "C3", "text": "пустой algo — I-11", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i11-missing", "detail.has_i11": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0011": {
    "text": "I-14/I-15 (калибровка воды): расхождение water_share_osm и water_share_wc выше допуска обязано быть объяснено причиной (water_share_reason) — иначе I-14; при расхождении выше допуска уверенность high недопустима — I-14; причина при совпадении в допуске с уверенностью high — тоже I-14; доли вне [0,1] — I-15; сумма покрова WorldCover по кольцу больше 1 — I-15, при этом OSM-вода (другой источник) в сумму не складывается.",
    "source": "docs/calc/invariants.md I-14/I-15; validate._check_water_calibration docstring; README (допуск 1/3 п.п., правило выбора)",
    "claims": [
      {"id": "C1", "text": "расхождение 10 п.п. без причины и с confidence high — два нарушения I-14", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i14-no-reason", "detail.i14_count": 2}, "min": 1}
      ]},
      {"id": "C2", "text": "расхождение 10 п.п. с причиной tidal_flat и confidence low — нарушений I-14/I-15 нет", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i14-ok", "detail.i14_count": 0, "detail.i15_count": 0}, "min": 1}
      ]},
      {"id": "C3", "text": "совпадение в допуске, но причина записана при confidence high — I-14", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i14-high-with-reason", "detail.i14_count": 1}, "min": 1}
      ]},
      {"id": "C4", "text": "water_share 1.4 — I-15", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i15-share", "detail.i15_count_gte": 1}, "min": 1}
      ]},
      {"id": "C5", "text": "сумма покрова WorldCover (water_wc + built + tree + open = 1.05) больше 1 — I-15; OSM-вода 0.30 в сумму не входит, поэтому при water_wc 0.20 и сумме ряда 1.00 нарушения нет", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i15-sum-over", "detail.i15_count_gte": 1}, "min": 1},
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i15-sum-ok", "detail.i15_count_gte": 1}}
      ]}
    ]
  },
  "REQ-0012": {
    "text": "I-10 (D2): в пакете с заполненным quality.dem_kind каждое поле, посчитанное по рельефу (point, dragon_vein, four_spirits, exposure), обязано называть слой dem_layer; течение по рельефу у воды и водные врата с closure_index — тоже; без dem_kind (старый пакет) проверка не применяется.",
    "source": "docs/calc/invariants.md; validate._check_dem_layer docstring; README (dem_layer у каждого поля по рельефу)",
    "claims": [
      {"id": "C1", "text": "point и dragon_vein без dem_layer при dem_kind — два нарушения I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "d2-missing", "detail.i10_count": 2}, "min": 1}
      ]},
      {"id": "C2", "text": "после простановки dem_layer нарушений I-10 нет", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "d2-present", "detail.i10_count": 0}, "min": 1}
      ]},
      {"id": "C3", "text": "пакет без dem_kind не получает нарушений за отсутствие dem_layer", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "d2-no-kind", "detail.i10_count": 0}, "min": 1}
      ]},
      {"id": "C4", "text": "water с flow_dem_dir без dem_layer — I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "d2-water-flow", "detail.i10_count_gte": 1}, "min": 1}
      ]}
    ]
  },
  "REQ-0013": {
    "text": "П7: уверенность рельефа зависит от застроенности и вида слоя — DSM: built < 0.2 -> high, < 0.5 -> medium, иначе low; DTM: built 0 -> high, в плотной застройке — не выше medium; без данных покрова DSM считается открытым (high).",
    "source": "tests/test_dem_meta.py (П7, D3); README (без DTM — DSM с no_dtm и понижением уверенности)",
    "claims": [
      {"id": "C1", "text": "DSM: built 0.0 и 0.19 — high; 0.2 и 0.49 — medium; 0.5 и 0.82 — low", "expect": [
        {"match": {"event": "DEM.CONF", "detail.built": 0.0, "detail.conf": "high"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.19, "detail.conf": "high"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.2, "detail.conf": "medium"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.49, "detail.conf": "medium"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.5, "detail.conf": "low"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.82, "detail.conf": "low"}, "min": 1}
      ]},
      {"id": "C2", "text": "DTM: built 0.0 — high, built 0.82 — medium (не выше medium в городе)", "expect": [
        {"match": {"event": "DEM.CONF", "detail.layer": "dtm", "detail.built": 0.0, "detail.conf": "high"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.layer": "dtm", "detail.built": 0.82, "detail.conf": "medium"}, "min": 1}
      ]},
      {"id": "C3", "text": "DSM без данных покрова — high (считается открытым)", "expect": [
        {"match": {"event": "DEM.CONF", "detail.layer": "dsm_smoothed", "detail.built": null, "detail.conf": "high"}, "min": 1}
      ]}
    ]
  },
  "REQ-0014": {
    "text": "Паспорт слоя рельефа (D1): file_block для copernicus даёт kind dsm_smoothed, разрешение 30 м, вертикальную систему EGM2008; SRTM — тоже поверхность (kind dsm_smoothed), но в EGM96; явно переданный kind (будущий DTM) сохраняется как есть.",
    "source": "tests/test_dem_meta.py (D1, E-023); README (files.dem с kind, dem_layer)",
    "claims": [
      {"id": "C1", "text": "copernicus: kind dsm_smoothed, resolution 30, vertical_datum EGM2008", "expect": [
        {"match": {"event": "DEM.BLOCK", "detail.source": "copernicus", "detail.kind": "dsm_smoothed", "detail.res": 30.0, "detail.datum": "EGM2008"}, "min": 1}
      ]},
      {"id": "C2", "text": "srtm: kind dsm_smoothed, vertical_datum EGM96", "expect": [
        {"match": {"event": "DEM.BLOCK", "detail.source": "srtm", "detail.kind": "dsm_smoothed", "detail.datum": "EGM96"}, "min": 1}
      ]},
      {"id": "C3", "text": "gedtm30 с явным kind dtm: kind сохранён, разрешение 30", "expect": [
        {"match": {"event": "DEM.BLOCK", "detail.source": "gedtm30", "detail.kind": "dtm", "detail.res": 30.0}, "min": 1}
      ]}
    ]
  },
  "REQ-0015": {
    "text": "Калибровка (W3, W4): причины расхождения OSM и снимка — закрытый список {axis_line, bridge, dock_lock, tidal_flat, stale_osm, shadow, sea_in_ring}; тень объясняет только малый разрыв в плотной застройке (built_share >= ~0.5 и разрыв в единицы процентов); приливная плосость — когда OSM шире на приливной воде; река осевой линией (OSM площади не видит, длина линии есть) — axis_line с низкой уверенностью; выбор значения: OSM — основа, снимок подменяет её только когда OSM слеп (stale_osm, axis_line).",
    "source": "tests/test_calibrate.py; README (доля воды, калибровка по клиньям)",
    "claims": [
      {"id": "C1", "text": "разрыв 1.5 п.п. в допуске — причины нет, уверенность high", "expect": [
        {"match": {"event": "CAL.REASON", "detail.osm": 0.2, "detail.wc": 0.215, "detail.reason_exists": false}, "min": 1},
        {"match": {"event": "CAL.CONF", "detail.osm": 0.2, "detail.wc": 0.215, "detail.conf": "high"}, "min": 1}
      ]},
      {"id": "C2", "text": "разрыв 7 п.п. при built 0.8 — shadow; тот же разрыв при built 0.1 — stale_osm; разрыв 15.2 п.п. в городе — не тень (stale_osm)", "expect": [
        {"match": {"event": "CAL.REASON", "detail.osm": 0.02, "detail.wc": 0.09, "detail.built": 0.8, "detail.reason": "shadow"}, "min": 1},
        {"match": {"event": "CAL.REASON", "detail.osm": 0.02, "detail.wc": 0.09, "detail.built": 0.1, "detail.reason": "stale_osm"}, "min": 1},
        {"match": {"event": "CAL.REASON", "detail.osm": 0.042, "detail.wc": 0.194, "detail.built": 0.8, "detail.reason": "stale_osm"}, "min": 1}
      ]},
      {"id": "C3", "text": "OSM шире на приливной воде — tidal_flat; без прилива — stale_osm", "expect": [
        {"match": {"event": "CAL.REASON", "detail.osm": 0.49, "detail.wc": 0.39, "detail.tidal": true, "detail.reason": "tidal_flat"}, "min": 1},
        {"match": {"event": "CAL.REASON", "detail.osm": 0.49, "detail.wc": 0.39, "detail.tidal": false, "detail.reason": "stale_osm"}, "min": 1}
      ]},
      {"id": "C4", "text": "ось без площади: reason axis_line, уверенность low", "expect": [
        {"match": {"event": "CAL.REASON", "detail.osm": 0.0, "detail.wc": 0.35, "detail.linear_km": 1.2, "detail.reason": "axis_line"}, "min": 1},
        {"match": {"event": "CAL.CONF", "detail.osm": 0.0, "detail.wc": 0.35, "detail.conf": "low"}, "min": 1}
      ]},
      {"id": "C5", "text": "выбор значения: при tidal_flat и shadow остаётся OSM; при stale_osm, где OSM почти слеп (0.004 и 0.042 против 0.194), берётся снимок; где OSM видит сопоставимо (0.10 против 0.20) — остаётся OSM", "expect": [
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.49, "detail.reason": "tidal_flat", "detail.chosen": 0.49}, "min": 1},
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.02, "detail.reason": "shadow", "detail.chosen": 0.02}, "min": 1},
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.004, "detail.reason": "stale_osm", "detail.chosen": 0.12}, "min": 1},
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.042, "detail.reason": "stale_osm", "detail.chosen": 0.194}, "min": 1},
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.1, "detail.reason": "stale_osm", "detail.chosen": 0.1}, "min": 1}
      ]},
      {"id": "C6", "text": "список причин закрыт: ровно семь кодов, explain(bridge) = «мост», explain(None) = None", "expect": [
        {"match": {"event": "CAL.REASONS", "detail.n": 7, "detail.has_bridge": true, "detail.has_sea_in_ring": true, "detail.explain_bridge": "мост", "detail.explain_none_exists": false}, "min": 1}
      ]}
    ]
  },
  "REQ-0016": {
    "text": "apply_to_pack записывает результат проверки в quality: valid = (нарушений нет), violations — список; предупреждения I-07b добавляются в quality.warnings без дублирования.",
    "source": "validate.apply_to_pack docstring; README (geosite validate — quality.violations, quality.valid: false)",
    "claims": [
      {"id": "C1", "text": "после apply_to_pack у испорченного пакета valid = false и violations непусты", "expect": [
        {"match": {"event": "V.APPLY", "detail.scenario": "apply-bad", "detail.valid": false, "detail.violations_gte": 1}, "min": 1}
      ]},
      {"id": "C2", "text": "повторный apply_to_pack не дублирует предупреждение I-07b", "expect": [
        {"match": {"event": "V.APPLY", "detail.scenario": "apply-twice", "detail.warn_count": 1}, "min": 1}
      ]}
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

from geosite import validate as V

_ALL = ["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005", "REQ-0006",
        "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010", "REQ-0011", "REQ-0012",
        "REQ-0013", "REQ-0014", "REQ-0015", "REQ-0016"]


def _scenario(args):
    pack = args.get("pack") or {}
    notes = ((pack.get("quality") or {}).get("notes")) or []
    return notes[0] if notes else None


def prove_validate(args, result):
    pack = args.get("pack") or {}
    codes = [v.get("code") for v in result]
    detail = {
        "scenario": _scenario(args),
        "has_i01": "I-01" in codes,
        "has_i02": "I-02" in codes,
        "has_i03": "I-03" in codes,
        "has_i04": "I-04" in codes,
        "has_i05": "I-05" in codes,
        "has_i06": "I-06" in codes,
        "has_i07": "I-07" in codes,
        "has_i08": "I-08" in codes,
        "has_i09": "I-09" in codes,
        "has_i10": "I-10" in codes,
        "has_i11": "I-11" in codes,
        "has_i12": "I-12" in codes,
        "i10_count": sum(1 for c in codes if c == "I-10"),
        "i14_count": sum(1 for c in codes if c == "I-14"),
        "i15_count": sum(1 for c in codes if c == "I-15"),
        "i15_count_gte": sum(1 for c in codes if c == "I-15"),
        "empty": len(result) == 0,
    }
    # REQ-0010 C1: в сообщении о несовпадении версий должны быть оба числа
    for v in result:
        if v.get("code") == "I-11" and v.get("path") == "algo.water":
            msg = str(v.get("message", ""))
            detail["has_i11_water"] = True
            detail["msg_has_old"] = "6.0.0" in msg
            detail["msg_has_code"] = V.CODE_VERSIONS.get("water") is not None and str(V.CODE_VERSIONS["water"]) in msg
    emit("V.VALIDATE", req=_ALL, detail=detail)


def prove_warnings(args, result):
    strings = [str(s) for s in (result or [])]
    detail = {
        "scenario": _scenario(args),
        "n": len(strings),
        "empty": len(strings) == 0,
        "has_short": any("короткий кусок" in s for s in strings),
        "has_tangent": any("касательная" in s for s in strings),
        "has_loop": any("петля" in s for s in strings),
        "has_outside": any("вне круга выборки" in s for s in strings),
    }
    emit("V.WARN", req=_ALL, detail=detail)


def prove_apply(args, result):
    pack = args.get("pack") or {}
    quality = pack.get("quality") or {}
    warns = quality.get("warnings") or []
    detail = {
        "scenario": _scenario(args),
        "valid": quality.get("valid"),
        "violations_gte": len(quality.get("violations") or []),
        "warn_count": sum(1 for w in warns if "I-07b" in str(w)),
    }
    emit("V.APPLY", req=_ALL, detail=detail)


def prove_conf(args, result):
    args_d = dict(args)
    detail = {
        "layer": args_d.get("layer") or args_d.get("kind"),
        "built": args_d.get("built_share", args_d.get("built")),
        "conf": result,
    }
    emit("DEM.CONF", req=_ALL, detail=detail)


def prove_block(args, result):
    r = result or {}
    detail = {
        "source": args.get("source"),
        "kind": r.get("kind"),
        "res": r.get("resolution_m"),
        "datum": r.get("vertical_datum"),
    }
    emit("DEM.BLOCK", req=_ALL, detail=detail)


def prove_reason(args, result):
    detail = {
        "osm": args.get("osm_share"),
        "wc": args.get("wc_share"),
        "built": args.get("built_share"),
        "tidal": args.get("tidal"),
        "linear_km": args.get("linear_km"),
        "reason": result,
        "reason_exists": result is not None,
    }
    emit("CAL.REASON", req=_ALL, detail=detail)


def prove_conf_cal(args, result):
    detail = {
        "osm": args.get("osm_share"),
        "wc": args.get("wc_share"),
        "conf": result,
    }
    emit("CAL.CONF", req=_ALL, detail=detail)


def prove_choose(args, result):
    detail = {
        "osm": args.get("osm_share"),
        "wc": args.get("wc_share"),
        "reason": args.get("reason"),
        "chosen": result,
    }
    emit("CAL.CHOOSE", req=_ALL, detail=detail)


def prove_reasons(args, result):
    reasons = set(result or ())
    detail = {
        "n": len(reasons),
        "has_bridge": "bridge" in reasons,
        "has_sea_in_ring": "sea_in_ring" in reasons,
    }
    emit("CAL.REASONS", req=_ALL, detail=detail)


def prove_explain(args, result):
    code = args.get("code")
    detail = {"code": code, "text": result, "explain_none_exists": result is not None}
    if code == "bridge":
        detail["explain_bridge"] = result
    emit("CAL.EXPLAIN", req=_ALL, detail=detail)


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.validate:apply_to_pack": prove_apply,
    "geosite.dem:relief_confidence": prove_conf,
    "geosite.dem:file_block": prove_block,
    "geosite.calibrate:reason_for": prove_reason,
    "geosite.calibrate:confidence_for": prove_conf_cal,
    "geosite.calibrate:choose": prove_choose,
    "geosite.calibrate:reasons": prove_reasons,
    "geosite.calibrate:explain": prove_explain,
}
>>>

<<<FILE test_scenario.py
"""Сценарии для проверки требований к validate/calibrate/dem.

Каждый тест только вызывает код; ожидания сформулированы в claims.json и
проверяются по логу, который пишут provers.py. Сценарий помечается строкой в
quality.notes — провкер читает её, чтобы различить вызовы.
"""

from __future__ import annotations

import copy

from geosite import calibrate, dem, validate as V


def base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "left_vs_right": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer", "crossings_2km": 2,
                   "crossing_angle_deg": 90.0, "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1, "flow_confidence": "high",
                   "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": dict(V.CODE_VERSIONS),
        "attribution": [],
    }


def _pack(scenario: str) -> dict:
    pack = base_pack()
    pack["quality"]["notes"] = [scenario]
    return pack


# --- REQ-0001 / REQ-0002: I-07a / I-07b ---

def test_i07_long_same_mountain():
    pack = _pack("i07a-long")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 800.0
    w["crossing_angle_deg"] = 90.0
    V.validate(pack)
    V.warnings(pack)


def test_i07_long_different_mountains():
    pack = _pack("i07a-different")
    w = pack["water"][0]
    w["visible"] = True
    w["length_2km_m"] = 800.0
    w["crossing_angle_deg"] = 90.0
    V.validate(pack)


def test_i07_short_course():
    pack = _pack("i07b-short")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 120.0
    w["crossing_angle_deg"] = 90.0
    w["same_mountain_reason"] = "короткий кусок"
    V.validate(pack)
    V.warnings(pack)


def test_i07_tangent():
    pack = _pack("i07b-tangent")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["crossing_angle_deg"] = 4.0
    w["same_mountain_reason"] = "касательная"
    V.validate(pack)
    V.warnings(pack)


def test_i07_loop_reason():
    pack = _pack("i07-loop")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["crossing_angle_deg"] = 90.0
    w["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "turn_deg": 200.0, "area_k": 0.1}
    w["same_mountain_reason"] = "петля"
    V.validate(pack)
    V.warnings(pack)


def test_i07_hidden_water():
    pack = _pack("i07-hidden")
    w = pack["water"][0]
    w["visible"] = False
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 800.0
    w["crossing_angle_deg"] = 90.0
    V.validate(pack)
    V.warnings(pack)


def test_i07_area_geom():
    pack = _pack("i07-area")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["geom"] = "area"
    V.validate(pack)
    V.warnings(pack)


def test_i07_far_water():
    pack = _pack("i07-far")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 900.0
    w["nearest_m"] = 5000.0
    V.validate(pack)
    V.warnings(pack)


def test_i07_outside_ring():
    pack = _pack("i07-outside-ring")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 0.0
    w["crossing_angle_deg"] = 90.0
    w["same_mountain_reason"] = "вне круга выборки"
    V.validate(pack)
    V.warnings(pack)


# --- REQ-0003: I-05 ---

def test_i05_no_ratio():
    pack = _pack("i05-no-ratio")
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0}
    V.validate(pack)


def test_i05_low_ratio():
    pack = _pack("i05-low-ratio")
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5}
    V.validate(pack)


def test_i05_turn_and_area_fail():
    pack = _pack("i05-turn-area")
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 6700.0, "ratio": 6.7,
                                "turn_deg": 170.0, "area_k": 0.01}
    V.validate(pack)


def test_i05_ok():
    pack = _pack("i05-ok")
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 200.0, "area_k": 0.1}
    V.validate(pack)


# --- REQ-0004: I-04 / I-12 ---

def test_i04_both_sides_capped():
    pack = _pack("i04-capped")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "closure_confidence": "medium",
                                       "width_capped": True, "capped_sides": 2, "width_m": 4000.0}
    V.validate(pack)


def test_i04_one_side_capped():
    pack = _pack("i04-one-side")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "closure_confidence": "medium",
                                       "width_capped": True, "capped_sides": 1, "width_m": 4000.0}
    V.validate(pack)


def test_i12_zero_with_cap():
    pack = _pack("i12-zero")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "closure_confidence": "medium",
                                       "width_capped": True, "capped_sides": 1, "width_m": 4850.0}
    V.validate(pack)


# --- REQ-0005: I-01 / I-02 / I-03 ---

def test_i01_bad_mountain():
    pack = _pack("i01-bad-mountain")
    pack["sectors"][0]["mountain"] = "XX"
    V.validate(pack)


def test_i01_azimuth():
    pack = _pack("i01-azimuth")
    pack["sectors"][0]["to_deg"] = 400.0
    V.validate(pack)


def test_i02_negative():
    pack = _pack("i02-neg")
    pack["water"][0]["nearest_m"] = -5.0
    V.validate(pack)


def test_i02_beyond_radius():
    pack = _pack("i02-far")
    pack["water"][0]["nearest_m"] = 50_000.0
    V.validate(pack)


def test_i03_hill_share():
    pack = _pack("i03-share")
    pack["sectors"][0]["rings"][0]["hill_share"] = 1.4
    V.validate(pack)


def test_i03_continuity():
    pack = _pack("i03-continuity")
    pack["four_spirits"]["back"]["continuity"] = 1.4
    V.validate(pack)


# --- REQ-0006: I-06 ---

def test_i06_duplicate():
    pack = _pack("i06-dup")
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"},
    ]
    V.validate(pack)


def test_i06_distinct():
    pack = _pack("i06-distinct")
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 900.0, "mountain": "卯"},
    ]
    V.validate(pack)


# --- REQ-0007: I-09 ---

def test_i09_out_of_range():
    pack = _pack("i09-range")
    pack["site"]["elev_m"] = 12_000.0
    V.validate(pack)


def test_i09_dem_mismatch():
    pack = _pack("i09-dem")
    V.validate(pack, dem_point=35.0)


def test_i09_dem_match():
    pack = _pack("i09-dem-ok")
    V.validate(pack, dem_point=30.5)


# --- REQ-0008: I-08 / I-10 (flow) ---

def test_i08_flow_without_rule():
    pack = _pack("i08-flow")
    pack["water"][0]["flow_rule"] = None
    V.validate(pack)


def test_i10_low_flow_no_warning():
    pack = _pack("i10-low-flow")
    pack["water"][0]["flow_confidence"] = "low"
    V.validate(pack)


def test_i10_low_flow_with_warning():
    pack = _pack("i10-low-flow-warn")
    pack["water"][0]["flow_confidence"] = "low"
    pack["quality"]["warnings"] = ["water.flow: low — плоский профиль"]
    V.validate(pack)


# --- REQ-0009: I-10 (confidence pairs) ---

def test_i10_pair_closure_missing():
    pack = _pack("i10-pair-closure")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01, "width_m": 100.0}
    V.validate(pack)


def test_i10_pair_closure_present():
    pack = _pack("i10-pair-closure-ok")
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01,
                                       "closure_confidence": "low", "width_m": 100.0}
    V.validate(pack)


def test_i10_pair_flow_missing():
    pack = _pack("i10-pair-flow")
    del pack["water"][0]["flow_confidence"]
    V.validate(pack)


# --- REQ-0010: I-11 ---

def test_i11_version_mismatch():
    pack = _pack("i11-mismatch")
    pack["algo"]["water"] = "6.0.0"
    V.validate(pack)


def test_i11_old_pack_without_climate():
    pack = _pack("i11-old-pack")
    pack["algo"].pop("climate", None)
    V.validate(pack)


def test_i11_missing_algo():
    pack = _pack("i11-missing")
    pack["algo"] = {}
    V.validate(pack)


# --- REQ-0011: I-14 / I-15 ---

def _sector_pack(scenario: str, sector: dict, cover: dict | None = None) -> dict:
    pack = _pack(scenario)
    pack["sectors"][0].update(sector)
    if cover is not None:
        pack["land_cover"] = cover
    return pack


def test_i14_no_reason_above_tolerance():
    pack = _sector_pack("i14-no-reason",
                        {"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                         "water_share_confidence": "high", "water_share_reason": None})
    V.validate(pack)


def test_i14_ok_with_reason():
    pack = _sector_pack("i14-ok",
                        {"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                         "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    V.validate(pack)


def test_i14_high_confidence_with_reason():
    pack = _sector_pack("i14-high-with-reason",
                        {"water_share": 0.2, "water_share_osm": 0.2, "water_share_wc": 0.2,
                         "water_share_confidence": "high", "water_share_reason": "shadow"})
    V.validate(pack)


def test_i15_share_out_of_range():
    pack = _sector_pack("i15-share",
                        {"water_share": 1.4, "water_share_osm": 1.4, "water_share_wc": 1.2,
                         "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    V.validate(pack)


def test_i15_cover_sum_over_one():
    pack = _sector_pack("i15-sum-over", {},
                        {"water": 0.30, "water_wc": 0.20, "built": 0.70, "tree": 0.10, "open": 0.05})
    V.validate(pack)


def test_i15_cover_sum_ok():
    pack = _sector_pack("i15-sum-ok", {},
                        {"water": 0.30, "water_wc": 0.28, "built": 0.60, "tree": 0.10, "open": 0.02})
    V.validate(pack)


# --- REQ-0012: I-10 (dem_layer, D2) ---

def _quality_pack(scenario: str, **quality) -> dict:
    pack = _pack(scenario)
    pack["quality"].update(quality)
    return pack


def test_d2_missing_dem_layer():
    pack = _quality_pack("d2-missing", dem_kind="dsm_smoothed", dem_confidence="high")
    pack["point"] = {"slope_deg": 1.0}
    pack["dragon_vein"] = {"length_km": 1.0}
    V.validate(pack)


def test_d2_present_dem_layer():
    pack = _quality_pack("d2-present", dem_kind="dsm_smoothed", dem_confidence="high")
    pack["point"] = {"slope_deg": 1.0, "dem_layer": "dsm_smoothed"}
    pack["dragon_vein"] = {"length_km": 1.0, "dem_layer": "dsm_smoothed"}
    V.validate(pack)


def test_d2_no_dem_kind():
    pack = _quality_pack("d2-no-kind")
    pack["point"] = {"slope_deg": 1.0}
    V.validate(pack)


def test_d2_water_flow_without_layer():
    pack = _quality_pack("d2-water-flow", dem_kind="dsm_smoothed", dem_confidence="high")
    pack["water"][0]["flow_dem_dir"] = 135.0
    V.validate(pack)


# --- REQ-0013: П7 ---

def test_p7_dsm_confidence():
    for built in (0.0, 0.19, 0.2, 0.49, 0.5, 0.82):
        dem.relief_confidence("dsm_smoothed", built)


def test_p7_dtm_confidence():
    dem.relief_confidence("dtm", 0.0)
    dem.relief_confidence("dtm", 0.82)


def test_p7_no_land_cover():
    dem.relief_confidence("dsm_smoothed", None)


# --- REQ-0014: D1 ---

def test_file_blocks():
    dem.file_block("copernicus")
    dem.file_block("srtm")
    dem.file_block("gedtm30", kind="dtm", resolution_m=30.0)


# --- REQ-0015: калибровка ---

def test_calibrate_reasons():
    calibrate.reason_for(0.20, 0.215)
    calibrate.reason_for(0.02, 0.09, built_share=0.8)
    calibrate.reason_for(0.02, 0.09, built_share=0.1)
    calibrate.reason_for(0.042, 0.194, built_share=0.8)
    calibrate.reason_for(0.49, 0.39, tidal=True)
    calibrate.reason_for(0.49, 0.39, tidal=False)
    calibrate.reason_for(0.0, 0.35, linear_km=1.2)
    calibrate.reason_for(0.001, 0.2, linear_km=0.0)


def test_calibrate_confidence():
    calibrate.confidence_for(0.20, 0.215, ring_diff=0.002, reason=None)
    calibrate.confidence_for(0.0, 0.35, ring_diff=0.1, reason="axis_line")


def test_calibrate_choose():
    calibrate.choose(0.49, 0.39, reason="tidal_flat")
    calibrate.choose(0.02, 0.09, reason="shadow")
    calibrate.choose(0.004, 0.12, reason="stale_osm")
    calibrate.choose(0.042, 0.194, reason="stale_osm")
    calibrate.choose(0.10, 0.20, reason="stale_osm")


def test_calibrate_reason_list():
    calibrate.reasons()
    calibrate.explain("bridge")
    calibrate.explain(None)


# --- REQ-0016: apply_to_pack ---

def test_apply_marks_invalid():
    pack = _pack("apply-bad")
    pack["water"][0]["nearest_m"] = -1.0
    violations = V.validate(pack)
    V.apply_to_pack(pack, violations)


def test_apply_does_not_duplicate_warnings():
    pack = _pack("apply-twice")
    w = pack["water"][0]
    w["visible"] = True
    w["out_mountain"] = w["in_mountain"]
    w["length_2km_m"] = 120.0
    w["crossing_angle_deg"] = 90.0
    w["same_mountain_reason"] = "короткий кусок"
    violations = V.validate(pack)
    V.apply_to_pack(pack, violations)
    V.apply_to_pack(pack, violations)
>>>

<<<FILE bugs.json
{}
>>>

Небольшая правка: в claims.json REQ-0002 C7 третья запись противоречит второй (одна требует наличия, другая отсутствия того же совпадения). Корректный вариант C7 — предупреждения пусты, а причина при этом записана в объекте; факт «причина записана» проверяется по аргументам, а не по логу warnings, поэтому условие с `has_outside: true` из C7 нужно убрать. Исправленный файл:

<<<FILE claims.json
{
  "REQ-0001": {
    "text": "I-07a (E-020): видимое проходящее русло (geom=line, не скрытое, без петли) ближе 3 км с длиной в круге 2 км >= 500 м и углом вход/выход >= 30 градусов, у которого in_mountain == out_mountain, даёт нарушение I-07.",
    "source": "docs/calc/invariants.md, раздел I-07a",
    "claims": [
      {"id": "C1", "text": "длинное видимое русло с одинаковыми горами входа и выхода — нарушение I-07", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i07a-long", "detail.has_i07": true}, "min": 1}
      ]},
      {"id": "C2", "text": "у того же русла без совпадения гор нарушения I-07 нет", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07a-different", "detail.has_i07": true}}
      ]}
    ]
  },
  "REQ-0002": {
    "text": "I-07b (E-020): короткий кусок (<500 м), касательная (угол < 30 градусов) и петля — не нарушение, а предупреждение с причиной (same_mountain_reason превращается в строку quality.warnings); совпадение гор у них не даёт I-07.",
    "source": "docs/calc/invariants.md, раздел I-07b; validate.warnings docstring",
    "claims": [
      {"id": "C1", "text": "короткий кусок с причиной «короткий кусок» — без I-07, предупреждение присутствует", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07b-short", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07b-short", "detail.has_short": true}, "min": 1}
      ]},
      {"id": "C2", "text": "касательная с причиной «касательная» — без I-07, предупреждение присутствует", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07b-tangent", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07b-tangent", "detail.has_tangent": true}, "min": 1}
      ]},
      {"id": "C3", "text": "петля с причиной «петля» — без I-07, предупреждение присутствует", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-loop", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-loop", "detail.has_loop": true}, "min": 1}
      ]},
      {"id": "C4", "text": "скрытая вода (visible: false) вне проверки I-07 — ни нарушения, ни предупреждения", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-hidden", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-hidden", "detail.empty": true}, "min": 1}
      ]},
      {"id": "C5", "text": "контур водоёма (geom: area) вне проверки I-07 — ни нарушения, ни предупреждения", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-area", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-area", "detail.empty": true}, "min": 1}
      ]},
      {"id": "C6", "text": "вода дальше 3 км вне проверки I-07 и вне предупреждений", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-far", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-far", "detail.empty": true}, "min": 1}
      ]},
      {"id": "C7", "text": "причина «вне круга выборки» пишется в объекте, но в quality.warnings не попадает (граница замера, а не исключение): предупреждения по этому сценарию пусты", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i07-outside-ring", "detail.has_i07": true}},
        {"match": {"event": "V.WARN", "detail.scenario": "i07-outside-ring", "detail.empty": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0003": {
    "text": "I-05: петля обязана иметь отношение (ratio) и порог: без ratio — нарушение; ratio < 3 — нарушение; поворот русла < 180 градусов вместе с площадью < 0.05*gap^2 — нарушение даже при большом ratio; корректная петля (ratio >= 3, поворот >= 180, площадь >= 0.05*gap^2) — нарушения нет.",
    "source": "docs/calc/invariants.md I-05; README.md (критерий петли: ratio >= 3 вместе с поворотом >= 180 и площадью >= 0.05*gap^2)",
    "claims": [
      {"id": "C1", "text": "петля без ratio — нарушение I-05", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i05-no-ratio", "detail.has_i05": true}, "min": 1}
      ]},
      {"id": "C2", "text": "ratio 1.5 < 3 — нарушение I-05", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i05-low-ratio", "detail.has_i05": true}, "min": 1}
      ]},
      {"id": "C3", "text": "поворот 170 градусов и площадь 0.01*gap^2 при ratio 6.7 — нарушение I-05", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i05-turn-area", "detail.has_i05": true}, "min": 1}
      ]},
      {"id": "C4", "text": "корректная петля (ratio 6.7, поворот 200, площадь 0.1*gap^2) — без I-05", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i05-ok", "detail.has_i05": true}}
      ]}
    ]
  },
  "REQ-0004": {
    "text": "I-04/I-12: при width_capped = true и обеих сторонах, упёршихся в предел (capped_sides >= 2), closure_index не может быть задан (I-04); при флаге предела поля closure_index/width_m/left_hill_m/right_hill_m не могут быть нулём (I-12).",
    "source": "docs/calc/invariants.md, коды I-04 и I-12; README (width_capped и null с причиной flat_valley)",
    "claims": [
      {"id": "C1", "text": "closure_index задан при двух упёртых сторонах — I-04", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i04-capped", "detail.has_i04": true}, "min": 1}
      ]},
      {"id": "C2", "text": "closure_index = 0 при флаге предела — I-12", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i12-zero", "detail.has_i12": true}, "min": 1}
      ]},
      {"id": "C3", "text": "closure_index задан при одной упёртой стороне (capped_sides = 1) — нарушения I-04 нет", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i04-one-side", "detail.has_i04": true}}
      ]}
    ]
  },
  "REQ-0005": {
    "text": "I-01/I-02/I-03: имя горы должно быть из набора 24 гор, азимуты — в [0,360); расстояния неотрицательны и не дальше радиуса выборки; доли (hill_share, water_share, continuity, closure_index) — в [0,1].",
    "source": "docs/calc/invariants.md I-01…I-03; README (24 горы, кольца)",
    "claims": [
      {"id": "C1", "text": "недопустимое имя горы — I-01", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i01-bad-mountain", "detail.has_i01": true}, "min": 1}
      ]},
      {"id": "C2", "text": "азимут 400 — I-01", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i01-azimuth", "detail.has_i01": true}, "min": 1}
      ]},
      {"id": "C3", "text": "отрицательное nearest_m — I-02", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i02-neg", "detail.has_i02": true}, "min": 1}
      ]},
      {"id": "C4", "text": "nearest_m дальше радиуса выборки (50 км при радиусе 20 км) — I-02", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i02-far", "detail.has_i02": true}, "min": 1}
      ]},
      {"id": "C5", "text": "hill_share 1.4 — I-03", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i03-share", "detail.has_i03": true}, "min": 1}
      ]},
      {"id": "C6", "text": "continuity 1.4 у духа — I-03", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i03-continuity", "detail.has_i03": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0006": {
    "text": "I-06: слияния одной пары водотоков не дублируются — два слияния с одним «with» ближе 50 м друг к другу дают I-06; разнесённые дальше 50 м — не дают.",
    "source": "docs/calc/invariants.md I-06; README (у реки одна запись, слияния собираются по всем кускам)",
    "claims": [
      {"id": "C1", "text": "дубль слияния (500 и 510 м) — I-06", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i06-dup", "detail.has_i06": true}, "min": 1}
      ]},
      {"id": "C2", "text": "два разных слияния (500 и 900 м) — без I-06", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i06-distinct", "detail.has_i06": true}}
      ]}
    ]
  },
  "REQ-0007": {
    "text": "I-09: высоты вне диапазона [-430, 8850] м — нарушение; высота точки обязана совпадать с DEM в пределах 1 м, когда точка DEM передана.",
    "source": "docs/calc/invariants.md I-09",
    "claims": [
      {"id": "C1", "text": "elev_m 12000 — I-09", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i09-range", "detail.has_i09": true}, "min": 1}
      ]},
      {"id": "C2", "text": "elev_m 30 против dem_point 35 — I-09", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i09-dem", "detail.has_i09": true}, "min": 1}
      ]},
      {"id": "C3", "text": "elev_m 30 против dem_point 30.5 — нарушения I-09 нет", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i09-dem-ok", "detail.has_i09": true}}
      ]}
    ]
  },
  "REQ-0008": {
    "text": "I-08: если выбрано направление течения (flow_chosen), в пакете обязано быть правило выбора flow_rule; I-10: flow_confidence = low обязано звучать в quality.warnings (упоминание water.flow или flow_conflict).",
    "source": "docs/calc/invariants.md I-08, I-10; README (flow_chosen, flow_rule, flow_confidence)",
    "claims": [
      {"id": "C1", "text": "flow_chosen без flow_rule — I-08", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i08-flow", "detail.has_i08": true}, "min": 1}
      ]},
      {"id": "C2", "text": "flow_confidence low без предупреждения — I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i10-low-flow", "detail.has_i10": true}, "min": 1}
      ]},
      {"id": "C3", "text": "flow_confidence low с предупреждением water.flow — без I-10", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i10-low-flow-warn", "detail.has_i10": true}}
      ]}
    ]
  },
  "REQ-0009": {
    "text": "I-10 (R1): эвристическое поле обязано нести парную уверенность — flow_chosen требует flow_confidence, water_mouth.closure_index и water_mouth.enclosure требуют water_mouth.closure_confidence; отсутствие пары — нарушение.",
    "source": "docs/calc/invariants.md, таблица CONFIDENCE_PAIRS",
    "claims": [
      {"id": "C1", "text": "closure_index без closure_confidence — I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i10-pair-closure", "detail.has_i10": true}, "min": 1}
      ]},
      {"id": "C2", "text": "closure_index с closure_confidence — без I-10", "expect": [
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i10-pair-closure-ok", "detail.has_i10": true}}
      ]},
      {"id": "C3", "text": "flow_chosen без flow_confidence — I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i10-pair-flow", "detail.has_i10": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0010": {
    "text": "I-11: версии алгоритмов в пакете сверяются с версиями кода; расхождение — нарушение с обоими числами; модуль, которого в пакете нет вовсе (старый пакет до 1.7.0), нарушением не считается; пустой блок algo — нарушение.",
    "source": "docs/calc/invariants.md, раздел I-11",
    "claims": [
      {"id": "C1", "text": "версия water в пакете 6.0.0 против версии кода — I-11, в сообщении оба числа", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i11-mismatch", "detail.has_i11_water": true, "detail.msg_has_old": true, "detail.msg_has_code": true}, "min": 1}
      ]},
      {"id": "C2", "text": "старый пакет без climate в algo — нарушений нет вовсе", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i11-old-pack", "detail.empty": true}, "min": 1}
      ]},
      {"id": "C3", "text": "пустой algo — I-11", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i11-missing", "detail.has_i11": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0011": {
    "text": "I-14/I-15 (калибровка воды): расхождение water_share_osm и water_share_wc выше допуска обязано быть объяснено причиной (water_share_reason) — иначе I-14; при расхождении выше допуска уверенность high недопустима — I-14; причина при совпадении в допуске с уверенностью high — тоже I-14; доли вне [0,1] — I-15; сумма покрова WorldCover по кольцу больше 1 — I-15, при этом OSM-вода (другой источник) в сумму не складывается.",
    "source": "docs/calc/invariants.md I-14/I-15; validate._check_water_calibration docstring; README (допуск 1/3 п.п., правило выбора)",
    "claims": [
      {"id": "C1", "text": "расхождение 10 п.п. без причины и с confidence high — два нарушения I-14", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i14-no-reason", "detail.i14_count": 2}, "min": 1}
      ]},
      {"id": "C2", "text": "расхождение 10 п.п. с причиной tidal_flat и confidence low — нарушений I-14/I-15 нет", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i14-ok", "detail.i14_count": 0, "detail.i15_count": 0}, "min": 1}
      ]},
      {"id": "C3", "text": "совпадение в допуске, но причина записана при confidence high — I-14", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i14-high-with-reason", "detail.i14_count": 1}, "min": 1}
      ]},
      {"id": "C4", "text": "water_share 1.4 — I-15", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i15-share", "detail.i15_count_gte": 1}, "min": 1}
      ]},
      {"id": "C5", "text": "сумма покрова WorldCover (water_wc + built + tree + open = 1.05) больше 1 — I-15; OSM-вода 0.30 в сумму не входит, поэтому при water_wc 0.28 и сумме ряда 1.00 нарушения нет", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "i15-sum-over", "detail.i15_count_gte": 1}, "min": 1},
        {"none": {"event": "V.VALIDATE", "detail.scenario": "i15-sum-ok", "detail.i15_count_gte": 1}}
      ]}
    ]
  },
  "REQ-0012": {
    "text": "I-10 (D2): в пакете с заполненным quality.dem_kind каждое поле, посчитанное по рельефу (point, dragon_vein, four_spirits, exposure), обязано называть слой dem_layer; течение по рельефу у воды и водные врата с closure_index — тоже; без dem_kind (старый пакет) проверка не применяется.",
    "source": "docs/calc/invariants.md; validate._check_dem_layer docstring; README (dem_layer у каждого поля по рельефу)",
    "claims": [
      {"id": "C1", "text": "point и dragon_vein без dem_layer при dem_kind — два нарушения I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "d2-missing", "detail.i10_count": 2}, "min": 1}
      ]},
      {"id": "C2", "text": "после простановки dem_layer нарушений I-10 нет", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "d2-present", "detail.i10_count": 0}, "min": 1}
      ]},
      {"id": "C3", "text": "пакет без dem_kind не получает нарушений за отсутствие dem_layer", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "d2-no-kind", "detail.i10_count": 0}, "min": 1}
      ]},
      {"id": "C4", "text": "water с flow_dem_dir без dem_layer — I-10", "expect": [
        {"match": {"event": "V.VALIDATE", "detail.scenario": "d2-water-flow", "detail.i10_count_gte": 1}, "min": 1}
      ]}
    ]
  },
  "REQ-0013": {
    "text": "П7: уверенность рельефа зависит от застроенности и вида слоя — DSM: built < 0.2 -> high, < 0.5 -> medium, иначе low; DTM: built 0 -> high, в плотной застройке — не выше medium; без данных покрова DSM считается открытым (high).",
    "source": "tests/test_dem_meta.py (П7, D3); README (без DTM — DSM с no_dtm и понижением уверенности)",
    "claims": [
      {"id": "C1", "text": "DSM: built 0.0 и 0.19 — high; 0.2 и 0.49 — medium; 0.5 и 0.82 — low", "expect": [
        {"match": {"event": "DEM.CONF", "detail.built": 0.0, "detail.conf": "high"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.19, "detail.conf": "high"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.2, "detail.conf": "medium"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.49, "detail.conf": "medium"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.5, "detail.conf": "low"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.built": 0.82, "detail.conf": "low"}, "min": 1}
      ]},
      {"id": "C2", "text": "DTM: built 0.0 — high, built 0.82 — medium (не выше medium в городе)", "expect": [
        {"match": {"event": "DEM.CONF", "detail.layer": "dtm", "detail.built": 0.0, "detail.conf": "high"}, "min": 1},
        {"match": {"event": "DEM.CONF", "detail.layer": "dtm", "detail.built": 0.82, "detail.conf": "medium"}, "min": 1}
      ]},
      {"id": "C3", "text": "DSM без данных покрова — high (считается открытым)", "expect": [
        {"match": {"event": "DEM.CONF", "detail.layer": "dsm_smoothed", "detail.built": null, "detail.conf": "high"}, "min": 1}
      ]}
    ]
  },
  "REQ-0014": {
    "text": "Паспорт слоя рельефа (D1): file_block для copernicus даёт kind dsm_smoothed, разрешение 30 м, вертикальную систему EGM2008; SRTM — тоже поверхность (kind dsm_smoothed), но в EGM96; явно переданный kind (будущий DTM) сохраняется как есть.",
    "source": "tests/test_dem_meta.py (D1, E-023); README (files.dem с kind, dem_layer)",
    "claims": [
      {"id": "C1", "text": "copernicus: kind dsm_smoothed, resolution 30, vertical_datum EGM2008", "expect": [
        {"match": {"event": "DEM.BLOCK", "detail.source": "copernicus", "detail.kind": "dsm_smoothed", "detail.res": 30.0, "detail.datum": "EGM2008"}, "min": 1}
      ]},
      {"id": "C2", "text": "srtm: kind dsm_smoothed, vertical_datum EGM96", "expect": [
        {"match": {"event": "DEM.BLOCK", "detail.source": "srtm", "detail.kind": "dsm_smoothed", "detail.datum": "EGM96"}, "min": 1}
      ]},
      {"id": "C3", "text": "gedtm30 с явным kind dtm: kind сохранён, разрешение 30", "expect": [
        {"match": {"event": "DEM.BLOCK", "detail.source": "gedtm30", "detail.kind": "dtm", "detail.res": 30.0}, "min": 1}
      ]}
    ]
  },
  "REQ-0015": {
    "text": "Калибровка (W3, W4): причины расхождения OSM и снимка — закрытый список {axis_line, bridge, dock_lock, tidal_flat, stale_osm, shadow, sea_in_ring}; тень объясняет только малый разрыв в плотной застройке; приливная плосость — когда OSM шире на приливной воде; река осевой линией (OSM площади не видит, длина линии есть) — axis_line с низкой уверенностью; выбор значения: OSM — основа, снимок подменяет её только когда OSM слеп (stale_osm, axis_line).",
    "source": "tests/test_calibrate.py; README (доля воды, калибровка по клиньям)",
    "claims": [
      {"id": "C1", "text": "разрыв 1.5 п.п. в допуске — причины нет, уверенность high", "expect": [
        {"match": {"event": "CAL.REASON", "detail.osm": 0.2, "detail.wc": 0.215, "detail.reason_exists": false}, "min": 1},
        {"match": {"event": "CAL.CONF", "detail.osm": 0.2, "detail.wc": 0.215, "detail.conf": "high"}, "min": 1}
      ]},
      {"id": "C2", "text": "разрыв 7 п.п. при built 0.8 — shadow; тот же разрыв при built 0.1 — stale_osm; разрыв 15.2 п.п. в городе — не тень (stale_osm)", "expect": [
        {"match": {"event": "CAL.REASON", "detail.osm": 0.02, "detail.wc": 0.09, "detail.built": 0.8, "detail.reason": "shadow"}, "min": 1},
        {"match": {"event": "CAL.REASON", "detail.osm": 0.02, "detail.wc": 0.09, "detail.built": 0.1, "detail.reason": "stale_osm"}, "min": 1},
        {"match": {"event": "CAL.REASON", "detail.osm": 0.042, "detail.wc": 0.194, "detail.built": 0.8, "detail.reason": "stale_osm"}, "min": 1}
      ]},
      {"id": "C3", "text": "OSM шире на приливной воде — tidal_flat; без прилива — stale_osm", "expect": [
        {"match": {"event": "CAL.REASON", "detail.osm": 0.49, "detail.wc": 0.39, "detail.tidal": true, "detail.reason": "tidal_flat"}, "min": 1},
        {"match": {"event": "CAL.REASON", "detail.osm": 0.49, "detail.wc": 0.39, "detail.tidal": false, "detail.reason": "stale_osm"}, "min": 1}
      ]},
      {"id": "C4", "text": "ось без площади: reason axis_line, уверенность low", "expect": [
        {"match": {"event": "CAL.REASON", "detail.osm": 0.0, "detail.wc": 0.35, "detail.linear_km": 1.2, "detail.reason": "axis_line"}, "min": 1},
        {"match": {"event": "CAL.CONF", "detail.osm": 0.0, "detail.wc": 0.35, "detail.conf": "low"}, "min": 1}
      ]},
      {"id": "C5", "text": "выбор значения: при tidal_flat и shadow остаётся OSM; при stale_osm, где OSM почти слеп (0.004 и 0.042 против 0.194), берётся снимок; где OSM видит сопоставимо (0.10 против 0.20) — остаётся OSM", "expect": [
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.49, "detail.reason": "tidal_flat", "detail.chosen": 0.49}, "min": 1},
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.02, "detail.reason": "shadow", "detail.chosen": 0.02}, "min": 1},
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.004, "detail.reason": "stale_osm", "detail.chosen": 0.12}, "min": 1},
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.042, "detail.reason": "stale_osm", "detail.chosen": 0.194}, "min": 1},
        {"match": {"event": "CAL.CHOOSE", "detail.osm": 0.1, "detail.reason": "stale_osm", "detail.chosen": 0.1}, "min": 1}
      ]},
      {"id": "C6", "text": "список причин закрыт: ровно семь кодов, explain(bridge) = «мост», explain(None) = None", "expect": [
        {"match": {"event": "CAL.REASONS", "detail.n": 7, "detail.has_bridge": true, "detail.has_sea_in_ring": true}, "min": 1},
        {"match": {"event": "CAL.EXPLAIN", "detail.code": "bridge", "detail.explain_bridge": "мост"}, "min": 1},
        {"match": {"event": "CAL.EXPLAIN", "detail.code": null, "detail.explain_none_exists": false}, "min": 1}
      ]}
    ]
  },
  "REQ-0016": {
    "text": "apply_to_pack записывает результат проверки в quality: valid = (нарушений нет), violations — список; предупреждения I-07b добавляются в quality.warnings без дублирования.",
    "source": "validate.apply_to_pack docstring; README (geosite validate — quality.violations, quality.valid: false)",
    "claims": [
      {"id": "C1", "text": "после apply_to_pack у испорченного пакета valid = false и violations непусты", "expect": [
        {"match": {"event": "V.APPLY", "detail.scenario": "apply-bad", "detail.valid": false, "detail.violations_gte": 1}, "min": 1}
      ]},
      {"id": "C2", "text": "повторный apply_to_pack не дублирует предупреждение I-07b", "expect": [
        {"match": {"event": "V.APPLY", "detail.scenario": "apply-twice", "detail.warn_count": 1}, "min": 1}
      ]}
    ]
  }
}
>>>
