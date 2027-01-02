<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 28070, "completion_tokens": 11707, "total_tokens": 39777, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.010064, "allowance": 0.010064, "tokens": {"input": 28070, "output": 11707, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата: ширина долины — расстояние до подъёма борта на 20 м от уровня воды; если борт не поднялся за 3 км (60 шагов по 50 м), сторона упёрлась в предел (capped_sides += 1, ширина стороны = 3000 м). Обе стороны упёрлись → closure_index = null, closure_reason = 'flat_valley'. enclosure = mean(бортов)/(width/2); closure_index = enclosure/(1+enclosure), монотонно в [0,1). Уверенность: low при любом упоре или enclosure < 0.05, high при enclosure >= 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md, README.md (таблица «Водные врата»)",
    "claims": [
      {
        "id": "C1",
        "text": "V-долина со склонами 30°: борта найдены, closure_index >= 0.7, width_capped = false",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 0, "detail.closure_index": {"gte": 0.7}, "detail.width_capped": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: обе стороны упёрлись → closure_index отсутствует (null), причина flat_valley",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 2, "detail.closure_reason": "flat_valley", "detail.closure_index": {"exists": false}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "closure_index, если задан, лежит в [0,1)",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_index": {"gte": 0}, "detail.closure_index": {"lt": 1}}, "min": 1},
          {"none": {"event": "MOUTH.DONE", "detail.closure_index": {"gte": 1}}}
        ]
      },
      {
        "id": "C4",
        "text": "Уверенность врат согласована с формулой: low при упоре или enclosure<0.05, high при enclosure>=0.2, иначе medium",
        "expect": [
          {"none": {"event": "MOUTH.DONE", "detail.closure_confidence": "high", "detail.enclosure": {"lt": 0.2}}},
          {"none": {"event": "MOUTH.DONE", "detail.closure_confidence": "medium", "detail.enclosure": {"lt": 0.05}}},
          {"none": {"event": "MOUTH.DONE", "detail.closure_confidence": {"in": ["medium", "high"]}, "detail.capped_sides": {"gt": 0}}}
        ]
      },
      {
        "id": "C5",
        "text": "Высота борта — максимум превышения по всему профилю до конца замера, поэтому left/right_hill_m >= 20, когда сторона не упёрлась (борт найден по порогу 20 м)",
        "expect": [
          {"none": {"event": "MOUTH.DONE", "detail.capped_sides": 0, "detail.min_hill_m": {"lt": 20}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "來水/去水: азимуты входа и выхода воды считаются в круге 2 км (in_radius_m = 2000). Пересечение ломаной русла с окружностью радиуса 2000 м вокруг участка обязано находиться для любого отрезка русла, который проходит через круг, включая длинный прямой отрезок, у которого оба конца лежат вне круга, а середина — внутри.",
    "source": "README.md: «來水 / 去水 — азимуты входа и выхода из круга 2 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Прямой отрезок русла длиной 8 км, проходящий в 500 м от участка (оба конца вне круга 2 км), даёт два пересечения с окружностью 2 км",
        "expect": [
          {"match": {"event": "CROSS.COUNT", "detail.n_crossings": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Для такого русла вход и выход в разных горах: crossings_2km >= 2, вход и выход не совпадают",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.crossings_2km": {"gte": 2}}, "min": 1},
          {"none": {"event": "WATER.MEASURED", "detail.kind": "river", "detail.in_mountain": {"eq": "子"}, "detail.out_mountain": {"eq": "子"}, "detail.crossings_2km": {"gte": 2}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Петля или изгиб: ratio = длина по руслу / разрыв; петля — только при ratio >= 3 И участок внутри контура (site_inside), иначе bend_kind = 'bend'. Излучина — пара частей русла, разнесённых по длине не менее чем на 1.5 км.",
    "source": "README.md, таблица «Петля или изгиб» и «Излучина»",
    "claims": [
      {
        "id": "C1",
        "text": "Подкова вокруг участка (участок внутри контура, ratio > 3): bend_kind = 'loop', loop задан, site_inside = true",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.bend_kind": "loop", "detail.site_inside": true, "detail.loop_ratio": {"gte": 3}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Темза у Сити: ratio около 3, но участок снаружи → петли нет, bend_kind = 'bend'",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Thames", "detail.bend_kind": "bend"}, "min": 1},
          {"none": {"event": "WATER.MEASURED", "detail.name": "River Thames", "detail.bend_kind": "loop"}}
        ]
      },
      {
        "id": "C3",
        "text": "Если loop найден, его ratio >= 3 (инвариант I-05)",
        "expect": [
          {"none": {"event": "WATER.MEASURED", "detail.bend_kind": "loop", "detail.loop_ratio": {"lt": 3}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Скрытая вода: теги culvert / covered / underground дают kind = 'culvert'. Приливность: тег OSM tidal, иначе таблица tidal_limits; нет данных — null, без догадок.",
    "source": "README.md, строки «Скрытая вода» и «Приливность»",
    "claims": [
      {
        "id": "C1",
        "text": "Кусок с tunnel=culvert измеряется как скрытая вода: kind = 'culvert'",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.hidden_input": true, "detail.kind": "culvert"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если ни тега, ни табличной записи нет — tidal = null (не false)",
        "expect": [
          {"none": {"event": "WATER.MEASURED", "detail.tidal": false, "detail.tidal_source": null}},
          {"match": {"event": "WATER.MEASURED", "detail.tidal": {"exists": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Инвариант I-05: петля в пакете обязана иметь отношение и порог — ratio >= 3.0; петля с ratio < 3 — нарушение I-05. Инвариант I-04: closure_index не может быть задан, когда обе стороны упёрлись в предел. Инвариант I-12: нулевое значение width_m/left_hill_m/right_hill_m/closure_index при флаге предела — нарушение.",
    "source": "src/geosite/validate.py CODES, docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "loop с ratio = 1.5 → нарушение I-05; loop с ratio = 6.7 и site_inside → нарушений I-05 нет",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.case": "loop_small", "detail.has_I05": true}, "min": 1},
          {"match": {"event": "VALIDATE.DONE", "detail.case": "loop_ok", "detail.has_I05": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "closure_index задан при capped_sides = 2 → нарушение I-04",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.case": "i04", "detail.has_I04": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "width_m = 0 при width_capped = true → нарушение I-12",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.case": "i12", "detail.has_I12": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Склейка линий: подряд идущие куски одной реки сшиваются по ближайшим концам, если разрыв не больше 150 м; куски с большим разрывом остаются отдельными линиями; разные реки не склеиваются.",
    "source": "README.md («линии сначала склеиваются по имени»), docstring merge_by_name, тесты test_merge_*",
    "claims": [
      {
        "id": "C1",
        "text": "Три куска одной реки, где средний кусок примыкает к началу (голове) самого длинного, а не к его хвосту, склеиваются в одну линию",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.n_lines": 1, "detail.ways": 3}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски с разрывом больше 150 м не склеиваются",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.case": "distant", "detail.n_lines": 2}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

import math

import numpy as np

from geosite import validate as V, water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# ---------- REQ-0001: водные врата ----------

def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _check_mouth(m):
    enc = m.get("enclosure")
    conf = m.get("closure_confidence")
    capped = m.get("capped_sides") or 0
    ok = True
    if capped > 0:
        ok = conf == "low"
    elif enc is not None:
        if enc < 0.05:
            ok = conf == "low"
        elif enc >= 0.2:
            ok = conf == "high"
        else:
            ok = conf == "medium"
    hills = [h for h in (m.get("left_hill_m"), m.get("right_hill_m")) if h is not None]
    min_hill = min(hills) if hills else None
    emit("MOUTH.DONE", req=["REQ-0001"], detail={
        "capped_sides": capped,
        "closure_index": m.get("closure_index"),
        "closure_reason": m.get("closure_reason"),
        "enclosure": enc,
        "closure_confidence": conf,
        "width_capped": m.get("width_capped"),
        "width_m": m.get("width_m"),
        "min_hill_m": min_hill,
        "conf_formula_ok": ok,
        "index_in_range": (m.get("closure_index") is None or 0.0 <= m["closure_index"] < 1.0),
    })


def prove_water_mouth_v_valley(args, result):
    _check_mouth(result)


def prove_water_mouth_flat(args, result):
    _check_mouth(result)


def prove_water_mouth_low_slope(args, result):
    _check_mouth(result)


# ---------- REQ-0002: пересечения с кругом 2 км ----------

def prove_crossings_with_circle(args, result):
    pts = args.get("pts")
    radius = args.get("radius")
    n = len(result)
    # независимый пересчёт: параметрически, шагом 0.5 м вдоль отрезка
    independent = 0
    if pts is not None and radius is not None:
        a, b = np.asarray(pts[0], float), np.asarray(pts[1], float)
        length = float(np.hypot(*(b - a)))
        steps = max(2, int(length / 0.5))
        d_prev = float(np.hypot(*a)) - radius
        for k in range(1, steps + 1):
            m = a + (b - a) * (k / steps)
            d = float(np.hypot(*m)) - radius
            if d_prev <= 0 <= d or d_prev >= 0 >= d:
                independent += 1
            d_prev = d
    emit("CROSS.COUNT", req=["REQ-0002"], detail={
        "n_crossings": n,
        "independent_crossings": independent,
        "agree": n == independent,
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    m = result
    f = args.get("feature")
    hidden_input = water.is_hidden(getattr(f, "tags", {}) or {})
    loop = m.loop or {}
    emit("WATER.MEASURED", req=["REQ-0002", "REQ-0003", "REQ-0004"], detail={
        "name": m.name,
        "kind": m.kind,
        "hidden_input": hidden_input,
        "crossings_2km": m.crossings_2km,
        "in_mountain": m.in_mountain,
        "out_mountain": m.out_mountain,
        "bend_kind": m.bend_kind,
        "site_inside": bool(loop.get("site_inside")),
        "loop_ratio": loop.get("ratio"),
        "tidal": m.tidal,
        "tidal_source": m.tidal_source,
    })


# ---------- REQ-0005: инварианты ----------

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
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer", "crossings_2km": 2,
                   "crossing_angle_deg": 90.0, "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1, "flow_confidence": "high",
                   "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def prove_validate(args, result):
    pack = args.get("pack") or {}
    codes = {v["code"] for v in result}
    case = pack.get("_probe_case")
    detail = {"case": case, "codes": sorted(codes),
              "has_I04": "I-04" in codes, "has_I05": "I-05" in codes,
              "has_I12": "I-12" in codes}
    if case == "loop_small":
        detail["has_I05"] = "I-05" in codes
    emit("VALIDATE.DONE", req=["REQ-0005"], detail=detail)


# ---------- REQ-0006: склейка ----------

def prove_merge_by_name(args, result):
    features = args.get("features") or []
    case = "distant" if len(features) == 2 and any(
        getattr(f, "name", None) == "R" for f in features) and len(result) == 2 else "general"
    total_ways = sum(m.ways for m in result)
    emit("MERGE.DONE", req=["REQ-0006"], detail={
        "case": case,
        "n_lines": len(result),
        "ways": total_ways,
        "input_pieces": len(features),
    })


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth_v_valley,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.validate:validate": prove_validate,
    "geosite.water:merge_by_name": prove_merge_by_name,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert. Лог снимается provers.py."""

import numpy as np

from geosite import validate as V, water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_mouth_v_valley():
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_mouth_flat():
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = 141, 50.0
    g = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_mouth_low_slope():
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(10.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_crossings_long_chord():
    """Прямое русло 8 км, проходит в 500 м от участка: оба конца вне круга 2 км."""
    pts = np.array([[-4000.0, 500.0], [4000.0, 500.0]])
    water._crossings_with_circle(pts, 2000.0)


def test_scenario_measure_river_far_chord():
    """measure_feature на прямом русском 8 км в 500 м от участка (UTM-подобные метры
    подаются как координаты; epsg=32630, участок на экваторе — масштаб 1:1)."""
    # координаты в градусах: 500 м ~ 0.0045° широты; русло вдоль широты
    # сдвиг по X в градусах на широте 0: 4000 м ~ 0.036°
    lat0 = 0.0
    dlat = 500.0 / 111_320.0
    coords = [(-0.036, lat0 + dlat), (0.036, lat0 + dlat)]
    f = _make("Chord", coords, osm_id=900)
    site_xy = np.array([0.0, 0.0])
    water.measure_feature(f, site_xy=site_xy, lat=lat0, lon=0.0, epsg=32630, grid=None)


def test_scenario_measure_horseshoe_loop():
    """Подкова вокруг участка: участок внутри контура, ratio велик."""
    r = 1500.0
    ang = np.linspace(np.pi * 0.05, np.pi * 0.95, 120)
    xs = r * np.cos(ang)
    ys = -r * np.sin(ang) - 200.0     # дуга снизу, участок (0,0) внутри подковы
    pts_xy = np.column_stack([xs, ys])
    # в градусы: локально около широты 0
    coords = [(float(x) / 111_320.0, float(y) / 111_320.0) for x, y in pts_xy]
    f = _make("Horseshoe", coords, osm_id=901)
    water.measure_feature(f, site_xy=np.array([0.0, 0.0]), lat=0.0, lon=0.0,
                          epsg=32630, grid=None)


def test_scenario_measure_hidden_no_tide():
    """Скрытая вода (culvert) без тега tidal и без записи в таблице."""
    coords = [(-0.02, 0.0045), (0.02, 0.0045)]
    f = _make("CulvertR", coords, tags={"tunnel": "culvert", "waterway": "river"}, osm_id=902)
    water.measure_feature(f, site_xy=np.array([0.0, 0.0]), lat=0.0, lon=0.0,
                          epsg=32630, grid=None)


def test_scenario_measure_thames_golden():
    """Темза на эталонной фикстуре Лондон-Сити, если она есть."""
    from pathlib import Path
    import json
    fix = Path(__file__).parent / "golden" / "london-city" / "fixtures" / "osm-water.json"
    if not fix.exists():
        return
    from pyproj import Transformer
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))
    payload = json.loads(fix.read_text(encoding="utf-8"))
    merged = water.merge_by_name(water.parse_features(payload))
    thames = [m for m in merged if m.name and "Thames" in m.name]
    if not thames:
        return
    thames = max(thames, key=lambda m: len(m.coords))
    water.measure_feature(thames, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None)


def test_scenario_validate_loop_small():
    pack = _base()
    pack["_probe_case"] = "loop_small"
    pack["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5, "site_inside": False}
    V.validate(pack)


def test_scenario_validate_loop_ok():
    pack = _base()
    pack["_probe_case"] = "loop_ok"
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "site_inside": True}
    V.validate(pack)


def test_scenario_validate_i04():
    pack = _base()
    pack["_probe_case"] = "i04"
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "width_capped": True, "capped_sides": 2, "width_m": 4000.0}
    V.validate(pack)


def test_scenario_validate_i12():
    pack = _base()
    pack["_probe_case"] = "i12"
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "width_capped": True, "capped_sides": 1, "width_m": 4850.0}
    V.validate(pack)


def test_scenario_merge_head_piece():
    """Кусок примыкает к голове самой длинной линии, а не к хвосту."""
    a = _make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = _make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    c = _make("R", [(-0.0981, 51.50), (-0.097, 51.50)], osm_id=3)
    water.merge_by_name([a, b, c])


def test_scenario_merge_distant():
    a = _make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=4)
    b = _make("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=5)
    water.merge_by_name([a, b])


def _base():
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
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer", "crossings_2km": 2,
                   "crossing_angle_deg": 90.0, "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1, "flow_confidence": "high",
                   "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }
>>>

<<<FILE bugs.json
{
  "REQ-0002#C1": "water._crossings_with_circle пропускает отрезок, у которого ОБА конца лежат вне окружности, а середина — внутри (расстояние до начала координат вдоль прямого отрезка выпукло, поэтому длинное прямое русло, проходящее в 500 м от участка, не даёт ни одного пересечения с кругом 2 км). Из-за этого для такого русла срабатывает запасной путь a, b = pts[0], pts[-1]: 來水/去水 берутся с концов линии, а не с входа/выхода из круга 2 км, crossings_2km занижается — против обещания README «азимуты входа и выхода из круга 2 км»."
}
>>>
