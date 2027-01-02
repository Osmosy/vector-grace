<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 23846, "completion_tokens": 8559, "total_tokens": 32405, "prompt_tokens_details": {"cached_tokens": 19040}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0055716, "allowance": 0.0055716, "tokens": {"input": 4806, "output": 8559, "reasoning": 4096, "cache_read": 19040, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Главный участок HydroRIVERS у точки выбирается не «ближайший», а по правилу: наибольший ORD_STRA, при равенстве — наибольший DIS_AV_CMS; в выбор главного участка попадают только участки в радиусе 2 км (фильтр радиуса — в reaches_within, site_reach выбирает среди уже отфильтрованных); расстояние до выбранного участка публикуется в distance_m (docs/calc/hydro.md «Почему не ближайший участок», «Проверенные значения»).",
    "source": "docs/calc/hydro.md + docstring hydro.site_reach / hydro.reaches_within",
    "claims": [
      {
        "id": "C1",
        "text": "При вызове site_reach с участками, где ближайший — ручей (порядок 1, расход 0.18), а Темза дальше (порядок 5, расход 89.9), выбирается Темза: order=5, discharge=89.9, distance_m равен расстоянию до неё, а не до ручья.",
        "expect": [
          {"match": {"event": "HYDRO.SITE_REACH", "detail.order": {"eq": 5}, "detail.discharge_m3s": {"eq": 89.9}, "detail.distance_m": {"eq": 380.0}, "detail.nearest_distance_m": {"eq": 120.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При равенстве ORD_STRA выбирается участок с наибольшим DIS_AV_CMS.",
        "expect": [
          {"match": {"event": "HYDRO.SITE_REACH", "detail.order": {"eq": 5}, "detail.discharge_m3s": {"eq": 200.0}, "detail.hyriv_id": {"eq": 2}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "reaches_within возвращает только участки не дальше max_km (2 км): участок, чей bbox попадает в окно, но геометрия которого лежит дальше 2 км от точки, в выдачу не попадает; участок в радиусе — попадает с полным набором полей.",
        "expect": [
          {"match": {"event": "HYDRO.REACHES_WITHIN", "detail.order": {"eq": 8}, "detail.distance_m": {"lte": 2000.0}, "detail.discharge_m3s": {"eq": 2807.0}}, "min": 1},
          {"none": {"event": "HYDRO.REACHES_WITHIN", "detail.order": {"eq": 9}}},
          {"none": {"event": "HYDRO.REACHES_WITHIN", "detail.distance_m": {"gt": 2000.0}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Порядок и расход присваиваются только той воде у участка, вдоль которой реально идёт участок HydroRIVERS: не дальше 1 км от точки, и не меньше 60 % точек участка HydroRIVERS лежат в 400 м от её русла; совпадение считается от участка HydroRIVERS к реке (docs/calc/hydro.md «Почему порядок ставится не каждой воде», docstring hydro.assign).",
    "source": "docs/calc/hydro.md, hydro.assign",
    "claims": [
      {
        "id": "C1",
        "text": "Река, вдоль которой идут точки участка HydroRIVERS (доля точек в 400 м ≥ 0.6), получает order и discharge; река в стороне и водоём (док) — не получают.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": {"eq": "Thames"}, "detail.order": {"eq": 5}, "detail.discharge_m3s": {"eq": 89.9}, "detail.agree_share": {"gte": 0.6}}, "min": 1},
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": {"eq": "Fleet"}, "detail.order": {"exists": false}}, "min": 1},
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": {"eq": "Dock"}, "detail.order": {"exists": false}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если ни одна вода у участка не совпала с участком HydroRIVERS по геометрии, порядок никому не присваивается и пишется предупреждение с упоминанием site.hydro.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.warning_mentions_site_hydro": {"eq": true}, "detail.any_assigned": {"eq": false}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Вода дальше 1 км от точки не получает порядок, даже если её русло совпадает с участком HydroRIVERS.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": {"eq": "Far"}, "detail.order": {"exists": false}, "detail.warning_mentions_site_hydro": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Совпадение считается от участка HydroRIVERS к реке: короткий участок HydroRIVERS (3 точки), целиком лежащий вдоль длинного русла OSM, даёт долю ≥ 0.6, а не малую долю от длины русла.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": {"eq": "LongRiver"}, "detail.order": {"eq": 7}, "detail.agree_share": {"gte": 0.6}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Если участок HydroRIVERS есть, но совпадение проверить нечем (нет точек участка), пишется предупреждение и порядок не присваивается.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.warning_mentions_site_hydro": {"eq": true}, "detail.any_assigned": {"eq": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Расстояние от точки до участка HydroRIVERS — расстояние до ломаной (русла) в метрах, включая перпендикуляр к отрезку, а не до вершин (hydro._distance_m).",
    "source": "hydro._distance_m, hydro.nearest",
    "claims": [
      {
        "id": "C1",
        "text": "Точка в ~500 м сбоку от середины 20-километрового отрезка даёт расстояние ~500 м, а не ~10 км до вершин.",
        "expect": [
          {"match": {"event": "HYDRO.DIST", "detail.d": {"gt": 450.0, "lt": 550.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Смещение по широте на 0.01° даёт ~1105 м, то есть результат в метрах, а не в градусах.",
        "expect": [
          {"match": {"event": "HYDRO.DIST", "detail.d": {"gt": 1090.0, "lt": 1120.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Если участка HydroRIVERS в радиусе нет, порядок не определяется, и пишется предупреждение с упоминанием HydroRIVERS; подстановки «ближайшей реке» нет (docs/calc/hydro.md «Если совпадения нет — порядок остаётся null»).",
    "source": "docs/calc/hydro.md, hydro.assign",
    "claims": [
      {
        "id": "C1",
        "text": "assign с reach=None оставляет order=None у воды и пишет предупреждение, упоминающее HydroRIVERS.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.name": {"eq": "Thames"}, "detail.order": {"exists": false}, "detail.warning_mentions_hydrorivers": {"eq": true}}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
import numpy as np

from probe import emit


def _mentions(text, word):
    return word.lower() in (text or "").lower()


def prove_site_reach(args, result):
    if result is None:
        emit("HYDRO.SITE_REACH", req=["REQ-0001"], detail={})
        return
    reaches = args.get("reaches")
    nearest_distance = None
    if reaches:
        nearest_distance = min(r.get("distance_m", float("inf")) for r in reaches)
    emit(
        "HYDRO.SITE_REACH",
        req=["REQ-0001"],
        detail={
            "order": result.get("order"),
            "discharge_m3s": result.get("discharge_m3s"),
            "distance_m": result.get("distance_m"),
            "hyriv_id": result.get("hyriv_id"),
            "nearest_distance_m": nearest_distance,
        },
    )


def prove_reaches_within(args, result):
    for item in result or []:
        detail = {"distance_m": item.get("distance_m")}
        if item.get("ORD_STRA") is not None:
            detail["order"] = item.get("ORD_STRA")
        if item.get("DIS_AV_CMS") is not None:
            detail["discharge_m3s"] = item.get("DIS_AV_CMS")
        emit("HYDRO.REACHES_WITHIN", req=["REQ-0001"], detail=dict(detail))


def prove_assign(args, result):
    metrics = args.get("metrics") or []
    warnings = result or []
    joined = " | ".join(warnings)
    any_assigned = False
    for m in metrics:
        order = getattr(m, "order", None)
        detail = {"name": getattr(m, "name", None)}
        if order is not None:
            detail["order"] = order
            detail["discharge_m3s"] = getattr(m, "discharge_m3s", None)
            detail["agree_share"] = getattr(m, "hydro_agree", None)
            any_assigned = True
        detail["any_assigned"] = order is not None
        detail["warning_mentions_site_hydro"] = _mentions(joined, "site.hydro")
        detail["warning_mentions_hydrorivers"] = _mentions(joined, "HydroRIVERS")
        emit("HYDRO.ASSIGN", req=["REQ-0002", "REQ-0004"], detail=dict(detail))
    emit("HYDRO.ASSIGN", req=["REQ-0002", "REQ-0004"], detail={
        "any_assigned": any_assigned,
        "warning_mentions_site_hydro": _mentions(joined, "site.hydro"),
        "warning_mentions_hydrorivers": _mentions(joined, "HydroRIVERS"),
        "n_warnings": len(warnings),
    })


def prove_distance(args, result):
    emit("HYDRO.DIST", req=["REQ-0003"], detail={"d": result})


PROVE = {
    "geosite.hydro:site_reach": prove_site_reach,
    "geosite.hydro:reaches_within": prove_reaches_within,
    "geosite.hydro:assign": prove_assign,
    "geosite.hydro:_distance_m": prove_distance,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы для проверки требований к geosite.hydro (без assert)."""

import numpy as np

from geosite import hydro
from geosite.water import WaterMetrics


def _metric(name, kind, nearest_m, coords):
    return WaterMetrics(
        id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords)


def test_req1_nearest_is_not_the_rule():
    reaches = [
        {"distance_m": 120.0, "ORD_STRA": 1, "ORD_CLAS": 3, "DIS_AV_CMS": 0.18, "HYRIV_ID": 1},
        {"distance_m": 380.0, "ORD_STRA": 5, "ORD_CLAS": 1, "DIS_AV_CMS": 89.9, "HYRIV_ID": 2},
    ]
    hydro.site_reach(51.5138, -0.0984, reaches=reaches)


def test_req1_tie_break_by_discharge():
    reaches = [
        {"distance_m": 100.0, "ORD_STRA": 5, "ORD_CLAS": 2, "DIS_AV_CMS": 50.0, "HYRIV_ID": 1},
        {"distance_m": 900.0, "ORD_STRA": 5, "ORD_CLAS": 1, "DIS_AV_CMS": 200.0, "HYRIV_ID": 2},
    ]
    hydro.site_reach(51.5138, -0.0984, reaches=reaches)


def test_req1_radius_two_km():
    """Фильтр 2 км: bbox участка B попадает в окно, но геометрия дальше 2 км — не в выдаче."""

    class _Rec:
        def __init__(self, d):
            self._d = d

        def as_dict(self):
            return self._d

    class _Shape:
        def __init__(self, pts):
            self.points = pts

    class _Reader:
        def __init__(self, items):
            self._items = items

        def shape(self, i):
            return _Shape(self._items[i][0])

        def record(self, i):
            return _Rec(self._items[i][1])

    # A: русло через точку (51.50, -0.095), порядок 8 — в радиусе
    a_points = [(-0.11, 51.50), (-0.08, 51.50)]
    a_record = {"HYRIV_ID": 1, "ORD_STRA": 8, "ORD_CLAS": 1, "DIS_AV_CMS": 2807.0}
    # B: диагональ, чей bbox накрывает окно поиска, но геометрия в ~8 км западнее
    b_points = [(-0.30, 51.49), (-0.25, 51.53)]
    b_record = {"HYRIV_ID": 2, "ORD_STRA": 9, "ORD_CLAS": 1, "DIS_AV_CMS": 9000.0}
    reader = _Reader([(a_points, a_record), (b_points, b_record)])
    index = np.array([
        [0, -0.11, 51.50, -0.08, 51.50],
        [1, -0.30, 51.49, -0.25, 51.53],
    ], dtype=np.float32)
    hydro.reaches_within(51.50, -0.095, max_km=2.0, reader=reader, index=index)


def test_req2_assign_follows_geometry():
    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points}
    along = _metric("Thames", "river", 460.0, [(-0.100, 51.5002), (-0.095, 51.5002),
                                               (-0.090, 51.5002)])
    aside = _metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = _metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)


def test_req2_no_guess_when_geometry_disagrees():
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
             "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = _metric("Far", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach)


def test_req2_short_reach_along_long_river_counts_from_reach():
    reach = {"order": 7, "discharge_m3s": 1757.0, "distance_m": 800.0,
             "_points": [(0.00, 51.50), (0.01, 51.50), (0.02, 51.50)]}
    river = _metric("LongRiver", "river", 500.0,
                    [(0.005 * x, 51.5 + 0.0001 * x) for x in range(-2, 30)])
    hydro.assign([river], reach)


def test_req2_nothing_to_match():
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": []}
    m = _metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([m], reach)


def test_req4_no_reach_at_all():
    m = _metric("Thames", "river", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([m], None)


def test_req3_distance_perpendicular():
    hydro._distance_m(51.6045, -0.1, [(-0.25, 51.6), (0.05, 51.6)])


def test_req3_distance_metres():
    hydro._distance_m(51.5, -0.1, [(-0.1, 51.51), (-0.1, 51.52)])
>>>

<<<FILE bugs.json
{}
>>>

Разбор замечаний: ошибалась проверка, не код. REQ-0001#C3 — я вызывала site_reach напрямую со списком, не отфильтрованным по 2 км; обещание радиуса относится к reaches_within (site_reach получает уже отфильтрованный список — так его вызывает и test_golden). Проверка переписана на reaches_within со стабом reader/index. Остальные четыре — мой provers.py всегда писал ключ order (даже со значением None), а условие exists:false означает отсутствие ключа; теперь ключ пишется только при непустом значении, а тесты используют настоящий WaterMetrics (у моего двойника не было kind, нужен для is_watercourse). Расхождений кода с документацией не найдено — bugs.json пуст.
