<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 29786, "completion_tokens": 10645, "total_tokens": 40431, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0097904, "allowance": 0.0097904, "tokens": {"input": 29786, "output": 10645, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
          {"match": {"event": "WATER.LOOP", "detail.bend_kind": "loop"}, "min": 0},
          {"match": {"event": "WATER.LOOP", "detail.is_loop": true}, "min": 1},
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
    "text": "Водные врата: если борт не поднялся на 20 м за 3 км, сторона считается упёршейся в предел (capped_sides += 1) и это не должно считаться найденным бортам; ширина в этом случае равна 3 км.",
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
          {"match": {"event": "WATER.MOUTH", "detail.enclosure": {"gte": 0.05}, "detail.enclosure": {"lt": 0.2}, "detail.capped_sides": 0, "detail.closure_confidence": "medium"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Скрытая вода: водоток, скрытый (culvert/covered/underground) на ≥ 0.8 длины, считается невидимым (visible: false); у подземного русла вход и выход могут совпадать (I-07).",
    "source": "README.md «Скрытая вода»; docs/calc/invariants.md I-07",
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
          {"match": {"event": "WATER.FEATURE", "detail.tidal": {"exists": false}, "detail.tidal_source": {"exists": false}, "detail.name": "Unknown Brook"}, "min": 1}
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
    "text": "Направление течения: правило 3 (high) применяется только когда рельеф и OSM согласны (snr ≥ 3); при расхождении — правило 4 с уверенностью low и предупреждением flow_conflict.",
    "source": "README.md таблица воды «Направление течения»; cli._measure_water",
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
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки участка с глазом 2 м; если рельеф в пути выше линии взгляда — не видна.",
    "source": "README.md таблица воды «Видимость ухода воды»",
    "claims": [
      {
        "id": "C1",
        "text": "Холм между участком и выходом воды перекрывает взгляд: outflow_visible false",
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


def prove_water_mouth(args, result):
    if result is None:
        return
    capped = result.get("capped_sides", 0)
    width = result.get("width_m", 0.0)
    hills = (result.get("left_hill_m", 0.0), result.get("right_hill_m", 0.0))
    # REQ-0003: при capped_sides == 1 ширина = найденный борт + 3000 (предел замера)
    width_equals_found_plus_3000 = (
        capped == 1 and abs(width - (min(hills) + 3000.0)) <= 1.0
    ) or (capped == 2 and abs(width - 6000.0) <= 1.0)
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


def test_scenario_loop_outside_site():
    """REQ-0001: петля ratio ≥ 3, участок снаружи кольца — bend_kind не 'loop'."""
    # кольцо радиусом 1200 м с перешейком; участок в 1200 м от центра кольца (вне контура)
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
    # первая шейка: разрыв 200 м при вдоль-русла 2000 м (ratio 10)
    pts += [[x, 0.0] for x in np.linspace(-15000, -13000, 21)]
    pts += [[-12900.0, 300.0], [-12800.0, 0.0]]
    # длинный плавный отрезок
    pts += [[x, 200.0 * math.sin((x + 12800) / 1500)] for x in np.linspace(-12800, -3000, 40)]
    # вторая шейка: разрыв 1500 м при вдоль-русла 1600 м (ratio ~1.07) — минимальный gap
    pts += [[x, 0.0] for x in np.linspace(-3000, -1400, 9)]
    pts += [[x, 0.0] for x in np.linspace(100, 1500, 8)]
    # длинный хвост, чтобы вторая пара имела вдоль-русла ≥ 1.5 км
    pts += [[x, 0.0] for x in np.linspace(1500, 6000, 20)]
    water._detect_loop(np.array(pts))


def test_scenario_mouth_capped_one_side():
    """REQ-0003/0004: долина, где один борт достигается, второй — за пределом 3 км."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # правый борт (x>0) поднимается на 30 м на 1 км; левый — только 10 м за все 3.5 км
    z = 100.0 + np.where(xx > 0, np.minimum(xx / 1000.0, 1.0) * 30.0, np.abs(xx) / 350.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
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
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_low_enclosure():
    """REQ-0004 C2: пологие борта, enclosure < 0.05, уверенность low без упора."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # борта поднимаются на 25 м к 2.5 км: enclosure ≈ 25/2500 = 0.01
    z = 100.0 + np.minimum(np.abs(xx) / 2500.0, 1.0) * 25.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_hidden_share_visible():
    """REQ-0005: река на 90% в трубе — visible false."""
    covered = make("Culverted Brook", [(-0.10, 51.50), (-0.0982, 51.50)],
                   tags={"tunnel": "culvert"}, osm_id=101)
    open_part = make("Culverted Brook", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=102)
    merged = water.merge_by_name([covered, open_part])
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.099,
                          epsg=32630, grid=None)


def test_scenario_tidal_null_no_data():
    """REQ-0007: без тега tidal и без записи в таблице — tidal null."""
    river = make("Unknown Brook", [(-0.101, 51.50), (-0.099, 51.50)], osm_id=201)
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    water.measure_feature(river, site_xy=site, lat=51.50, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_merge_head_piece():
    """REQ-0006: кусок примыкает к НАЧАЛУ самой длинной линии — должен склеиться в одну."""
    head = make("R", [(-0.1010, 51.50), (-0.1000, 51.50)], osm_id=301)   # перед длинным
    main = make("R", [(-0.1000, 51.50), (-0.0980, 51.50)], osm_id=302)   # самый длинный
    tail = make("R", [(-0.0979, 51.50), (-0.0970, 51.50)], osm_id=303)
    water.merge_by_name([main, head, tail])


def test_scenario_flow_rules():
    """REQ-0009: правило 3 при согласии, правило 4 при конфликте OSM и рельефа."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 200, 50.0
    ys = (np.arange(n) + 0.5) * res
    z = np.tile((ys / 1000.0) * 10.0, (n, 1)).astype("float32")   # подъём к северу
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    # русло вдоль оси Y: OSM-порядок «к концу» = к северу = вверх по склону → конфликт
    up = make("Conf River", [(0.0, 51.499), (0.0, 51.509)], osm_id=401)
    site_lonlat = water.to_utm([(0.0, 51.50)], 32630)[0]
    # пересчёт: русло в локальных координатах вокруг участка
    pts = water.to_utm(up.coords, 32630) - site
    # согласие: русло, нарисованное к югу (вниз по склону)
    down = make("Agree River", [(0.0002, 51.509), (0.0002, 51.499)], osm_id=402)
    for f in (up, down):
        water.measure_feature(f, site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=g)


def test_scenario_outflow_blocked():
    """REQ-0010: холм между участком и выходом воды — outflow_visible false."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = np.full_like(xx, 100.0, dtype="float32")
    z += (np.exp(-((xx - 2000.0) ** 2) / (2 * 300.0 ** 2)) * 60.0).astype("float32")
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    river = make("Blocked River", [(0.0, 51.4999), (0.0, 51.5099)], osm_id=501)
    water.measure_feature(river, site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=g)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "measure_feature ставит bend_kind='loop' по loop_raw['is_loop'] (ratio≥3, поворот≥180°, площадь), не проверяя, что участок внутри контура. README требует петлю только при ratio ≥ 3 И site_inside. Поле site_inside в loop-словаре вообще отсутствует — вместо него site_position ('inside'/'outside_convex'/'outside_concave'), поэтому golden-проверка loop.site_inside всегда видит False.",
  "REQ-0001#C2": "В словаре петли нет поля site_inside, обещанного README и читаемого tests/test_golden.py ((metric.loop or {}).get('site_inside')). Есть только site_position.",
  "REQ-0002#C1": "_detect_loop выбирает пару с максимальным ratio (candidates.sort по -ratio, fallback — candidates[0]), а не с минимальным разрывом. README обещает «минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км»: шейка с малым gap, но малым ratio проигрывает дальней паре с большим ratio, и сообщаемый gap_m не минимальный.",
  "REQ-0006#C1": "merge_by_name пришивает куски только к хвосту цепочки (tail = chain[-1]); кусок, примыкающий к НАЧАЛУ самого длинного куска, никогда не присоединяется — река распадается на две линии, и «ближайшая река» снова может оказаться случайным куском, что README называет причиной склейки."
}
>>>
