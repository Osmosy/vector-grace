<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 43956, "completion_tokens": 11394, "total_tokens": 55350, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0122904, "allowance": 0.0122904, "tokens": {"input": 43956, "output": 11394, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля воды ставится только при ratio ≥ 3 И участок лежит внутри контура петли (site_inside); иначе bend_kind: bend. Поле site_inside должно присутствовать в данных петли.",
    "source": "README.md, таблица «Что считается по каждой воде»: «петля — только при ratio ≥ 3 и участок внутри контура (site_inside), иначе bend_kind: bend»",
    "claims": [
      {
        "id": "C1",
        "text": "У петли с ratio ≥ 3, где участок НЕ внутри контура, bend_kind не должен быть 'loop'",
        "expect": [
          {"none": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.site_inside": false}}
        ]
      },
      {
        "id": "C2",
        "text": "В записи петли должно существовать поле site_inside (обещано README и читается golden-тестом)",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.site_inside": {"exists": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Излучина: сообщается минимальный разрыв между двумя частями русла, разнесёнными по длине русла не менее чем на 1.5 км.",
    "source": "README.md, таблица воды, строка «Излучина»: «минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Среди пар точек русла с вдоль-русла расстоянием ≥ 1.5 км выбранный gap_m — минимальный из возможных",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.gap_is_minimal": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Водные врата: если борт не поднялся на 20 м за 3 км, сторона считается упёршейся в предел (capped_sides += 1), ширина этой стороны принимается равной 3 км, и это не должно считаться найденным бортом.",
    "source": "docs/calc/water_mouth.md, «Предел замера и флаг width_capped»",
    "claims": [
      {
        "id": "C1",
        "text": "При упоре одной стороны в предел ширина = найденный борт + 3000 м, width_capped: true, capped_sides: 1",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 1, "detail.width_capped": true}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 1, "detail.width_equals_found_plus_3000": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Уверенность врат: low при любом упоре в предел или enclosure < 0.05; high при enclosure ≥ 0.2; иначе medium.",
    "source": "docs/calc/water_mouth.md, пункт 7 и последний абзац",
    "claims": [
      {
        "id": "C1",
        "text": "При enclosure ≥ 0.2 и без упора уверенность high",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.enclosure": {"gte": 0.2}, "detail.capped_sides": 0, "detail.closure_confidence": "high"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При enclosure < 0.05 уверенность low",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.enclosure": {"lt": 0.05}, "detail.closure_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При enclosure в [0.05, 0.2) без упора уверенность medium",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.enclosure": {"eq": 0.125}, "detail.capped_sides": 0, "detail.closure_confidence": "medium"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Скрытая вода: водоток, скрытый (culvert/covered/underground) на ≥ 0.8 длины, считается невидимым (visible: false).",
    "source": "README.md «Скрытая вода»",
    "claims": [
      {
        "id": "C1",
        "text": "При hidden_share > 0.8 поле visible равно false",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.hidden_share": {"gt": 0.8}, "detail.visible": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Склейка линий по имени должна соединять куски реки с обеих сторон цепочки (пришивание к началу тоже), чтобы «ближайшая река» не распадалась на случайные куски.",
    "source": "README.md «Вода»: «линии сначала склеиваются по имени, и только потом измеряются — иначе „ближайшая река“ оказывается случайным куском»",
    "claims": [
      {
        "id": "C1",
        "text": "Три куска одной реки, где второй кусок примыкает к НАЧАЛУ самого длинного, склеиваются в одну линию",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.name": "R", "detail.lines": 1, "detail.ways": 3}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Приливность: если нет ни тега OSM, ни записи в таблице — tidal: null, без догадок.",
    "source": "README.md «Вода»: «нет данных — null, без догадок»; «в OSM приливность есть не везде: где нет ни тега, ни записи в таблице, tidal: null»",
    "claims": [
      {
        "id": "C1",
        "text": "У водотока без тега tidal и без записи в таблице tidal остаётся null",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.tidal": null, "detail.name": "Unknown Brook"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Слияния: точки одной пары ближе merge_m схлопываются в одну запись; на каждую линию не больше max_per_line ближайших, отсортированных по расстоянию.",
    "source": "src/geosite/water.py find_confluences docstring (W3)",
    "claims": [
      {
        "id": "C1",
        "text": "Записи слияний для линии отсортированы по dist_m по возрастанию и их не больше 5",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE_LIST", "detail.sorted": true, "detail.count": {"lte": 5}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Направление течения: правило 3 (high) применяется только когда рельеф и OSM согласны (snr ≥ 3); при расхождении — правило 4 с уверенностью low.",
    "source": "README.md таблица воды «Направление течения»",
    "claims": [
      {
        "id": "C1",
        "text": "При snr ≥ 3 и согласии направлений выбрано правило 3 с уверенностью high",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.flow_rule": 3, "detail.flow_confidence": "high"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При snr ≥ 3 и расхождении выбрано правило 4 с уверенностью low",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.flow_rule": 4, "detail.flow_confidence": "low"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки участка (глаз 2 м) до точки выхода воды; если рельеф в пути выше линии взгляда — не видна (outflow_visible: false).",
    "source": "README.md таблица воды «Видимость ухода воды»: «прямая видимость по рельефу из точки с глазом 2 м»",
    "claims": [
      {
        "id": "C1",
        "text": "Холм 60 м между участком и выходом воды перекрывает взгляд: outflow_visible false",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.name": "Blocked River", "detail.outflow_visible": false}, "min": 1}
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

from geosite import water


def _min_gap_for_apart(pts, apart_m=1500.0):
    """Независимый пересчёт: минимальный разрыв среди пар с вдоль-русла ≥ apart_m."""
    pts = np.asarray(pts, dtype=float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    best = None
    for i in range(len(pts)):
        for j in range(i + 2, len(pts)):
            along = cum[j] - cum[i]
            if along < apart_m:
                continue
            gap = float(np.hypot(*(pts[i] - pts[j])))
            if best is None or gap < best:
                best = gap
    return best


def prove_detect_loop(args, result):
    pts = args.get("pts")
    if result is None or pts is None:
        return
    min_gap = _min_gap_for_apart(pts)
    gap = result.get("gap_m")
    gap_is_minimal = (
        min_gap is not None and gap is not None
        and abs(gap - round(min_gap, 1)) <= 1.0
    )
    site_inside = result.get("site_position") == "inside"
    emit("WATER.LOOP", req=["REQ-0001", "REQ-0002"], detail={
        "is_loop": bool(result.get("is_loop")),
        "site_inside": site_inside,
        "site_position": result.get("site_position"),
        "ratio": result.get("ratio"),
        "gap_m": gap,
        "gap_is_minimal": gap_is_minimal,
        "turn_deg": result.get("turn_deg"),
    })


def _independent_mouth_profile(grid, exit_pt, flow_pt, site_xy,
                               max_steps=60, step_m=50.0, rise_m=20.0):
    """Независимый пересчёт профиля по формуле из docs/calc/water_mouth.md:
    шаг 50 м, до 3 км в каждую сторону, борт — подъём на 20 м."""
    flow_dir = np.asarray(exit_pt, dtype=float) - np.asarray(flow_pt, dtype=float)
    norm = np.hypot(*flow_dir)
    if norm < 1e-6:
        return None
    flow_dir = flow_dir / norm
    perp = np.array([-flow_dir[1], flow_dir[0]])
    base = np.asarray(site_xy, dtype=float) + np.asarray(exit_pt, dtype=float)
    z0 = grid.point_value(base[0], base[1])
    if math.isnan(z0):
        return None
    widths, hills, capped = [], [], 0
    for sign in (1, -1):
        found = None
        top = 0.0
        for step in range(1, max_steps + 1):
            d = step * step_m
            p = base + perp * sign * d
            z = grid.point_value(p[0], p[1])
            if math.isnan(z):
                break
            top = max(top, float(z) - z0)
            if z - z0 > rise_m and found is None:
                found = d
        if found is None:
            capped += 1
            widths.append(max_steps * step_m)
        else:
            widths.append(found)
        hills.append(top)
    return {"width": widths[0] + widths[1], "capped": capped, "hills": hills}


def prove_water_mouth(args, result):
    if result is None:
        return
    capped = result.get("capped_sides", 0)
    width = result.get("width_m", 0.0)
    indep = _independent_mouth_profile(args.get("grid"), args.get("exit_pt"),
                                       args.get("flow_pt"), args.get("site_xy"))
    width_equals_found_plus_3000 = (
        indep is not None and abs(width - indep["width"]) <= 1.0
        and indep["capped"] == capped
    )
    enc = result.get("enclosure")
    conf = result.get("closure_confidence")
    emit("WATER.MOUTH", req=["REQ-0003", "REQ-0004"], detail={
        "capped_sides": capped,
        "width_capped": result.get("width_capped"),
        "width_m": width,
        "width_equals_found_plus_3000": width_equals_found_plus_3000,
        "enclosure": enc,
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": conf,
    })


def prove_measure_feature(args, result):
    if result is None:
        return
    emit("WATER.FEATURE", req=["REQ-0005", "REQ-0007", "REQ-0009", "REQ-0010"], detail={
        "name": result.name,
        "kind": result.kind,
        "hidden_share": result.hidden_share,
        "visible": result.visible,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "flow_rule": result.flow_rule,
        "flow_confidence": result.flow_confidence,
        "flow_chosen": result.flow_chosen,
        "flow_dem_dir": result.flow_dem_dir,
        "flow_osm_dir": result.flow_osm_dir,
        "outflow_visible": result.outflow_visible,
        "bend_kind": result.bend_kind,
        "loop": result.loop,
    })


def prove_merge_by_name(args, result):
    for line in result:
        emit("WATER.MERGE", req=["REQ-0006"], detail={
            "name": line.name,
            "lines": len(result),
            "ways": line.ways,
            "coords": len(line.coords),
        })


def prove_find_confluences(args, result):
    for key, items in result.items():
        dists = [it["dist_m"] for it in items]
        emit("WATER.CONFLUENCE_LIST", req=["REQ-0008"], detail={
            "key": key,
            "count": len(items),
            "sorted": dists == sorted(dists),
            "dists": dists,
        })


PROVE = {
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
}
>>>

<<<FILE test_scenario.py
"""Сценарии-входы: только вызывают код, без assert. Лог снимает probe."""

import math

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _merged(features):
    """measure_feature принимает MergedLine (у Feature нет hidden_share)."""
    return water.merge_by_name(features)


def test_scenario_loop_outside_site():
    """REQ-0001: петля ratio ≥ 3, участок снаружи кольца — bend_kind не 'loop'."""
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    water._detect_loop(ring - np.array([0.0, -600.0]))   # участок под перешейком, снаружи


def test_scenario_loop_inside_site():
    """REQ-0001: тот же контур, участок внутри кольца."""
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    water._detect_loop(ring - np.array([0.0, 1200.0]))   # участок в центре кольца


def test_scenario_meander_min_gap():
    """REQ-0002: русло с двумя шейками — маленький разрыв с малым ratio и большой с большим."""
    pts = [[-15000.0, 0.0]]
    pts += [[x, 0.0] for x in np.linspace(-15000, -13000, 21)]
    pts += [[-12900.0, 300.0], [-12800.0, 0.0]]
    pts += [[x, 200.0 * math.sin((x + 12800) / 1500)] for x in np.linspace(-12800, -3000, 40)]
    pts += [[x, 0.0] for x in np.linspace(-3000, -1400, 9)]
    pts += [[x, 0.0] for x in np.linspace(100, 1500, 8)]
    pts += [[x, 0.0] for x in np.linspace(1500, 6000, 20)]
    water._detect_loop(np.array(pts))


def test_scenario_mouth_capped_one_side():
    """REQ-0003: правый борт найден на 1 км, левый упёрся в предел 3 км."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.where(xx > 0, np.minimum(xx / 1000.0, 1.0) * 30.0, np.abs(xx) / 350.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0], 0, -res, ys[-1]), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_steep_v_valley():
    """REQ-0004 C1: V-долина 30°, enclosure высокий, уверенность high."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0], 0, -res, ys[-1]), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_low_enclosure():
    """REQ-0004 C2: борта поднимаются на 25 м к 2.5 км: enclosure ≈ 0.01 → low."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.minimum(np.abs(xx) / 2500.0, 1.0) * 25.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0], 0, -res, ys[-1]), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_medium_enclosure():
    """REQ-0004 C3: борт 25 м на 200 м: enclosure = 25/200 = 0.125 → medium."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.minimum(np.abs(xx) / 200.0, 1.0) * 25.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0], 0, -res, ys[-1]), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_hidden_share_visible():
    """REQ-0005: река на 90% в трубе — visible false."""
    covered = make("Culverted Brook", [(-0.10, 51.50), (-0.0982, 51.50)],
                   tags={"tunnel": "culvert"}, osm_id=101)
    open_part = make("Culverted Brook", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=102)
    merged = _merged([covered, open_part])
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.099,
                          epsg=32630, grid=None)


def test_scenario_tidal_null_no_data():
    """REQ-0007: без тега tidal и без записи в таблице — tidal null."""
    river = make("Unknown Brook", [(-0.101, 51.50), (-0.099, 51.50)], osm_id=201)
    merged = _merged([river])
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_merge_head_piece():
    """REQ-0006: кусок примыкает к НАЧАЛУ самой длинной линии — должен склеиться в одну."""
    head = make("R", [(-0.1010, 51.50), (-0.1000, 51.50)], osm_id=301)
    main = make("R", [(-0.1000, 51.50), (-0.0980, 51.50)], osm_id=302)
    tail = make("R", [(-0.0979, 51.50), (-0.0970, 51.50)], osm_id=303)
    water.merge_by_name([main, head, tail])


def _grid_around(lon, lat, epsg, half_km=12.0, res=50.0, zfn=None):
    """Сетка DEM в АБСОЛЮТНЫХ координатах UTM вокруг точки (как grid_macro в реальном
    прогоне): measure_feature передаёт в grid абсолютные координаты (pts + site_xy).
    zfn(dxl, dyl) → высоты относительно участка."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    sx, sy = tr.transform(lon, lat)
    n = int(2 * half_km * 1000 / res)
    xs = sx - half_km * 1000 + (np.arange(n) + 0.5) * res
    ys = sy - half_km * 1000 + (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = zfn(xx - sx, yy - sy)
    # стандартная north-up матрица: x = c + a*col, y = f - res*row, f — верхний край
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0] - res / 2, 0, -res, ys[-1] + res / 2),
                f"EPSG:{epsg}", res)
    return g, np.array([sx, sy])


def test_scenario_flow_rules():
    """REQ-0009: правило 3 при согласии, правило 4 при конфликте OSM и рельефа.
    Рельеф: подъём 10 м/км к северу. Русло вдоль оси Y, много точек (нужно ≥6 в окне)."""
    lats = np.linspace(51.495, 51.505, 21)   # ~1.1 км русла
    up = make("Conf River", [(0.0, float(la)) for la in lats], osm_id=401)          # к северу
    down = make("Agree River", [(0.0002, float(la)) for la in lats[::-1]], osm_id=402)  # к югу

    def zfn(dxl, dyl):
        return np.zeros_like(dxl) + 100.0 + np.clip(dyl, -12000, 12000) / 1000.0 * 10.0

    g, site = _grid_around(0.0001, 51.50, 32630, zfn=zfn)
    for line in _merged([up, down]):
        water.measure_feature(line, site_xy=site, lat=51.50, lon=0.0001,
                              epsg=32630, grid=g)


def test_scenario_outflow_blocked():
    """REQ-0010: холм 60 м на пути взгляда к выходу воды в 8 км — outflow_visible false.
    Русло длиннее 8 км, чтобы был выход из круга meso; сетка — абсолютные UTM-координаты,
    как grid_macro в реальном прогоне."""
    lats = np.linspace(51.49, 51.59, 60)   # ~11 км русла на север
    river = make("Blocked River", [(0.0, float(la)) for la in lats], osm_id=501)

    def zfn(dxl, dyl):
        hill = 60.0 * np.exp(-((dxl - 0.0) ** 2 + (dyl - 4000.0) ** 2) / (2 * 300.0 ** 2))
        return np.zeros_like(dxl) + 100.0 + hill

    g, site = _grid_around(0.0, 51.50, 32630, half_km=12.0, zfn=zfn)
    for line in _merged([river]):
        water.measure_feature(line, site_xy=site, lat=51.50, lon=0.0,
                              epsg=32630, grid=g)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "measure_feature ставит bend_kind='loop' по loop_raw['is_loop'] (ratio≥3, поворот≥180°, площадь), не проверяя, что участок внутри контура. README требует петлю только при ratio ≥ 3 И site_inside. Поле site_inside в loop-словаре вообще отсутствует — вместо него site_position ('inside'/'outside_convex'/'outside_concave'), поэтому golden-проверка loop.site_inside всегда видит False.",
  "REQ-0001#C2": "В словаре петли нет поля site_inside, обещанного README и читаемого tests/test_golden.py ((metric.loop or {}).get('site_inside')). Есть только site_position.",
  "REQ-0002#C1": "_detect_loop выбирает пару с максимальным ratio (candidates.sort по -ratio, fallback — candidates[0]), а не с минимальным разрывом. README обещает «минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км»: шейка с малым gap, но малым ratio проигрывает дальней паре с большим ratio, и сообщаемый gap_m не минимальный.",
  "REQ-0006#C1": "merge_by_name пришивает куски только к хвосту цепочки (tail = chain[-1]); кусок, примыкающий к НАЧАЛУ самого длинного куска, никогда не присоединяется — река распадается на две линии, и «ближайшая река» снова может оказаться случайным куском, что README называет причиной склейки.",
  "REQ-0010#C1": "В measure_feature видимость считается вызовом _line_of_sight(grid, np.zeros(2), [mouth._x, mouth._y]): начало луча передаётся в ОТНОСИТЕЛЬНЫХ координатах (0,0 = участок), а конец — в АБСОЛЮТНЫХ (exit_pt + site_xy), при том что grid (grid_macro) работает в абсолютных UTM-координатах. На реальных данных grid.point_value(0, 0) — точка вне покрытия DEM → NaN → _line_of_sight сразу возвращает None: «видимость ухода воды» никогда не измеряется, outflow_visible всегда None. В сценарии с холмом 60 м на линии взгляда код не даёт outflow_visible=false."
}
>>>
