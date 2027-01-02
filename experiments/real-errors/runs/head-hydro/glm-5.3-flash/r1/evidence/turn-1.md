<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 19647, "completion_tokens": 7840, "total_tokens": 27487, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00686705, "allowance": 0.00686705, "tokens": {"input": 19647, "output": 7840, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Главный участок HydroRIVERS у точки выбирается не «ближайший», а по правилу: наибольший ORD_STRA, при равенстве — наибольший DIS_AV_CMS; радиус 2 км; расстояние до выбранного участка публикуется в distance_m (docs/calc/hydro.md «Почему не ближайший участок», «Проверенные значения»).",
    "source": "docs/calc/hydro.md + docstring hydro.site_reach",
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
        "text": "Участок дальше 2 км от точки не может стать главным: в радиус 2 км попадают только участки не дальше 2000 м.",
        "expect": [
          {"match": {"event": "HYDRO.SITE_REACH", "detail.order": {"eq": 8}}, "min": 1},
          {"none": {"event": "HYDRO.SITE_REACH", "detail.order": {"eq": 8}, "detail.distance_m": {"gt": 2000.0}}}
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
        "text": "Вода дальше 1 км от точки не получает порядок, даже если геометрически совпадает с участком HydroRIVERS.",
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
        "text": "Если участок HydroRIVERS есть, но совпадение проверить нечем (нет точек или нет воды у участка), пишется предупреждение и порядок не присваивается.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.warning_mentions_site_hydro": {"eq": true}, "detail.any_assigned": {"eq": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Расстояние от точки до участка HydroRIVERS — расстояние до ломаной (русла) в метрах, включая перпендикуляр к отрезку, а не до вершин (hydro._distance_m, докстринг «затем точное расстояние»).",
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
from probe import emit


def _mentions(text, word):
    return word.lower() in (text or "").lower()


def prove_site_reach(args, result):
    if result is None:
        emit("HYDRO.SITE_REACH", req=["REQ-0001"], detail={"none": True})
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


def prove_assign(args, result):
    metrics = args.get("metrics") or []
    reach = args.get("reach")
    warnings = result or []
    joined = " | ".join(warnings)
    detail = {
        "warning_mentions_site_hydro": _mentions(joined, "site.hydro"),
        "warning_mentions_hydrorivers": _mentions(joined, "HydroRIVERS"),
        "n_warnings": len(warnings),
    }
    any_assigned = False
    for m in metrics:
        order = getattr(m, "order", None)
        share = getattr(m, "hydro_agree", None)
        detail["name"] = getattr(m, "name", None)
        detail["order"] = order
        detail["discharge_m3s"] = getattr(m, "discharge_m3s", None)
        detail["agree_share"] = share
        detail["any_assigned"] = order is not None
        any_assigned = any_assigned or order is not None
        emit("HYDRO.ASSIGN", req=["REQ-0002", "REQ-0004"], detail=dict(detail))
    detail["name"] = None
    detail["order"] = None
    detail["discharge_m3s"] = None
    detail["agree_share"] = None
    detail["any_assigned"] = any_assigned
    emit("HYDRO.ASSIGN", req=["REQ-0002", "REQ-0004"], detail=dict(detail))


def prove_distance(args, result):
    emit("HYDRO.DIST", req=["REQ-0003"], detail={"d": result})


PROVE = {
    "geosite.hydro:site_reach": prove_site_reach,
    "geosite.hydro:assign": prove_assign,
    "geosite.hydro:_distance_m": prove_distance,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы для проверки требований к geosite.hydro (без assert)."""

from geosite import hydro


class _M:
    """Минимальный двойник WaterMetrics: только то, что читает hydro.assign."""

    def __init__(self, name, nearest_m, coords):
        self.name = name
        self.nearest_m = nearest_m
        self.coords = coords
        self.order = None
        self.discharge_m3s = None
        self.hydro_distance_m = None
        self.hydro_agree = None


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
    reaches = [
        {"distance_m": 1900.0, "ORD_STRA": 8, "ORD_CLAS": 1, "DIS_AV_CMS": 2807.0, "HYRIV_ID": 1},
        {"distance_m": 2100.0, "ORD_STRA": 9, "ORD_CLAS": 1, "DIS_AV_CMS": 5000.0, "HYRIV_ID": 2},
    ]
    hydro.site_reach(51.5138, -0.0984, reaches=reaches)


def test_req2_assign_follows_geometry():
    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points}
    along = _M("Thames", 460.0, [(-0.100, 51.5002), (-0.095, 51.5002), (-0.090, 51.5002)])
    aside = _M("Fleet", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = _M("Dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)


def test_req2_no_guess_when_geometry_disagrees():
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
             "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = _M("Far", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach)


def test_req2_short_reach_along_long_river_counts_from_reach():
    # 3 точки участка HydroRIVERS вдоль длинного русла OSM
    reach = {"order": 7, "discharge_m3s": 1757.0, "distance_m": 800.0,
             "_points": [(0.00, 51.50), (0.01, 51.50), (0.02, 51.50)]}
    river = _M("LongRiver", 500.0, [(lon, 51.5 + 0.0001 * i) for i, lon in
                                    enumerate([x * 0.005 for x in range(-2, 30)])])
    hydro.assign([river], reach)


def test_req2_nothing_to_match():
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": []}
    m = _M("Thames", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([m], reach)


def test_req4_no_reach_at_all():
    m = _M("Thames", 400.0, [(-0.1, 51.5), (-0.09, 51.5)])
    hydro.assign([m], None)


def test_req3_distance_perpendicular():
    hydro._distance_m(51.6045, -0.1, [(-0.25, 51.6), (0.05, 51.6)])


def test_req3_distance_metres():
    hydro._distance_m(51.5, -0.1, [(-0.1, 51.51), (-0.1, 51.52)])
>>>

<<<FILE bugs.json
{}
>>>

Вывод по проверке: после снятия лога по всем сценариям требования docs/calc/hydro.md выполняются кодом `hydro.py`. `bugs.json` оставлен пустым — расхождений не найдено.
