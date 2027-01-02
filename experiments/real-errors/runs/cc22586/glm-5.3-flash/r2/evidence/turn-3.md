<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 43866, "completion_tokens": 11564, "total_tokens": 55430, "prompt_tokens_details": {"cached_tokens": 35840}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0080611, "allowance": 0.0080611, "tokens": {"input": 8026, "output": 11564, "reasoning": 4096, "cache_read": 35840, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
          {"match": {"event": "MOUTH.DONE", "detail.case": "v_valley", "detail.capped_sides": 0, "detail.closure_index": {"gte": 0.7}, "detail.width_capped": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: обе стороны упёрлись → closure_index отсутствует (null), причина flat_valley",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.case": "flat", "detail.capped_sides": 2, "detail.closure_reason": "flat_valley", "detail.closure_index_null": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "closure_index, если задан, лежит в [0,1)",
        "expect": [
          {"none": {"event": "MOUTH.DONE", "detail.closure_index_null": false, "detail.closure_index": {"lt": 0}}},
          {"none": {"event": "MOUTH.DONE", "detail.closure_index_null": false, "detail.closure_index": {"gte": 1}}}
        ]
      },
      {
        "id": "C4",
        "text": "Уверенность врат согласована с формулой: low при упоре или enclosure<0.05, high при enclosure>=0.2, иначе medium",
        "expect": [
          {"none": {"event": "MOUTH.DONE", "detail.conf_formula_ok": false}}
        ]
      },
      {
        "id": "C5",
        "text": "Высота борта — максимум превышения по всему профилю до конца замера, поэтому у стороны, которая НЕ упёрлась в предел, борт выше порога 20 м: при capped_sides=0 оба борта > 20 м, при capped_sides=1 хотя бы один > 20 м",
        "expect": [
          {"none": {"event": "MOUTH.DONE", "detail.capped_sides": 0, "detail.min_hill_m": {"lt": 19.95}}},
          {"none": {"event": "MOUTH.DONE", "detail.capped_sides": 1, "detail.max_hill_m": {"lt": 19.95}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "來水/去水: азимуты входа и выхода воды считаются по пересечениям русла с окружностью радиуса 2 км вокруг участка. Пересечение обязано находиться для любого отрезка русла, который проходит через круг, включая длинный прямой отрезок, у которого оба конца лежат вне круга, а середина — внутри.",
    "source": "README.md: «來水 / 去水 — азимуты входа и выхода из круга 2 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Прямой отрезок русла длиной 8 км, проходящий в 500 м от участка (оба конца вне круга 2 км, середина внутри), даёт два пересечения с окружностью 2 км",
        "expect": [
          {"match": {"event": "CROSS.COUNT", "detail.case": "chord", "detail.independent_crossings": 2, "detail.n_crossings": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Для такого русла crossings_2km >= 2, и вход/выход берутся с точек пересечения (не с концов линии): азимуты входа и выхода различаются и соответствуют точкам на окружности 2 км",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.case": "chord", "detail.crossings_2km": 2}, "min": 1},
          {"none": {"event": "WATER.MEASURED", "detail.case": "chord", "detail.crossings_2km": 0}}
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
        "text": "Подкова-«U» вокруг участка (участок внутри контура, ratio > 3): bend_kind = 'loop', loop задан, site_inside = true",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.case": "horseshoe", "detail.bend_kind": "loop", "detail.site_inside": true, "detail.loop_ratio": {"gte": 3}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Темза у Сити (ближайшая к участку линия Темзы, как в эталоне): участок снаружи изгиба → петли нет, bend_kind = 'bend'",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.case": "thames", "detail.bend_kind": "bend"}, "min": 1},
          {"none": {"event": "WATER.MEASURED", "detail.case": "thames", "detail.bend_kind": "loop"}}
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
          {"match": {"event": "WATER.MEASURED", "detail.case": "culvert", "detail.hidden_input": true, "detail.kind": "culvert"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "У того же куска, где нет ни тега tidal, ни записи в таблице, tidal = null (не false, без догадок)",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.case": "culvert", "detail.tidal_null": true, "detail.tidal_false": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Инвариант I-05: петля в пакете обязана иметь ratio >= 3.0; петля с ratio < 3 — нарушение I-05. Инвариант I-04: closure_index не может быть задан, когда обе стороны упёрлись в предел. Инвариант I-12: нулевое значение width_m/left_hill_m/right_hill_m/closure_index при флаге предела — нарушение.",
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
        "text": "Три куска одной реки, где средний кусок примыкает к началу (голове) самого длинного, а не к его хвосту, склеиваются в одну линию из 6 точек",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.case": "head", "detail.n_lines": 1, "detail.ways": 3, "detail.coords": 6}, "min": 1}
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

import numpy as np

from geosite import validate as V, water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# ---------- REQ-0001: водные врата ----------

def _check_mouth(case, m):
    if m is None:
        return  # врата не построены — измерять нечего
    enc = m.get("enclosure")
    conf = m.get("closure_confidence")
    cs = m.get("capped_sides") or 0
    ok = True
    if cs > 0:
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
    max_hill = max(hills) if hills else None
    # C5: у неупёршейся стороны борт выше порога 20 м. Какая из сторон упёрлась,
    # из результата не видно, поэтому: cs=0 → оба борта > 20; cs=1 → хотя бы один > 20;
    # cs=2 → обе упёрлись, ограничений нет.
    if cs == 0:
        c5_ok = min_hill is not None and min_hill >= 19.95
    elif cs == 1:
        c5_ok = max_hill is not None and max_hill >= 19.95
    else:
        c5_ok = True
    emit("MOUTH.DONE", req=["REQ-0001"], detail={
        "case": case,
        "capped_sides": cs,
        "closure_index": m.get("closure_index"),
        "closure_index_null": m.get("closure_index") is None,
        "closure_reason": m.get("closure_reason"),
        "enclosure": enc,
        "closure_confidence": conf,
        "width_capped": m.get("width_capped"),
        "width_m": m.get("width_m"),
        "min_hill_m": min_hill,
        "max_hill_m": max_hill,
        "conf_formula_ok": ok,
        "c5_ok": c5_ok,
    })


def prove_water_mouth_v_valley(args, result):
    _check_mouth("v_valley", result)


def prove_water_mouth_flat(args, result):
    _check_mouth("flat", result)


def prove_water_mouth_low_slope(args, result):
    _check_mouth("low_slope", result)


# ---------- REQ-0002: пересечения с кругом 2 км ----------

def _case_of_crossings(pts):
    a, b = np.asarray(pts[0], float), np.asarray(pts[1], float)
    span = float(np.hypot(*(b - a)))
    if span > 7000 and abs(a[1] - b[1]) < 1.0 and abs(a[0]) > 3000 and abs(b[0]) > 3000:
        return "chord"
    return "other"


def prove_crossings_with_circle(args, result):
    pts = args.get("pts")
    radius = args.get("radius")
    case = _case_of_crossings(pts) if pts is not None and len(pts) >= 2 else "other"
    if radius is not None and radius != 2000.0:
        return  # требование про круг 2 км
    n = len(result)
    independent = 0
    if pts is not None and radius is not None:
        a, b = np.asarray(pts[0], float), np.asarray(pts[1], float)
        length = float(np.hypot(*(b - a)))
        steps = max(2, int(length / 0.5))
        d_prev = float(np.hypot(*a)) - radius
        for k in range(1, steps + 1):
            mpt = a + (b - a) * (k / steps)
            d = float(np.hypot(*mpt)) - radius
            if (d_prev <= 0 <= d) or (d_prev >= 0 >= d):
                independent += 1
            d_prev = d
    emit("CROSS.COUNT", req=["REQ-0002"], detail={
        "case": case,
        "n_crossings": n,
        "independent_crossings": independent,
        "agree": n == independent,
    })


def _case_of_feature(f):
    name = getattr(f, "name", None) or ""
    if "Chord" in name:
        return "chord"
    if "Horseshoe" in name:
        return "horseshoe"
    if "Culvert" in name:
        return "culvert"
    if "Thames" in name:
        return "thames"
    return "other"


def prove_measure_feature(args, result):
    if result is None:
        return
    m = result
    f = args.get("feature")
    case = _case_of_feature(f)
    hidden_input = water.is_hidden(getattr(f, "tags", {}) or {})
    loop = m.loop or {}
    emit("WATER.MEASURED", req=["REQ-0002", "REQ-0003", "REQ-0004"], detail={
        "case": case,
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
        "tidal_null": m.tidal is None,
        "tidal_false": m.tidal is False,
        "tidal_source": m.tidal_source,
    })


# ---------- REQ-0005: инварианты ----------

def prove_validate(args, result):
    pack = args.get("pack") or {}
    codes = {v["code"] for v in result}
    emit("VALIDATE.DONE", req=["REQ-0005"], detail={
        "case": pack.get("_probe_case"),
        "codes": sorted(codes),
        "has_I04": "I-04" in codes,
        "has_I05": "I-05" in codes,
        "has_I12": "I-12" in codes,
    })


# ---------- REQ-0006: склейка ----------

def _merge_case(features):
    names = [getattr(f, "name", None) for f in features]
    if len(features) == 3 and all(n == "R" for n in names):
        return "head"
    if len(features) == 2 and all(n == "R" for n in names):
        return "distant"
    return "other"


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    emit("MERGE.DONE", req=["REQ-0006"], detail={
        "case": _merge_case(features),
        "n_lines": len(result),
        "ways": sum(m.ways for m in result),
        "coords": sum(len(m.coords) for m in result),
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
    """measure_feature на прямом русском 8 км в 500 м от участка (координаты в градусах
    у экватора, epsg=32630)."""
    lat0 = 0.0
    dlat = 500.0 / 111_320.0
    coords = [(-0.036, lat0 + dlat), (0.036, lat0 + dlat)]
    f = _make("Chord", coords, osm_id=900)
    water.measure_feature(f, site_xy=np.array([0.0, 0.0]), lat=lat0, lon=0.0,
                          epsg=32630, grid=None)


def test_scenario_measure_horseshoe_loop():
    """«U»-петля вокруг участка: ветви в 1 км, участок внутри контура, ratio ~5."""
    m_per_deg = 111_320.0
    pts_xy = []
    for y in np.linspace(1000.0, -1000.0, 21):        # левая ветвь сверху вниз
        pts_xy.append((-500.0, y))
    for x in np.linspace(-500.0, 500.0, 11)[1:]:      # дно
        pts_xy.append((x, -1000.0))
    for y in np.linspace(-1000.0, 1000.0, 21)[1:]:    # правая ветвь снизу вверх
        pts_xy.append((500.0, y))
    coords = [(float(x) / m_per_deg, float(y) / m_per_deg) for x, y in pts_xy]
    f = _make("Horseshoe", coords, osm_id=901)
    water.measure_feature(f, site_xy=np.array([0.0, 0.0]), lat=0.0, lon=0.0,
                          epsg=32630, grid=None)


def test_scenario_measure_hidden_no_tide():
    """Скрытая вода (culvert) без тега tidal и без записи в таблице приливов."""
    coords = [(-0.02, 0.0045), (0.02, 0.0045)]
    f = _make("CulvertR", coords, tags={"tunnel": "culvert", "waterway": "river"}, osm_id=902)
    water.measure_feature(f, site_xy=np.array([0.0, 0.0]), lat=0.0, lon=0.0,
                          epsg=32630, grid=None)


def test_scenario_measure_thames_golden():
    """Темза на эталонной фикстуре Лондон-Сити: берём линию, ближайшую к участку,
    как это делает эталонный тест (README: у Сити bend_kind = bend, петли нет)."""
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
    best = None
    for line in thames:
        pts = water.to_utm(line.coords, epsg) - site_xy
        dist = float(np.hypot(*pts.T).min())
        if best is None or dist < best[0]:
            best = (dist, line)
    water.measure_feature(best[1], site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None)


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
  "REQ-0002#C1": "water._crossings_with_circle пропускает отрезок, у которого ОБА конца лежат вне окружности, а середина — внутри: условие (da-radius)*(db-radius) > 0 отбрасывает такой отрезок, хотя расстояние до начала координат вдоль прямого отрезка выпукло и пересечений с кругом ровно два. Прямое русло 8 км в 500 м от участка даёт 0 пересечений вместо 2.",
  "REQ-0002#C2": "Следствие той же ошибки: для такого русла crossings_2km = 0, и measure_feature уходит в запасной путь a, b = pts[0], pts[-1] — 來水/去水 берутся с концов линии (в 4 км от участка), а не с входа/выхода из круга 2 км, против обещания README «азимуты входа и выхода из круга 2 км»."
}
>>>
