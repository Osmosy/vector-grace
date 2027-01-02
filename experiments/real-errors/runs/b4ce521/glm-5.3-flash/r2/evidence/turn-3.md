<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 61819, "completion_tokens": 14304, "total_tokens": 76123, "prompt_tokens_details": {"cached_tokens": 50400}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01037685, "allowance": 0.01037685, "tokens": {"input": 11419, "output": 14304, "reasoning": 4096, "cache_read": 50400, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Инвариант I-05: петля признаётся петлёй только при выполнении всех трёх условий — ratio >= 3, поворот русла >= 180° и площадь кольца >= 0.05*gap^2. Нарушение любого из условий у объекта с loop=true должно давать код I-05.",
    "source": "README.md, раздел «Вода»: «петля — только при ratio ≥ 3 вместе с этими двумя условиями, иначе изгиб»; docs/calc/invariants.md, I-05",
    "claims": [
      {
        "id": "C1",
        "text": "Валидатор на пакете, где у воды loop с ratio=5.0 (порог пройден), но turn_deg=90 (< 180) и area_k=0.5 (>= 0.05), обязан выдать нарушение I-05: по документации петля требует ОБА условия (поворот и площадь), а не хотя бы одно.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0001", "detail.code": "I-05"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Инвариант I-11: у каждого модуля, чьи числа присутствуют в пакете, версия должна быть записана в algo; отсутствие версии модуля при наличии его данных в пакете — нарушение.",
    "source": "docs/calc/invariants.md, I-11: «у каждого модуля, чьи числа в пакете, версия записана»",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет с непустым блоком sun (числа модуля sun в пакете), но без algo.sun, обязан дать нарушение I-11 по пути algo.sun.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0002", "detail.code": "I-11", "detail.path": "algo.sun"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Инвариант I-07a: видимая линия русла ближе 3 км, не петля, с length_2km_m >= 500 и углом вход/выход >= 30°, у которой in_mountain == out_mountain, — нарушение I-07.",
    "source": "docs/calc/invariants.md, I-07a",
    "claims": [
      {
        "id": "C1",
        "text": "Эталонный случай из документации даёт нарушение I-07.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0003", "detail.code": "I-07"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Скрытая вода (visible: false) с теми же горами — нарушения I-07 быть не должно (исключение по документации).",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0003", "detail.code": "I-07", "detail.case": "hidden"}}
        ]
      },
      {
        "id": "C3",
        "text": "Контур водоёма (geom: area) с одинаковыми горами — нарушения I-07 быть не должно (E-018).",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0003", "detail.code": "I-07", "detail.case": "area"}}
        ]
      },
      {
        "id": "C4",
        "text": "Короткий кусок (length_2km_m = 120 < 500) с одинаковой горой — не нарушение I-07, а предупреждение I-07b с причиной «короткий кусок».",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0003", "detail.code": "I-07", "detail.case": "short"}},
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0003", "detail.kind": "warning", "detail.reason": "короткий кусок"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Инвариант I-12: при флаге предела замера (width_capped или capped_sides > 0) поля closure_index, width_m, left_hill_m, right_hill_m не должны быть нулём.",
    "source": "docs/calc/invariants.md, I-12 «ноль при флаге предела»",
    "claims": [
      {
        "id": "C1",
        "text": "water_mouth с width_capped=true, capped_sides=1 и width_m=4850, closure_index=0.0 обязан дать I-12.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0004", "detail.code": "I-12"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "water_mouth без флага предела (width_capped=false, capped_sides=0) и closure_index=0.0 не даёт I-12.",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0004", "detail.code": "I-12", "detail.case": "no-cap"}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Инвариант I-14: при расхождении water_share_osm и water_share_wc больше допуска обязана быть причина (water_share_reason); уверенность high при расхождении выше допуска — нарушение; при расхождении в допуске причина с уверенностью high — нарушение.",
    "source": "docs/calc/invariants.md, I-14; README «Калибровка … допуски 1/3 п.п.»",
    "claims": [
      {
        "id": "C1",
        "text": "Расхождение 10 п.п. без причины и с уверенностью high — два нарушения I-14 (нет причины и уверенность high).",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0005", "detail.code": "I-14", "detail.case": "no-reason"}, "min": 2}
        ]
      },
      {
        "id": "C2",
        "text": "Расхождение 10 п.п. с причиной tidal_flat и уверенностью low — нарушений I-14 нет.",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0005", "detail.code": "I-14", "detail.case": "ok"}}
        ]
      },
      {
        "id": "C3",
        "text": "Расхождение в допуске (0 п.п.) с причиной и уверенностью high — нарушение I-14 по confidence.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0005", "detail.code": "I-14", "detail.case": "high-with-reason"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Инвариант I-15: доли воды и покрова в [0,1]; сумма покрова по кольцу не больше 1. В сумму входят ряды WorldCover (water_wc, built, tree, open); OSM-вода (water) — другой источник и в сумму не входит.",
    "source": "docs/calc/invariants.md, I-15",
    "claims": [
      {
        "id": "C1",
        "text": "land_cover с water=0.30, water_wc=0.20, built=0.70, tree=0.10, open=0.05: сумма WorldCover-ряда 0.20+0.70+0.10+0.05 = 1.05 больше 1 — нарушение I-15 о сумме (OSM-вода 0.30 в сумму не входит).",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0006", "detail.code": "I-15", "detail.sum_violation": true, "detail.case": "wc-sum-1.05"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "land_cover с water_wc=0.5, built=0.4, tree=0.3, open=0.2 (сумма 1.4) даёт нарушение I-15 о сумме.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0006", "detail.code": "I-15", "detail.sum_violation": true, "detail.case": "wc-sum-1.4"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "land_cover с water=0.9 (только OSM-вода, без ряда WorldCover) — нарушения о сумме нет: OSM-вода не складывается с чем-либо.",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0006", "detail.code": "I-15", "detail.sum_violation": true, "detail.case": "osm-only"}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Инвариант I-10: эвристическое поле без парного поля уверенности — нарушение I-10; flow_confidence=low без упоминания в quality.warnings — нарушение I-10.",
    "source": "docs/calc/invariants.md, I-10",
    "claims": [
      {
        "id": "C1",
        "text": "water_mouth.closure_index без closure_confidence даёт I-10.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0007", "detail.code": "I-10", "detail.case": "no-pair"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "flow_confidence=low и в quality.warnings нет ни «water.flow», ни «flow_conflict» — I-10.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0007", "detail.code": "I-10", "detail.case": "low-no-warn"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "flow_confidence=low с предупреждением «water.flow: …» в quality.warnings — I-10 нет.",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0007", "detail.code": "I-10", "detail.case": "low-with-warn"}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Инвариант I-06: два слияния с одним и тем же водотоком на расстояниях ближе 50 м друг от друга — дубль, нарушение I-06; расстояния в 50 м и больше — не дубль.",
    "source": "docs/calc/invariants.md, I-06",
    "claims": [
      {
        "id": "C1",
        "text": "Слияния с osm-B-river на 500 и 510 м — нарушение I-06.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0008", "detail.code": "I-06", "detail.case": "dupe"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Слияния с osm-B-river на 500 и 900 м — нарушения I-06 нет.",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0008", "detail.code": "I-06", "detail.case": "distinct"}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Инвариант I-08: у воды с flow_chosen должно быть записано flow_rule; отсутствие — нарушение I-08.",
    "source": "docs/calc/invariants.md, I-08",
    "claims": [
      {
        "id": "C1",
        "text": "flow_chosen задан, flow_rule отсутствует — нарушение I-08.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0009", "detail.code": "I-08"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Инвариант I-09: высоты (site.elev_m, превышения секторов) вне диапазона [-430, 8850] м — нарушение; site.elev_m, расходящееся с точечным значением DEM больше чем на 1 м, — нарушение.",
    "source": "docs/calc/invariants.md, I-09",
    "claims": [
      {
        "id": "C1",
        "text": "site.elev_m = 12000 даёт I-09.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0010", "detail.code": "I-09", "detail.case": "range"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "site.elev_m = 30.0 при dem_point = 35.0 даёт I-09.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0010", "detail.code": "I-09", "detail.case": "dem", "detail.dem_check": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Инвариант I-01: недопустимое имя горы или азимут вне [0,360) — нарушение I-01.",
    "source": "docs/calc/invariants.md, I-01",
    "claims": [
      {
        "id": "C1",
        "text": "mountain = \"XX\" даёт I-01.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0011", "detail.code": "I-01", "detail.case": "bad-mountain"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "to_deg = 400 даёт I-01.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0011", "detail.code": "I-01", "detail.case": "bad-azimuth"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Инвариант I-02: отрицательное nearest_m — нарушение; nearest_m дальше радиуса выборки (20 км) — нарушение.",
    "source": "docs/calc/invariants.md, I-02",
    "claims": [
      {
        "id": "C1",
        "text": "nearest_m = -5 даёт I-02.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0012", "detail.code": "I-02", "detail.case": "negative"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "nearest_m = 50000 даёт I-02.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0012", "detail.code": "I-02", "detail.case": "beyond-radius"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Инвариант I-03: доли (hill_share, water_share, continuity, closure_index) вне [0,1] — нарушение I-03.",
    "source": "docs/calc/invariants.md, I-03",
    "claims": [
      {
        "id": "C1",
        "text": "hill_share = 1.4 даёт I-03.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0013", "detail.code": "I-03"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Инвариант I-04: closure_index задан, хотя обе стороны замера упёрлись в предел (width_capped=true и capped_sides>=2) — нарушение I-04.",
    "source": "docs/calc/invariants.md, I-04",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index=0.4, width_capped=true, capped_sides=2 — нарушение I-04.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0014", "detail.code": "I-04"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Итог проверки пишется в пакет: quality.valid = (нет нарушений), quality.violations — список; предупреждения I-07b добавляются в quality.warnings без дублей.",
    "source": "docs/calc/invariants.md, шапка; src/geosite/validate.py apply_to_pack",
    "claims": [
      {
        "id": "C1",
        "text": "После apply_to_pack на пакете с нарушением quality.valid=false и violations непусты.",
        "expect": [
          {"match": {"event": "APPLY.DONE", "detail.req": "REQ-0015", "detail.case": "invalid", "detail.valid": false, "detail.has_violations": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Повторный apply_to_pack не дублирует предупреждение I-07b в quality.warnings.",
        "expect": [
          {"match": {"event": "APPLY.DONE", "detail.req": "REQ-0015", "detail.case": "no-dupe-warn", "detail.warn_dupes": 0}, "min": 2}
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Предупреждение I-07b с причиной «вне круга выборки» не попадает в quality.warnings — это граница замера, а не исключение (иначе далёкие каналы заполняют список).",
    "source": "docs/calc/invariants.md, I-07b таблица: «вне круга выборки … в предупреждения — нет»",
    "claims": [
      {
        "id": "C1",
        "text": "Вода с same_mountain_reason=«вне круга выборки» не порождает строк в warnings().",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0016", "detail.kind": "warning"}}
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Валидатор читает старые пакеты: имена школ (tortoise/bird/dragon/tiger) в four_spirits проверяются наряду с нейтральными (back/front/left/right), их отсутствие нарушением не считается.",
    "source": "docs/calc/invariants.md, I-03: «H4: новые имена; старые читаются»",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет с нейтральными именами (back/front/left/right) без старых — нарушений I-03 нет.",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0017", "detail.code": "I-03", "detail.case": "neutral-only"}}
        ]
      },
      {
        "id": "C2",
        "text": "continuity = 1.4 у старого имени tortoise даёт I-03.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0017", "detail.code": "I-03", "detail.case": "old-name-bad"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0018": {
    "text": "Сверка версий I-11: расхождение версии модуля в пакете с версией кода — нарушение с обоими числами в сообщении; модули, которых в пакете нет вовсе, нарушением не считаются.",
    "source": "docs/calc/invariants.md, I-11 (E-024)",
    "claims": [
      {
        "id": "C1",
        "text": "algo.water = \"6.0.0\" при другой версии в коде даёт I-11 с обеими версиями в сообщении.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.req": "REQ-0018", "detail.code": "I-11", "detail.path": "algo.water", "detail.has_both_versions": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Пакет без algo.climate (старый пакет) — нарушения I-11 по climate нет.",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.req": "REQ-0018", "detail.code": "I-11", "detail.path": "algo.climate"}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Provers: вызывают geosite.validate на подготовленных пакетах и пишут записи в лог.

Каждый prover — самостоятельная функция, вызываемая из test_scenario.py; сбои одного
прovera не должны гасить записи остальных, поэтому каждый обёрнут в try/except и в любом
случае пишет итоговую запись с флагом ok.
"""

from probe import emit

from geosite import validate as V


def _base_pack():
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
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0,
                   "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1,
                   "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": dict(V.CODE_VERSIONS),
        "attribution": [],
    }


def _run(req, case, pack, **kwargs):
    """Прогнать validate и записать каждое нарушение отдельной записью."""
    violations = V.validate(pack, **kwargs)
    for v in violations:
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": case, "code": v.get("code"), "path": v.get("path"),
            "message": v.get("message"), "id": v.get("id"),
        })
    if not violations:
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": case, "code": None, "path": None,
            "message": "clean", "id": None,
        })
    return violations


def _safe(fn):
    """Прогнать prover; при ошибке записать её, чтобы остальные provers не пострадали."""
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        emit("PROVER.ERROR", req=[], detail={"prover": fn.__name__, "error": f"{type(exc).__name__}: {exc}"})


# REQ-0001: петля без поворота, но с площадью — по документации это нарушение I-05
def prove_i05_turn(req="REQ-0001"):
    pack = _base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 5.0,
                                "turn_deg": 90.0, "area_k": 0.5, "site_inside": True}
    _run(req, "no-turn", pack)


# REQ-0002: sun в пакете, версии нет
def prove_i11_sun(req="REQ-0002"):
    pack = _base_pack()
    pack["sun"] = {"noons": [], "noon_side": {"side8": "S"}}
    _run(req, "sun-no-version", pack)


# REQ-0003: I-07a/I-07b
def prove_i07(req="REQ-0003"):
    pack = _base_pack()
    pack["water"][0]["visible"] = True
    pack["water"][0]["out_mountain"] = pack["water"][0]["in_mountain"]
    pack["water"][0]["length_2km_m"] = 800.0
    pack["water"][0]["crossing_angle_deg"] = 90.0
    _run(req, "long-same-mountain", pack)

    pack2 = _base_pack()
    pack2["water"][0]["visible"] = False
    pack2["water"][0]["out_mountain"] = pack2["water"][0]["in_mountain"]
    pack2["water"][0]["length_2km_m"] = 800.0
    _run(req, "hidden", pack2)

    pack3 = _base_pack()
    pack3["water"][0]["visible"] = True
    pack3["water"][0]["out_mountain"] = pack3["water"][0]["in_mountain"]
    pack3["water"][0]["length_2km_m"] = 900.0
    pack3["water"][0]["geom"] = "area"
    _run(req, "area", pack3)

    pack4 = _base_pack()
    pack4["water"][0]["visible"] = True
    pack4["water"][0]["out_mountain"] = pack4["water"][0]["in_mountain"]
    pack4["water"][0]["length_2km_m"] = 120.0
    pack4["water"][0]["crossing_angle_deg"] = 90.0
    pack4["water"][0]["same_mountain_reason"] = "короткий кусок"
    _run(req, "short", pack4)
    for w in V.warnings(pack4):
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": "short", "code": None, "path": None, "kind": "warning",
            "reason": "короткий кусок" if "короткий кусок" in w else w,
            "message": w, "id": None,
        })


# REQ-0004: I-12
def prove_i12(req="REQ-0004"):
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "width_capped": True, "capped_sides": 1, "width_m": 4850.0}
    _run(req, "capped-zero", pack)

    pack2 = _base_pack()
    pack2["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                        "width_capped": False, "capped_sides": 0, "width_m": 4850.0}
    _run(req, "no-cap", pack2)


# REQ-0005: I-14
def prove_i14(req="REQ-0005"):
    pack = _base_pack()
    pack["sectors"][0].update({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                               "water_share_confidence": "high", "water_share_reason": None})
    _run(req, "no-reason", pack)

    pack2 = _base_pack()
    pack2["sectors"][0].update({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                                "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    _run(req, "ok", pack2)

    pack3 = _base_pack()
    pack3["sectors"][0].update({"water_share": 0.2, "water_share_osm": 0.2, "water_share_wc": 0.2,
                                "water_share_confidence": "high", "water_share_reason": "shadow"})
    _run(req, "high-with-reason", pack3)


# REQ-0006: I-15 сумма покрова
def prove_i15_sum(req="REQ-0006"):
    for case, cover in (
        ("wc-sum-1.05", {"water": 0.30, "water_wc": 0.20, "built": 0.70, "tree": 0.10, "open": 0.05}),
        ("wc-sum-1.4", {"water_wc": 0.5, "built": 0.4, "tree": 0.3, "open": 0.2}),
        ("osm-only", {"water": 0.9}),
    ):
        pack = _base_pack()
        pack["land_cover"] = cover
        violations = _run(req, case, pack)
        sum_viol = [v for v in violations if v["code"] == "I-15" and "сумма" in v.get("message", "")]
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": case, "code": "I-15", "path": "land_cover",
            "sum_violation": bool(sum_viol),
            "message": sum_viol[0]["message"] if sum_viol else None, "id": None,
        })


# REQ-0007: I-10
def prove_i10(req="REQ-0007"):
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01,
                                       "width_m": 100.0, "enclosure": 0.01}
    _run(req, "no-pair", pack)

    pack2 = _base_pack()
    pack2["water"][0]["flow_confidence"] = "low"
    _run(req, "low-no-warn", pack2)

    pack3 = _base_pack()
    pack3["water"][0]["flow_confidence"] = "low"
    pack3["quality"]["warnings"] = ["water.flow: low — плоский профиль"]
    _run(req, "low-with-warn", pack3)


# REQ-0008: I-06
def prove_i06(req="REQ-0008"):
    pack = _base_pack()
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"},
    ]
    _run(req, "dupe", pack)

    pack2 = _base_pack()
    pack2["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 900.0, "mountain": "卯"},
    ]
    _run(req, "distinct", pack2)


# REQ-0009: I-08
def prove_i08(req="REQ-0009"):
    pack = _base_pack()
    del pack["water"][0]["flow_rule"]
    _run(req, "no-rule", pack)


# REQ-0010: I-09
def prove_i09(req="REQ-0010"):
    pack = _base_pack()
    pack["site"]["elev_m"] = 12_000.0
    _run(req, "range", pack)

    pack2 = _base_pack()
    violations = _run(req, "dem", pack2, dem_point=35.0)
    for v in violations:
        if v["code"] == "I-09" and "DEM" in v.get("message", ""):
            emit("VALIDATE.DONE", req=[req], detail={
                "req": req, "case": "dem", "code": "I-09", "path": v.get("path"),
                "dem_check": True, "message": v.get("message"), "id": None,
            })


# REQ-0011: I-01
def prove_i01(req="REQ-0011"):
    pack = _base_pack()
    pack["sectors"][0]["mountain"] = "XX"
    _run(req, "bad-mountain", pack)

    pack2 = _base_pack()
    pack2["sectors"][0]["to_deg"] = 400.0
    _run(req, "bad-azimuth", pack2)


# REQ-0012: I-02
def prove_i02(req="REQ-0012"):
    pack = _base_pack()
    pack["water"][0]["nearest_m"] = -5.0
    _run(req, "negative", pack)

    pack2 = _base_pack()
    pack2["water"][0]["nearest_m"] = 50_000.0
    _run(req, "beyond-radius", pack2)


# REQ-0013: I-03
def prove_i03(req="REQ-0013"):
    pack = _base_pack()
    pack["sectors"][0]["rings"][0]["hill_share"] = 1.4
    _run(req, "bad-share", pack)


# REQ-0014: I-04
def prove_i04(req="REQ-0014"):
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "width_capped": True, "capped_sides": 2, "width_m": 4000.0}
    _run(req, "both-capped", pack)


# REQ-0015: apply_to_pack
def prove_apply(req="REQ-0015"):
    pack = _base_pack()
    pack["water"][0]["nearest_m"] = -1.0
    violations = V.validate(pack)
    V.apply_to_pack(pack, violations)
    emit("APPLY.DONE", req=[req], detail={
        "req": req, "case": "invalid", "valid": pack["quality"].get("valid"),
        "has_violations": bool(pack["quality"].get("violations")),
        "warn_dupes": 0,
    })
    # повторный прогон: дубли предупреждений
    pack2 = _base_pack()
    pack2["water"][0]["visible"] = True
    pack2["water"][0]["out_mountain"] = pack2["water"][0]["in_mountain"]
    pack2["water"][0]["length_2km_m"] = 120.0
    pack2["water"][0]["same_mountain_reason"] = "короткий кусок"
    V.apply_to_pack(pack2, [])
    V.apply_to_pack(pack2, [])
    warns = pack2["quality"].get("warnings") or []
    dupes = len(warns) - len(set(warns))
    emit("APPLY.DONE", req=[req], detail={
        "req": req, "case": "no-dupe-warn", "valid": pack2["quality"].get("valid"),
        "has_violations": False, "warn_dupes": dupes,
    })


# REQ-0016: «вне круга выборки» не в предупреждениях
def prove_i07b_out_of_circle(req="REQ-0016"):
    pack = _base_pack()
    pack["water"][0]["visible"] = True
    pack["water"][0]["out_mountain"] = pack["water"][0]["in_mountain"]
    pack["water"][0]["length_2km_m"] = 0.0
    pack["water"][0]["same_mountain_reason"] = "вне круга выборки"
    _run(req, "out-of-circle", pack)
    warns = V.warnings(pack)
    for w in warns:
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": "out-of-circle", "code": None, "path": None, "kind": "warning",
            "reason": w, "message": w, "id": None,
        })


# REQ-0017: I-03 старые имена школ
def prove_i03_spirits(req="REQ-0017"):
    pack = _base_pack()
    _run(req, "neutral-only", pack)

    pack2 = _base_pack()
    pack2["four_spirits"]["tortoise"] = {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 1.4}
    _run(req, "old-name-bad", pack2)


# REQ-0018: I-11 версии
def prove_i11_versions(req="REQ-0018"):
    pack = _base_pack()
    pack["algo"]["water"] = "6.0.0"
    violations = _run(req, "mismatch", pack)
    for v in violations:
        if v["code"] == "I-11" and v.get("path") == "algo.water":
            both = ("6.0.0" in v.get("message", "")) and (V.CODE_VERSIONS["water"] in v.get("message", ""))
            emit("VALIDATE.DONE", req=[req], detail={
                "req": req, "case": "mismatch", "code": "I-11", "path": v.get("path"),
                "has_both_versions": both, "message": v.get("message"), "id": None,
            })

    pack2 = _base_pack()
    pack2["algo"].pop("climate", None)
    _run(req, "old-pack", pack2)


def prove_validate(args, result):
    """Хук после каждого вызова geosite.validate:validate: нейтральная запись о прогоне.

    Нарушения из result не переквалифицируются в требования: свои записи каждый prover
    делает сам, сверяя ответ со своим входом.
    """
    violations = result if isinstance(result, list) else []
    emit("VALIDATE.CALL", req=[], detail={
        "n_violations": len(violations),
        "codes": sorted({v.get("code") for v in violations if isinstance(v, dict)}),
    })


PROVE = {
    "geosite.validate:validate": prove_validate,
}


def run_all():
    """Прогнать все provers; каждый изолирован, ошибка одного не мешает остальным."""
    for fn in (prove_i05_turn, prove_i11_sun, prove_i07, prove_i12, prove_i14,
               prove_i15_sum, prove_i10, prove_i06, prove_i08, prove_i09,
               prove_i01, prove_i02, prove_i03, prove_i04, prove_apply,
               prove_i07b_out_of_circle, prove_i03_spirits, prove_i11_versions):
        _safe(fn)
>>>

<<<FILE test_scenario.py
"""Сценарные прогоны: только вызывают код, без assert.

Все provers запускаются в одном тесте через run_all() (каждый изолирован внутри), плюс
по одному тесту на prover — чтобы записи попадали в лог независимо от порядка прогона.
"""

from provers import run_all
import provers


def test_scenario_all_provers():
    run_all()


def test_scenario_i05_loop_without_turn():
    provers.prove_i05_turn()


def test_scenario_i11_sun_missing_version():
    provers.prove_i11_sun()


def test_scenario_i07_cases():
    provers.prove_i07()


def test_scenario_i12_zero_with_cap():
    provers.prove_i12()


def test_scenario_i14_calibration():
    provers.prove_i14()


def test_scenario_i15_cover_sum():
    provers.prove_i15_sum()


def test_scenario_i10_confidence():
    provers.prove_i10()


def test_scenario_i06_confluence_dupes():
    provers.prove_i06()


def test_scenario_i08_flow_rule():
    provers.prove_i08()


def test_scenario_i09_elevations():
    provers.prove_i09()


def test_scenario_i01_mountains():
    provers.prove_i01()


def test_scenario_i02_distances():
    provers.prove_i02()


def test_scenario_i03_shares():
    provers.prove_i03()


def test_scenario_i04_closure_capped():
    provers.prove_i04()


def test_scenario_apply_to_pack():
    provers.prove_apply()


def test_scenario_i07b_out_of_circle():
    provers.prove_i07b_out_of_circle()


def test_scenario_i03_old_spirit_names():
    provers.prove_i03_spirits()


def test_scenario_i11_version_mismatch():
    provers.prove_i11_versions()
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "docs/calc/invariants.md (и README) определяют петлю тремя условиями сразу: ratio >= 3, поворот русла >= 180°, площадь кольца >= 0.05*gap^2 («петля — только при ratio ≥ 3 вместе с этими двумя условиями»). В validate.py (I-05) нарушение за поворот/площадь выдаётся только когда НЕ выполнены ОБА условия сразу (turn_deg < 180 И area_k < 0.05). Петля с turn_deg=90 (поворота нет), но area_k=0.5 (площадь есть) и ratio=5 проходит валидацию без I-05, хотя по обещанию такой «петли» быть не должно — это изгиб.",
  "REQ-0002#C1": "docs/calc/invariants.md, I-11: «у каждого модуля, чьи числа в пакете, версия записана». validate.py проверяет наличие версий только для модулей water и terrain (жёстко зашитый список). Пакет с непустым блоком sun (числа модуля sun в пакете), но без algo.sun, проходит валидацию без нарушения I-11 — обещание «каждый модуль с числами в пакете» не выполняется."
}
>>>
