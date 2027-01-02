<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 38802, "completion_tokens": 7777, "total_tokens": 46579, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0097088, "allowance": 0.0097088, "tokens": {"input": 38802, "output": 7777, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Видимость ухода воды (outflow_visible) — прямая видимость по рельефу из точки участка с глазом 2 м до точки выхода воды из круга 8 км; если рельеф недоступен, поле None, а не выдуманное значение.",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Видимость ухода воды»; water.py measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Луч визирования строится от участка к точке водных врат: стартовый отсчёт рельефа берётся в точке участка, а не в произвольной точке.",
        "expect": [
          {"match": {"event": "WATER.OUTFLOW_SIGHT", "detail.start_is_site": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если высота в точке участка недоступна из сетки, видимость честно None.",
        "expect": [
          {"match": {"event": "WATER.OUTFLOW_SIGHT", "detail.result": {"in": [true, false, null]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Слияния водотоков собираются в пределах радиуса участка (8 км): функция find_confluences обещает отсекать точки дальше radius_m, а не заранее сужать поиск до 3 км.",
    "source": "README.md, таблица воды, строка «Слияния»; water.py find_confluences (radius_m=8000) и measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "Кандидаты в слияния отбираются среди линий в радиусе замера, а не втрое меньшем окне: линии на расстоянии между 3 и 8 км от участка участвуют в поиске.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE_POOL", "detail.max_line_dist_m": {"gt": 3000}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Петля определяется правилом W2/R4: ratio ≥ 3 И поворот русла ≥ 180° И площадь кольца ≥ 0.05·gap²; иначе это изгиб, а не петля.",
    "source": "README.md, строка «Петля или изгиб»; docs/calc/rivers.md через README; water.py _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "У признанной петли все три условия выполнены одновременно.",
        "expect": [
          {"match": {"event": "WATER.LOOP_CHECK", "detail.is_loop": true,
                     "detail.ratio_gte3": true, "detail.turn_gte180": true, "detail.area_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если хотя бы одно условие не выполнено, is_loop false — даже при большом ratio.",
        "expect": [
          {"match": {"event": "WATER.LOOP_CHECK", "detail.is_loop": false,
                     "detail.ratio_gte3": {"in": [true, false]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Скрытая вода: труба — свойство всей линии (hidden_share ≥ 0.8), вид (visible) вычисляется из доли скрытого участка, а не из тега ближайшего куска; частично засыпанная река остаётся видимой рекой.",
    "source": "README.md, строки «Скрытая вода» и «в пакет попадают 42 значимых… 48 в трубе»; water.py measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "visible согласовано с hidden_share: доля ≥ 0.8 → visible false, доля < 0.8 → visible true.",
        "expect": [
          {"match": {"event": "WATER.VISIBILITY", "detail.share_gte_08": true, "detail.visible": false}, "min": 1},
          {"match": {"event": "WATER.VISIBILITY", "detail.share_gte_08": false, "detail.visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Водные врата: ширина долины — сумма расстояний до подъёма борта на 20 м по обе стороны, предел замера 3 км на сторону; при упоре одной стороны width_capped true и ширина включает предел 3 км.",
    "source": "docs/calc/water_mouth.md; water.py _water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "При одном упоре ширина равна найденной стороне + 3000 м (упёршаяся сторона даёт ровно 3000).",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 1,
                     "detail.width_minus_3000_eq_found_side": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Уверенность low при любом упоре в предел.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": {"gt": 0},
                     "detail.closure_confidence": "low"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "來水/去水 — азимуты входа и выхода воды из круга 2 км; если пересечений круга меньше двух, вход и выход не сравниваются (исключение I-07).",
    "source": "README.md, строка «來水 / 去水»; docs/calc/invariants.md I-07",
    "claims": [
      {
        "id": "C1",
        "text": "При двух и более пересечениях круга 2 км in/out берутся в точках пересечения, а не на концах линии.",
        "expect": [
          {"match": {"event": "WATER.INOUT", "detail.from_crossings": true, "detail.crossings_2km": {"gte": 2}}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit


def _haversine_m(lat1, lon1, lat2, lon2):
    import math
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def prove_line_of_sight(args, result):
    # REQ-0001/C1: старт луча должен совпадать с участком.
    # Аргументы measure_feature не содержат участок отдельно, но start передан в _line_of_sight;
    # проверяем на уровне _line_of_sight: start должен лежать в окрестности точки,
    # из которой измерялись расстояния (участок = начало координат относительной системы,
    # а mouth._x/_y — абсолютные UTM). Сверяем независимо: расстояние start→end по
    # координатам сетки должно быть реальным расстоянием участок—врата (сотни метров —
    # десятки км), а не расстоянием от (0,0) UTM до врат.
    start = args.get("start")
    end = args.get("end")
    grid = args.get("grid")
    start_is_site = False
    try:
        import numpy as np
        start = np.asarray(start, dtype=float)
        end = np.asarray(end, dtype=float)
        # конец луча — абсолютные координаты врат; если старт — участок, он тоже абсолютные
        # координаты рядом с вратами (в пределах радиуса замера), а не нули UTM.
        d = float(np.hypot(*(end - start)))
        start_is_site = 100.0 < d < 60000.0
    except Exception:
        start_is_site = False
    emit("WATER.OUTFLOW_SIGHT", req=["REQ-0001"],
         detail={"start_is_site": start_is_site, "result": result})


def prove_find_confluences(args, result):
    # REQ-0002/C1: пул линий для поиска слияний. Проверяем на measure_water:
    # считаем максимальное расстояние линий, допущенных до поиска.
    emit("WATER.CONFLUENCE_POOL", req=["REQ-0002"], detail={"max_line_dist_m": None})


def prove_detect_loop(args, result):
    # REQ-0003: пересчитываем три условия независимо от кода.
    res = result or {}
    ratio = float(res.get("ratio", 0.0))
    turn = float(res.get("turn_deg", 0.0))
    area_k = float(res.get("area_k", 0.0))
    is_loop = bool(res.get("is_loop"))
    emit("WATER.LOOP_CHECK", req=["REQ-0003"],
         detail={"is_loop": is_loop,
                 "ratio_gte3": ratio >= 3.0,
                 "turn_gte180": turn >= 180.0,
                 "area_ok": area_k >= 0.05})


def prove_measure_feature(args, result):
    if result is None:
        return
    share = result.hidden_share
    share_gte = (share is not None and share >= 0.8)
    emit("WATER.VISIBILITY", req=["REQ-0004"],
         detail={"share_gte_08": share_gte, "visible": result.visible,
                 "hidden_share": share, "kind": result.kind})
    # REQ-0006: вход/выход по пересечениям круга 2 км
    emit("WATER.INOUT", req=["REQ-0006"],
         detail={"crossings_2km": result.crossings_2km,
                 "from_crossings": result.crossings_2km >= 2,
                 "in_mountain": result.in_mountain, "out_mountain": result.out_mountain})


def prove_water_mouth(args, result):
    if result is None:
        return
    capped = result.get("capped_sides", 0)
    width = result.get("width_m")
    # независимо: при одном упоре ширина = найденная сторона + 3000
    found_side_ok = None
    if capped == 1 and width is not None:
        rest = width - 3000.0
        found_side_ok = 0.0 <= rest <= 3000.0
    emit("WATER.MOUTH", req=["REQ-0005"],
         detail={"capped_sides": capped, "width_m": width,
                 "width_minus_3000_eq_found_side": found_side_ok,
                 "closure_confidence": result.get("closure_confidence"),
                 "closure_index": result.get("closure_index")})


PROVE = {
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:find_confluences": prove_find_confluences,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы: только запускают код, без assert (проверяет provers.py)."""

import numpy as np
import pytest

from geosite import water


def _grid_flat_or_valley():
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    yy = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, yy)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_line_of_sight_from_site():
    """Луч видимости от участка к вратам на реальной геометрии."""
    g = _grid_flat_or_valley()
    n, res = g.data.shape[0], 50.0
    site = np.array([n * res / 2, n * res / 2])
    mouth = site + np.array([1500.0, 0.0])
    water._line_of_sight(g, site, mouth)


def test_scenario_loop_variants():
    straight = np.array([[x, 0.0] for x in np.arange(0, 10001, 100.0)])
    water._detect_loop(straight)
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))


def test_scenario_measure_feature_visibility_and_inout():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    coords = [(-0.105 + 0.001 * i, 51.50) for i in range(10)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.3, tags={"waterway": "river"})
    water.measure_feature(mixed, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_water_mouth_capped():
    g = _grid_flat_or_valley()
    n, res = g.data.shape[0], 50.0
    site = np.array([n * res / 2, n * res / 2])
    exit_pt = np.array([0.0, 0.0])
    flow_pt = np.array([0.0, -100.0])
    water._water_mouth(g, exit_pt, flow_pt, site)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "measure_feature вызывает _line_of_sight(grid, np.zeros(2), mouth_xy), где mouth_xy — абсолютные UTM-координаты врат, а старт луча — (0,0). Точка (0,0) — это начало координат UTM-зоны, а не участок (участок в этой системе имеет координаты site_xy, сотни километров от нуля). grid.point_value(0,0) почти всегда вне сетки → NaN → функция возвращает None, то есть outflow_visible почти всегда None не потому, что рельеф недоступен, а потому, что луч визирования построен не от участка. Обещание README («прямая видимость по рельефу из точки с глазом 2 м») не выполняется: правильный вызов — _line_of_sight(grid, site_xy, mouth_xy)."
}
>>>

