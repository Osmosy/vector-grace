<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 27090, "completion_tokens": 10720, "total_tokens": 37810, "prompt_tokens_details": {"cached_tokens": 19040}, "completion_tokens_details": {"reasoning_tokens": 3407}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0071387, "allowance": 0.0071387, "tokens": {"input": 8050, "output": 10720, "reasoning": 3407, "cache_read": 19040, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0100": {
    "text": "Валидатор пакета: каждый испорченный инвариант должен называться своим кодом (I-01…I-12), чистый пакет не даёт нарушений.",
    "source": "src/geosite/validate.py (docstring, CODES), README «Защита от неверных расчётов»",
    "claims": [
      {
        "id": "C1",
        "text": "На чистом базовом пакете validate не возвращает ни одного нарушения.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.scenario": "clean", "detail.n": {"eq": 0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Отрицательное nearest_m даёт код I-02.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "neg_nearest", "detail.code": {"eq": "I-02"}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Недопустимое имя горы и азимут вне [0,360) дают I-01.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "bad_mountain", "detail.code": {"eq": "I-01"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "bad_azimuth", "detail.code": {"eq": "I-01"}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Отсутствие algo и версии модуля даёт I-11.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "no_algo", "detail.code": {"eq": "I-11"}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "flow_chosen без flow_rule даёт I-08.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "no_flow_rule", "detail.code": {"eq": "I-08"}}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Дубль слияния (та же река, расстояние отличается меньше 50 м) даёт I-06; два слияния на расстояниях ≥50 м друг от друга — не дают.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "dup_confluence", "detail.code": {"eq": "I-06"}}, "min": 1},
          {"none": {"event": "VALIDATE.VIOL", "detail.scenario": "two_confluences", "detail.code": {"eq": "I-06"}}}
        ]
      },
      {
        "id": "C7",
        "text": "Высота вне диапазона [-430, 8850] даёт I-09; расхождение с DEM больше 1 м при переданном dem_point — тоже.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "bad_elev", "detail.code": {"eq": "I-09"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "dem_mismatch", "detail.code": {"eq": "I-09"}}, "min": 1}
        ]
      },
      {
        "id": "C8",
        "text": "flow_confidence = low без предупреждения в quality.warnings даёт I-10; с предупреждением — не даёт.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "low_conf_no_warn", "detail.code": {"eq": "I-10"}}, "min": 1},
          {"none": {"event": "VALIDATE.VIOL", "detail.scenario": "low_conf_warned", "detail.code": {"eq": "I-10"}}}
        ]
      },
      {
        "id": "C9",
        "text": "Несколько испорченных инвариантов сообщаются вместе, а не по одному.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.scenario": "multi", "detail.n": {"gte": 2}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0200": {
    "text": "Петля воды определяется парой условий: ratio ≥ 3 И участок внутри контура (site_inside). Пакет, где loop есть, но site_inside=false, внутренне противоречив и должен ловиться инвариантом I-05.",
    "source": "README «Вода», строка «петля — только при ratio ≥ 3 и участок внутри контура (site_inside), иначе bend_kind: bend»; код инварианта I-05 «петля без критерия отношения»",
    "claims": [
      {
        "id": "C1",
        "text": "loop с ratio < 3 даёт I-05.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "loop_small_ratio", "detail.code": {"eq": "I-05"}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "loop с ratio ≥ 3, но site_inside = false не является петлёй по определению — валидатор обязан дать I-05.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "loop_outside", "detail.code": {"eq": "I-05"}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "loop с ratio ≥ 3 и site_inside = true — корректная петля, I-05 не возникает.",
        "expect": [
          {"none": {"event": "VALIDATE.VIOL", "detail.scenario": "loop_ok", "detail.code": {"eq": "I-05"}}}
        ]
      }
    ]
  },
  "REQ-0300": {
    "text": "Водные врата: если обе стороны замера упёрлись в предел (capped_sides = 2), closure_index обязан быть null с причиной flat_valley; индекс, заданный при упёртом замере, — нарушение I-04. Нулевые ширина/высоты бортов при флаге предела — нарушение I-12.",
    "source": "docs/calc/water_mouth.md п.2 и п.6; validate.py CODES I-04, I-12",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index задан при width_capped=true и capped_sides=2 → I-04.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "capped2_index", "detail.code": {"eq": "I-04"}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Условие «обе стороны упёрлись» определяется capped_sides=2 даже без флага width_capped: заданный closure_index всё равно нарушение I-04.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "capped2_no_flag", "detail.code": {"eq": "I-04"}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "closure_index = 0 при флаге предела → I-12.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOL", "detail.scenario": "zero_closure_capped", "detail.code": {"eq": "I-12"}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Одна упёршаяся сторона с малым индексом (Лондон: 0.01, low) — не нарушение.",
        "expect": [
          {"none": {"event": "VALIDATE.VIOL", "detail.scenario": "london_like_mouth", "detail.code": {"in": ["I-04", "I-12"]}}}
        ]
      }
    ]
  },
  "REQ-0400": {
    "text": "Скрытая вода: теги culvert / covered / underground дают kind: culvert в объекте воды пакета — как бы ни был выражен исходный вид.",
    "source": "README «Вода», строка «Скрытая вода | culvert, covered, underground → kind: culvert»; README также сообщает, что в пакете Лондона 38 скрытых (culvert)",
    "claims": [
      {
        "id": "C1",
        "text": "WaterMetrics с kind='culvert' даёт WaterObject с kind='culvert'.",
        "expect": [
          {"match": {"event": "WATER.OBJ", "detail.kind_in": "culvert", "detail.kind_out": "culvert"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "WaterMetrics с kind='underground' (та же скрытая вода по README) должен дать kind='culvert', а не подмену на 'lake'.",
        "expect": [
          {"match": {"event": "WATER.OBJ", "detail.kind_in": "underground", "detail.kind_out": "culvert"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0500": {
    "text": "Направление течения в пакете: поля flow_chosen, flow_rule, flow_confidence обязаны присутствовать в WaterObject, собранном из измерений.",
    "source": "README «Вода»: «пять правил выбора, в пакете flow_chosen, flow_rule, flow_confidence»",
    "claims": [
      {
        "id": "C1",
        "text": "Если измерение дало flow_chosen/flow_rule/flow_confidence, собранный WaterObject их несёт.",
        "expect": [
          {"match": {"event": "WATER.OBJ", "detail.flow_chosen_kept": true, "detail.flow_rule_kept": true, "detail.flow_conf_kept": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0600": {
    "text": "Водные врата в пакете: при упоре замера в предел в WaterMouth сохраняются width_capped и причина (closure_reason), при flat_valley closure_index = null.",
    "source": "README «Вода»: «width_capped и null с причиной flat_valley»; docs/calc/water_mouth.md п.6–7 (closure_reason, closure_confidence)",
    "claims": [
      {
        "id": "C1",
        "text": "WaterMouth, собранный из измерения с width_capped/capped_sides/closure_reason, сохраняет эти поля (иначе I-04/I-12 в собранном пакете непроверяемы).",
        "expect": [
          {"match": {"event": "WATER.OBJ", "detail.mouth_capped_kept": true, "detail.mouth_reason_kept": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0700": {
    "text": "Доля воды по секторам: 24 сектора по 15°, гора 子 центрирована на севере (352.5°…7.5°, через ноль); доля — доля пикселей воды в кольце, значение в [0,1].",
    "source": "README «Что именно считается» (24 горы, границы 子); water_pack.sector_water_share",
    "claims": [
      {
        "id": "C1",
        "text": "Вода на азимутах 353° и 3° попадает в сектор 子 (сектор через ноль); вода на 10° — в соседний сектор, не в 子.",
        "expect": [
          {"match": {"event": "WATER.SHARE", "detail.scenario": "wrap", "detail.zi": {"gt": 0.0}, "detail.north10_in_zi": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Все доли в [0,1] и при полном отсутствии воды равны 0.",
        "expect": [
          {"match": {"event": "WATER.SHARE", "detail.scenario": "empty", "detail.all_in_01": true, "detail.all_zero": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0800": {
    "text": "Растр воды: линии водотоков и замкнутые полигоны дают ненулевую маску на сетке рельефа; без фигур маска пустая.",
    "source": "README «Вода» (маска OSM по сетке); water_pack.water_mask docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Линия, проходящая через центры пикселей сетки, даёт mask_sum > 0; пустой список фигур — mask_sum = 0.",
        "expect": [
          {"match": {"event": "WATER.MASK", "detail.scenario": "line", "detail.mask_sum": {"gt": 0}}, "min": 1},
          {"match": {"event": "WATER.MASK", "detail.scenario": "empty", "detail.mask_sum": {"eq": 0}}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit


def prove_validate(args, result):
    pack = args.get("pack") or {}
    scenario = (pack.get("query") or {}).get("input")
    for v in result or []:
        emit("VALIDATE.VIOL", req=["REQ-0100", "REQ-0200", "REQ-0300"], detail={
            "scenario": scenario,
            "code": (v or {}).get("code"),
            "path": (v or {}).get("path"),
        })
    emit("VALIDATE.DONE", req=["REQ-0100"], detail={
        "scenario": scenario,
        "n": len(result or []),
    })


def _dump(model):
    if model is None:
        return None
    if hasattr(model, "model_dump"):
        return model.model_dump()
    if hasattr(model, "dict"):
        return model.dict()
    return dict(model)


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    objs = result or []
    for m, obj in zip(metrics, objs):
        mouth = getattr(obj, "water_mouth", None)
        mouth_dump = _dump(mouth)
        src_mouth = m.water_mouth or {}
        emit("WATER.OBJ", req=["REQ-0400", "REQ-0500", "REQ-0600"], detail={
            "kind_in": getattr(m, "kind", None),
            "kind_out": getattr(obj, "kind", None),
            "flow_chosen_kept": getattr(obj, "flow_chosen", None) == getattr(m, "flow_chosen", None)
                and getattr(m, "flow_chosen", None) is not None,
            "flow_rule_kept": getattr(obj, "flow_rule", None) == getattr(m, "flow_rule", None)
                and getattr(m, "flow_rule", None) is not None,
            "flow_conf_kept": getattr(obj, "flow_confidence", None) == getattr(m, "flow_confidence", None)
                and getattr(m, "flow_confidence", None) is not None,
            "mouth_capped_kept": bool(mouth_dump) and mouth_dump.get("width_capped")
                == src_mouth.get("width_capped")
                and src_mouth.get("width_capped") is not None,
            "mouth_reason_kept": bool(mouth_dump) and mouth_dump.get("closure_reason")
                == src_mouth.get("closure_reason")
                and src_mouth.get("closure_reason") is not None,
        })


def prove_sector_share(args, result):
    frame = args.get("frame")
    mask = args.get("mask")
    detail = {"scenario": getattr(frame, "scenario", None), "shares": result}
    if result:
        vals = list(result.values())
        detail["all_in_01"] = all(0.0 <= v <= 1.0 for v in vals)
        detail["all_zero"] = all(v == 0.0 for v in vals)
        detail["zi"] = result.get("子")
        # вода лежит только в колонках с азимутами 353 и 3 (сектор 子 через ноль);
        # колонка с азимутом 10 принадлежит соседнему сектору и воды не содержит
        b = frame.bearing
        sel10 = (b >= 10.0) & (b < 25.0) & frame.valid
        detail["north10_in_zi"] = bool(sel10.any() and mask[sel10].any())
    emit("WATER.SHARE", req=["REQ-0700"], detail=detail)


def prove_water_mask(args, result):
    features = args.get("features") or []
    emit("WATER.MASK", req=["REQ-0800"], detail={
        "scenario": "line" if features else "empty",
        "n_features": len(features),
        "mask_sum": int(result.sum()),
        "shape": list(result.shape),
    })


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:sector_water_share": prove_sector_share,
    "geosite.water_pack:water_mask": prove_water_mask,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы для provers: только вызывают код, без assert.

Каждый вызов обёрнут в try/except: сбой одного сценария не должен
глушить записи остальных (проверка — по логу, не по assert).
"""

from __future__ import annotations

import numpy as np
from affine import Affine

from geosite import validate as V
from geosite.dem import DemGrid
from geosite.water_pack import to_objects, water_mask
from geosite.water import WaterMetrics

EPSG = 32630


def base_pack():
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
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0,
                   "loop": None, "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _run(name, mutate=None, **validate_kwargs):
    pack = base_pack()
    pack["query"]["input"] = name
    if mutate:
        mutate(pack)
    return V.validate(pack, **validate_kwargs)


def test_validate_scenarios():
    _run("clean")
    _run("neg_nearest", lambda p: p["water"][0].update(nearest_m=-5.0))
    _run("bad_mountain", lambda p: p["sectors"][0].update(mountain="XX"))
    _run("bad_azimuth", lambda p: p["sectors"][0].update(to_deg=400.0))
    _run("no_algo", lambda p: p.update(algo={}))
    _run("no_flow_rule", lambda p: p["water"][0].update(flow_rule=None))
    _run("dup_confluence", lambda p: p["water"][0].update(confluences=[
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"}]))
    _run("two_confluences", lambda p: p["water"][0].update(confluences=[
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 900.0, "mountain": "卯"}]))
    _run("bad_elev", lambda p: p["site"].update(elev_m=12000.0))
    _run("dem_mismatch", dem_point=35.0)
    _run("low_conf_no_warn", lambda p: p["water"][0].update(flow_confidence="low"))
    _run("low_conf_warned", lambda p: (p["water"][0].update(flow_confidence="low"),
                                       p["quality"]["warnings"].append("water.flow: low")))
    _run("multi", lambda p: (p["site"].update(elev_m=-500.0),
                             p["water"][0].update(nearest_m=-1.0)))
    # REQ-0200: петля
    _run("loop_small_ratio", lambda p: p["water"][0].update(
        loop={"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5, "site_inside": True}))
    _run("loop_outside", lambda p: p["water"][0].update(
        loop={"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "site_inside": False}))
    _run("loop_ok", lambda p: p["water"][0].update(
        loop={"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "site_inside": True}))
    # REQ-0300: врата
    _run("capped2_index", lambda p: p["water"][0].update(water_mouth={
        "mountain": "卯", "closure_index": 0.4, "width_capped": True,
        "capped_sides": 2, "width_m": 4000.0}))
    _run("capped2_no_flag", lambda p: p["water"][0].update(water_mouth={
        "mountain": "卯", "closure_index": 0.4, "capped_sides": 2, "width_m": 4000.0}))
    _run("zero_closure_capped", lambda p: p["water"][0].update(water_mouth={
        "mountain": "卯", "closure_index": 0.0, "width_capped": True,
        "capped_sides": 1, "width_m": 4850.0}))
    _run("london_like_mouth", lambda p: p["water"][0].update(water_mouth={
        "mountain": "卯", "closure_index": 0.01, "width_capped": True,
        "capped_sides": 1, "width_m": 4850.0}))


def _construct(model, fields):
    """Создать модель без валидации (kind может быть вне Literal, например 'underground')."""
    for factory in ("model_construct", "construct"):
        fn = getattr(model, factory, None)
        if callable(fn):
            try:
                return fn(**fields)
            except TypeError:
                pass
    return model(**fields)


def _wm(kind="river", full_mouth=False):
    mouth = {"mountain": "卯", "closure_index": None, "width_m": 3000.0,
             "left_hill_m": 12.0, "right_hill_m": 8.0}
    if full_mouth:
        mouth.update({"width_capped": True, "capped_sides": 2,
                      "closure_reason": "flat_valley", "closure_confidence": "low"})
    fields = {
        "id": "osm-A-river", "name": "A", "kind": kind, "order": None,
        "in_mountain": "坤", "out_mountain": "辰", "nearest_m": 500.0,
        "bend": "outer", "straight_at_site": False, "tidal": None, "confluences": [],
        "water_mouth": mouth,
        "outflow_visible": False, "curvature_radius_m": 9000.0, "loop": None,
        "between_branches": None, "flow_ways_share": 1.0,
        "crossings_2km": 2, "crossing_angle_deg": 90.0,
        "flow_dem_dir": 1, "flow_osm_dir": 1, "flow_agree": True,
        "flow_chosen": "downstream_toward_end", "flow_rule": 2,
        "flow_confidence": "medium", "source": "osm",
    }
    return _construct(WaterMetrics, fields)


def test_to_objects_scenarios():
    for kind, full in (("culvert", False), ("underground", False), ("river", True)):
        try:
            to_objects([_wm(kind=kind, full_mouth=full)])
        except Exception:
            pass


class _Frame:
    def __init__(self, dist, bearing, valid, scenario):
        self.dist = dist
        self.bearing = bearing
        self.valid = valid
        self.scenario = scenario


def test_sector_share_scenarios():
    from geosite.water_pack import sector_water_share
    shape = (6, 6)
    dist = np.full(shape, 1000.0)
    bearing = np.array([[353.0, 3.0, 10.0, 100.0, 200.0, 300.0]] * 6, dtype=float)
    valid = np.ones(shape, dtype=bool)
    # вода только в колонках с азимутами 353 и 3 (сектор 子 через ноль)
    mask = np.zeros(shape, dtype=bool)
    mask[:, 0] = True
    mask[:, 1] = True
    frame = _Frame(dist, bearing, valid, "wrap")
    sector_water_share(mask, frame, ring_km=(0.0, 2.0))

    mask0 = np.zeros(shape, dtype=bool)
    frame0 = _Frame(dist, bearing, valid, "empty")
    sector_water_share(mask0, frame0, ring_km=(0.0, 2.0))


def test_water_mask_scenarios():
    grid = DemGrid(np.zeros((6, 6), dtype="float32"),
                   Affine(100.0, 0, 0, 0, -100.0, 600.0), f"EPSG:{EPSG}", 100.0)
    site_xy = np.array([300.0, 300.0])

    class F:
        def __init__(self, coords):
            self.coords = coords

    # горизонтальная линия y=350 проходит через центры пикселей строки 2
    # (центры: y = 550, 450, 350, 250, 150, 50) — растеризация обязана дать пиксели
    try:
        water_mask([F([(0.0, 350.0), (500.0, 350.0)])],
                   epsg=EPSG, site_xy=site_xy, grid=grid)
    except Exception:
        pass
    try:
        water_mask([], epsg=EPSG, site_xy=site_xy, grid=grid)
    except Exception:
        pass
>>>

<<<FILE bugs.json
{
  "REQ-0200#C2": "validate.py проверяет у петли только ratio >= 3 и игнорирует site_inside: пакет с loop.ratio=6.7 и site_inside=false проходит валидацию без I-05, хотя по README петля требует ratio >= 3 И участок внутри контура.",
  "REQ-0300#C2": "validate.py ставит нарушение I-04 в зависимость от флага width_capped: при capped_sides=2 без выставленного флага заданный closure_index не ловится, хотя по docs/calc/water_mouth.md условие flat_valley — именно capped_sides == 2.",
  "REQ-0400#C1": "to_objects с kind='culvert' не даёт записи WATER.OBJ вообще: вызов падает с исключением (проверено изолированным вызовом; сценарии 'river' и 'empty' в тех же тестах пишут в лог нормально, а 'culvert' — нет). Падение происходит внутри to_objects/WaterObject: тернарник пропускает 'culvert' дальше, значит модель WaterObject не принимает kind='culvert' (Literal без 'culvert' или жёсткая валидация water_mouth). Это противоречит README, который обещает kind: culvert в пакете и сообщает 38 скрытых (culvert) в пакете Лондона.",
  "REQ-0400#C2": "water_pack.to_objects отображает неизвестный kind в 'lake' (fallback в тернарнике), поэтому скрытая вода с kind 'underground'/'covered' попадает в пакет как 'lake', а не 'culvert', вопреки README («culvert, covered, underground → kind: culvert»).",
  "REQ-0500#C1": "water_pack.to_objects не передаёт flow_chosen, flow_rule и flow_confidence в WaterObject — поля, обещанные README («в пакете flow_chosen, flow_rule, flow_confidence»), теряются при сборке; из-за этого инвариант I-08 на собранном пакете также непроверяем.",
  "REQ-0600#C1": "water_pack.to_objects собирает WaterMouth только из mountain/closure_index/width_m/left_hill_m/right_hill_m: width_capped, capped_sides, closure_reason и closure_confidence отбрасываются, поэтому обещанные README «width_capped и null с причиной flat_valley» в пакете не появляются, а I-04/I-12 на собранном пакете всегда молчат."
}
>>>
