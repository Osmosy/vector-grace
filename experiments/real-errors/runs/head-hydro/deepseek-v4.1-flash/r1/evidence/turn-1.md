<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 20797, "completion_tokens": 65794, "total_tokens": 86591, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 55269, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04259595, "allowance": 0.02555757, "tokens": {"input": 20797, "output": 65794, "reasoning": 55269, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Расстояние от точки до ломаной HydroRIVERS вычисляется в метрах: конечное, неотрицательное, ноль на вершине и с метрической величиной для известного масштаба.",
    "source": "README.md, таблица воды: «Ближайшее расстояние — до ломаной русла, метры»; hydro.py: docstring _distance_m и nearest.",
    "claims": [
      {
        "id": "C1",
        "text": "Результат _distance_m конечен и неотрицателен.",
        "expect": [
          {"match": {"event": "HYDRO.DISTANCE", "detail.finite": {"eq": true}, "detail.nonnegative": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.DISTANCE", "detail.finite": {"eq": false}}},
          {"none": {"event": "HYDRO.DISTANCE", "detail.nonnegative": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Для точки на экваторе и вертикального отрезка на 0.001° восточнее расстояние измеряется в метрах, а не в градусах.",
        "expect": [
          {"match": {"event": "HYDRO.DISTANCE", "detail.case": {"eq": "equator_001"}, "detail.equator_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.DISTANCE", "detail.case": {"eq": "equator_001"}, "detail.equator_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C3",
        "text": "Если точка совпадает с вершиной ломаной, расстояние равно нулю.",
        "expect": [
          {"match": {"event": "HYDRO.DISTANCE", "detail.case": {"eq": "zero_vertex"}, "detail.zero_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.DISTANCE", "detail.case": {"eq": "zero_vertex"}, "detail.zero_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "nearest возвращает ближайший участок HydroRIVERS в пределах заданного радиуса с расстоянием, полями HydroRIVERS и источником; при отсутствии участка в радиусе возвращается None.",
    "source": "hydro.py: описание nearest; docs/calc/hydro.md: поля участка и источник HydroRIVERS.",
    "claims": [
      {
        "id": "C1",
        "text": "Выбран ближайший участок в радиусе, расстояние не больше радиуса, присутствуют поля и источник HydroRIVERS.",
        "expect": [
          {"match": {"event": "HYDRO.NEAREST", "detail.selection_ok": {"eq": true}, "detail.within_max": {"eq": true}, "detail.fields_present": {"eq": true}, "detail.source_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.NEAREST", "detail.selection_ok": {"eq": false}}},
          {"none": {"event": "HYDRO.NEAREST", "detail.within_max": {"eq": false}}},
          {"none": {"event": "HYDRO.NEAREST", "detail.source_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Если в радиусе нет участка, nearest возвращает None, а не участок за пределами радиуса.",
        "expect": [
          {"match": {"event": "HYDRO.NEAREST", "detail.case": {"eq": "empty_radius"}, "detail.empty_result": {"eq": true}, "detail.selection_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.NEAREST", "detail.case": {"eq": "empty_radius"}, "detail.empty_result": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "reaches_within возвращает все участки HydroRIVERS в радиусе с расстоянием от точки до ломаной; по запросу сохраняет геометрию участка.",
    "source": "hydro.py: описание reaches_within; docs/calc/hydro.md: участки в радиусе 2 км.",
    "claims": [
      {
        "id": "C1",
        "text": "Все возвращённые расстояния неотрицательны и не превышают заданный радиус.",
        "expect": [
          {"match": {"event": "HYDRO.REACHES", "detail.all_within": {"eq": true}, "detail.distances_nonneg": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.REACHES", "detail.all_within": {"eq": false}}},
          {"none": {"event": "HYDRO.REACHES", "detail.distances_nonneg": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Множество участков соответствует участкам в радиусе, а при with_geometry=true у записей есть точки геометрии.",
        "expect": [
          {"match": {"event": "HYDRO.REACHES", "detail.count_matches": {"eq": true}, "detail.with_geometry": {"eq": true}, "detail.geometry_ok": {"eq": true}, "detail.fields_present": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.REACHES", "detail.count_matches": {"eq": false}}},
          {"none": {"event": "HYDRO.REACHES", "detail.with_geometry": {"eq": true}, "detail.geometry_ok": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Главный участок HydroRIVERS выбирается в радиусе 2 км по наибольшему ORD_STRA, при равенстве — по наибольшему DIS_AV_CMS; вместе с ним публикуются порядок, расход, расстояние и источник.",
    "source": "docs/calc/hydro.md: «Почему не ближайший участок»; hydro.py: описание site_reach; README.md, строка «Порядок и расход».",
    "claims": [
      {
        "id": "C1",
        "text": "site_reach выбирает ожидаемый главный участок только среди участков в пределах max_km, возвращает расстояние не больше радиуса, поля результата и источник HydroRIVERS.",
        "expect": [
          {"match": {"event": "HYDRO.SITE_REACH", "detail.selection_ok": {"eq": true}, "detail.within_radius": {"eq": true}, "detail.fields_present": {"eq": true}, "detail.source_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.SITE_REACH", "detail.selection_ok": {"eq": false}}},
          {"none": {"event": "HYDRO.SITE_REACH", "detail.within_radius": {"eq": false}}},
          {"none": {"event": "HYDRO.SITE_REACH", "detail.fields_present": {"eq": false}}},
          {"none": {"event": "HYDRO.SITE_REACH", "detail.source_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "При равном ORD_STRA выбирается участок с большим DIS_AV_CMS.",
        "expect": [
          {"match": {"event": "HYDRO.SITE_REACH", "detail.tie_case": {"eq": true}, "detail.tie_ok": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.SITE_REACH", "detail.tie_case": {"eq": true}, "detail.tie_ok": {"eq": false}}}
        ]
      },
      {
        "id": "C3",
        "text": "При обычном выборе по индексу участок вне радиуса не становится главным.",
        "expect": [
          {"match": {"event": "HYDRO.SITE_REACH", "detail.case": {"eq": "fake_radius"}, "detail.selection_ok": {"eq": true}, "detail.within_radius": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.SITE_REACH", "detail.case": {"eq": "fake_radius"}, "detail.selection_ok": {"eq": false}}},
          {"none": {"event": "HYDRO.SITE_REACH", "detail.case": {"eq": "fake_radius"}, "detail.within_radius": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Порядок и расход назначаются только водотоку (реке или каналу) не дальше 1 км от участка, если не менее 60% точек участка HydroRIVERS лежат в 400 м от его русла; доки и иные водоёмы порядка не получают.",
    "source": "docs/calc/hydro.md: «Почему порядок ставится не каждой воде»; hydro.py: описание assign.",
    "claims": [
      {
        "id": "C1",
        "text": "Ровно 60% точек участка HydroRIVERS в пределах 400 м дают назначение порядка и расхода.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_EXACT_60"}, "detail.code_assigned": {"eq": true}, "detail.discharge_matches": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_EXACT_60"}, "detail.code_assigned": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Меньше 60% совпадающих точек — порядок не назначается.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_BELOW_60"}, "detail.code_assigned": {"eq": false}, "detail.order_is_null": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_BELOW_60"}, "detail.code_assigned": {"eq": true}}}
        ]
      },
      {
        "id": "C3",
        "text": "Водоток дальше 1 км от участка порядок не получает, даже если его геометрия близка к участку HydroRIVERS.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_TOO_FAR"}, "detail.code_assigned": {"eq": false}, "detail.order_is_null": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_TOO_FAR"}, "detail.code_assigned": {"eq": true}}}
        ]
      },
      {
        "id": "C4",
        "text": "Док не является водотоком и порядок реки не получает.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_DOCK"}, "detail.code_assigned": {"eq": false}, "detail.order_is_null": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_DOCK"}, "detail.code_assigned": {"eq": true}}}
        ]
      },
      {
        "id": "C5",
        "text": "Канал при совпадении геометрии получает порядок и расход.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_CANAL"}, "detail.code_assigned": {"eq": true}, "detail.discharge_matches": {"eq": true}}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN.METRIC", "detail.tag": {"eq": "SCN_CANAL"}, "detail.code_assigned": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Если совпадения геометрии нет или участок HydroRIVERS не выбран, порядок остаётся null, а в предупреждениях записывается причина; подстановка порядка ближайшей реке запрещена.",
    "source": "docs/calc/hydro.md: «Если совпадения нет — порядок остаётся null… Подставлять ближайшей реке запрещено»; hydro.py: assign.",
    "claims": [
      {
        "id": "C1",
        "text": "При несовпадении геометрии порядок не назначается, есть предупреждение с указанием site.hydro.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN.CALL", "detail.tag": {"eq": "SCN_NO_MATCH"}, "detail.no_assignment": {"eq": true}, "detail.warning_site_hydro": {"eq": true}, "detail.warning_count": {"gt": 0}}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN.CALL", "detail.tag": {"eq": "SCN_NO_MATCH"}, "detail.no_assignment": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "При отсутствии участка HydroRIVERS порядок не назначается и есть предупреждение с упоминанием HydroRIVERS.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN.CALL", "detail.tag": {"eq": "SCN_NO_REACH"}, "detail.no_assignment": {"eq": true}, "detail.warning_hydro": {"eq": true}, "detail.warning_count": {"gt": 0}}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN.CALL", "detail.tag": {"eq": "SCN_NO_REACH"}, "detail.no_assignment": {"eq": false}}}
        ]
      },
      {
        "id": "C3",
        "text": "Если у участка HydroRIVERS нет геометрии для проверки, порядок не назначается и пишется предупреждение.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN.CALL", "detail.tag": {"eq": "SCN_NO_POINTS"}, "detail.no_assignment": {"eq": true}, "detail.warning_count": {"gt": 0}}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN.CALL", "detail.tag": {"eq": "SCN_NO_POINTS"}, "detail.no_assignment": {"eq": false}}}
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

import math

from probe import emit


def _arg(args, name, index):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        for key in ("args", "_args", "positional"):
            seq = args.get(key)
            if isinstance(seq, (list, tuple)) and len(seq) > index:
                return seq[index]
    return None


def _num(value):
    if value is None:
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _close(a, b, tol=1e-9):
    if a is None or b is None:
        return a is None and b is None
    try:
        return abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return False


def _rough_distance_m(lat0, lon0, points):
    """Независимая локальная оценка расстояния до ломаной, точки (lon, lat)."""
    if not points:
        return float("inf")
    lat0 = float(lat0)
    lon0 = float(lon0)
    ky = 111_195.0
    kx = ky * max(math.cos(math.radians(lat0)), 1e-9)
    best = float("inf")
    prev = None
    for pt in points:
        lon, lat = float(pt[0]), float(pt[1])
        x = (lon - lon0) * kx
        y = (lat - lat0) * ky
        if prev is None:
            best = min(best, math.hypot(x, y))
        else:
            ax, ay = prev
            bx, by = x, y
            dx, dy = bx - ax, by - ay
            seg = dx * dx + dy * dy
            t = 0.0 if seg <= 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg))
            best = min(best, math.hypot(ax + t * dx, ay + t * dy))
        prev = (x, y)
    return best


def _small_reader(reader):
    if reader is None:
        return False
    try:
        return len(reader) <= 128
    except Exception:
        return False


def _kind(m):
    value = getattr(m, "kind", "")
    return str(value).lower() if value is not None else ""


def _is_watercourse(m):
    geom = getattr(m, "geom", None)
    if geom not in (None, "line"):
        return False
    return _kind(m) in {"river", "stream", "canal"}


def prove_distance(args, result):
    lat0 = _arg(args, "lat0", 0)
    lon0 = _arg(args, "lon0", 1)
    points = _arg(args, "points", 2)
    detail = {}

    finite = False
    nonnegative = False
    try:
        value = float(result)
        finite = math.isfinite(value)
        nonnegative = finite and value >= -1e-9
        detail["distance_m"] = value
    except (TypeError, ValueError):
        detail["distance_m"] = None

    detail["finite"] = finite
    detail["nonnegative"] = nonnegative

    if lat0 is not None and lon0 is not None and points:
        try:
            lat0f = float(lat0)
            lon0f = float(lon0)
            on_vertex = any(
                abs(float(pt[1]) - lat0f) <= 1e-12
                and abs(float(pt[0]) - lon0f) <= 1e-12
                for pt in points
                if len(pt) >= 2
            )
            if on_vertex:
                detail["case"] = "zero_vertex"
                try:
                    detail["zero_ok"] = abs(float(result)) <= 1e-6
                except (TypeError, ValueError):
                    detail["zero_ok"] = False

            equator_case = (
                abs(lat0f) <= 1e-12
                and abs(lon0f) <= 1e-12
                and len(points) >= 2
                and abs(float(points[0][0]) - 0.001) <= 1e-12
                and abs(float(points[0][1])) <= 1e-12
                and abs(float(points[1][0]) - 0.001) <= 1e-12
                and abs(float(points[1][1]) - 0.001) <= 1e-12
            )
            if equator_case:
                detail["case"] = "equator_001"
                expected = 111_319.490793 * 0.001
                try:
                    detail["equator_ok"] = abs(float(result) - expected) <= 1.0
                except (TypeError, ValueError):
                    detail["equator_ok"] = False
        except Exception:
            pass

    emit("HYDRO.DISTANCE", req=["REQ-0001"], detail=detail)


def prove_nearest(args, result):
    lat = _arg(args, "lat", 0)
    lon = _arg(args, "lon", 1)
    max_km = args.get("max_km", 10.0) if isinstance(args, dict) else 10.0
    if max_km is None:
        max_km = 10.0
    max_m = float(max_km) * 1000.0
    reader = args.get("reader") if isinstance(args, dict) else None
    index = args.get("index") if isinstance(args, dict) else None

    detail = {
        "empty_result": result is None,
        "case": "empty_radius" if float(max_km) <= 0.1 else "default",
    }

    if result is None:
        detail["within_max"] = True
        detail["fields_present"] = None
        detail["source_ok"] = None
    elif isinstance(result, dict):
        dist = result.get("distance_m")
        detail["distance_m"] = dist
        try:
            detail["within_max"] = float(dist) <= max_m + 0.2
        except (TypeError, ValueError):
            detail["within_max"] = False
        required = ("HYRIV_ID", "ORD_STRA", "DIS_AV_CMS", "distance_m")
        detail["fields_present"] = all(k in result for k in required)
        source = result.get("source") or ""
        detail["source_ok"] = "HydroRIVERS" in str(source)
    else:
        detail["within_max"] = False
        detail["fields_present"] = False
        detail["source_ok"] = False

    selection_ok = None
    if lat is not None and lon is not None and _small_reader(reader) and index is not None:
        best = None
        try:
            for row in index:
                idx = int(row[0])
                shape = reader.shape(idx)
                dist = _rough_distance_m(lat, lon, shape.points)
                if dist <= max_m + 1e-6:
                    rec = reader.record(idx).as_dict()
                    if best is None or dist < best[0]:
                        best = (dist, rec.get("HYRIV_ID"))
        except Exception:
            best = None

        if best is None:
            selection_ok = result is None
        else:
            selection_ok = isinstance(result, dict) and result.get("HYRIV_ID") == best[1]

    detail["selection_ok"] = selection_ok
    emit("HYDRO.NEAREST", req=["REQ-0002"], detail=detail)


def prove_reaches_within(args, result):
    lat = _arg(args, "lat", 0)
    lon = _arg(args, "lon", 1)
    max_km = args.get("max_km", 2.0) if isinstance(args, dict) else 2.0
    if max_km is None:
        max_km = 2.0
    max_m = float(max_km) * 1000.0
    with_geometry = bool(args.get("with_geometry", False)) if isinstance(args, dict) else False
    reader = args.get("reader") if isinstance(args, dict) else None
    index = args.get("index") if isinstance(args, dict) else None
    items = result if isinstance(result, list) else []
    valid_result = isinstance(result, list)

    distances = []
    fields_ok = valid_result
    for item in items:
        if not isinstance(item, dict):
            fields_ok = False
            continue
        if "distance_m" not in item or "HYRIV_ID" not in item or "ORD_STRA" not in item:
            fields_ok = False
        try:
            distances.append(float(item.get("distance_m")))
        except (TypeError, ValueError):
            fields_ok = False

    detail = {
        "count": len(items),
        "all_within": valid_result and all(d <= max_m + 0.2 for d in distances),
        "distances_nonneg": valid_result and all(d >= -1e-9 for d in distances),
        "fields_present": fields_ok if valid_result else False,
        "with_geometry": with_geometry,
    }

    if with_geometry:
        detail["geometry_ok"] = valid_result and all(
            isinstance(item, dict) and bool(item.get("_points")) for item in items
        )
    else:
        detail["geometry_ok"] = None

    count_matches = None
    if lat is not None and lon is not None and _small_reader(reader) and index is not None:
        expected_ids = set()
        try:
            for row in index:
                idx = int(row[0])
                shape = reader.shape(idx)
                dist = _rough_distance_m(lat, lon, shape.points)
                if dist <= max_m + 1e-6:
                    rec = reader.record(idx).as_dict()
                    expected_ids.add(rec.get("HYRIV_ID"))
            got_ids = {
                item.get("HYRIV_ID") for item in items if isinstance(item, dict)
            }
            count_matches = got_ids == expected_ids
        except Exception:
            count_matches = None

    detail["count_matches"] = count_matches
    emit("HYDRO.REACHES", req=["REQ-0003"], detail=detail)


def prove_site_reach(args, result):
    lat = _arg(args, "lat", 0)
    lon = _arg(args, "lon", 1)
    max_km = args.get("max_km", 2.0) if isinstance(args, dict) else 2.0
    if max_km is None:
        max_km = 2.0
    max_m = float(max_km) * 1000.0
    reaches = args.get("reaches") if isinstance(args, dict) else None
    reader = args.get("reader") if isinstance(args, dict) else None
    index = args.get("index") if isinstance(args, dict) else None

    candidates = []
    calculable = False

    if reaches is not None and isinstance(reaches, (list, tuple)):
        calculable = True
        for item in reaches:
            if not isinstance(item, dict):
                continue
            dist = item.get("distance_m")
            if dist is None:
                pts = item.get("_points") or item.get("points") or []
                if lat is not None and lon is not None and pts:
                    dist = _rough_distance_m(lat, lon, pts)
            try:
                if dist is not None and float(dist) <= max_m + 0.2:
                    candidates.append(item)
            except (TypeError, ValueError):
                continue
    elif lat is not None and lon is not None and _small_reader(reader) and index is not None:
        calculable = True
        try:
            for row in index:
                idx = int(row[0])
                shape = reader.shape(idx)
                dist = _rough_distance_m(lat, lon, shape.points)
                if dist <= max_m + 1e-6:
                    rec = reader.record(idx).as_dict()
                    item = dict(rec)
                    item["distance_m"] = dist * 1.0
                    item["_points"] = list(shape.points)
                    candidates.append(item)
        except Exception:
            candidates = []
            calculable = False

    best = None
    if candidates:
        best = max(
            candidates,
            key=lambda r: (_num(r.get("ORD_STRA")), _num(r.get("DIS_AV_CMS"))),
        )

    detail = {}
    if result is None:
        detail["within_radius"] = True
        detail["fields_present"] = None
        detail["source_ok"] = None
    elif isinstance(result, dict):
        dist = result.get("distance_m")
        detail["distance_m"] = dist
        try:
            detail["within_radius"] = float(dist) <= max_m + 0.2
        except (TypeError, ValueError):
            detail["within_radius"] = False
        required = (
            "order", "order_class", "discharge_m3s", "distance_m",
            "channels_within_km", "hyriv_id", "source",
        )
        detail["fields_present"] = all(k in result for k in required)
        detail["source_ok"] = "HydroRIVERS" in str(result.get("source") or "")
    else:
        detail["within_radius"] = False
        detail["fields_present"] = False
        detail["source_ok"] = False

    selection_ok = None
    if calculable:
        if best is None:
            selection_ok = result is None
        elif isinstance(result, dict):
            selection_ok = (
                result.get("order") == best.get("ORD_STRA")
                and _close(result.get("discharge_m3s"), best.get("DIS_AV_CMS"))
            )
        else:
            selection_ok = False

    detail["selection_ok"] = selection_ok

    tie_case = False
    if len(candidates) >= 2:
        max_order = max(_num(c.get("ORD_STRA")) for c in candidates)
        top = [c for c in candidates if _num(c.get("ORD_STRA")) == max_order]
        discharges = {round(_num(c.get("DIS_AV_CMS")), 9) for c in top}
        tie_case = len(top) >= 2 and len(discharges) > 1
    detail["tie_case"] = tie_case
    detail["tie_ok"] = selection_ok if tie_case else None

    if reaches is None and _small_reader(reader) and index is not None:
        detail["case"] = "fake_radius"
    elif tie_case:
        detail["case"] = "tie_discharge"
    else:
        detail["case"] = "default"

    emit("HYDRO.SITE_REACH", req=["REQ-0004"], detail=detail)


def prove_assign(args, result):
    metrics = _arg(args, "metrics", 0)
    reach = _arg(args, "reach", 1)
    metrics = list(metrics) if metrics is not None else []

    max_site_m = args.get("max_site_m", 1000.0) if isinstance(args, dict) else 1000.0
    agree_m = args.get("agree_m", 400.0) if isinstance(args, dict) else 400.0
    min_share = args.get("min_share", 0.6) if isinstance(args, dict) else 0.6
    if max_site_m is None:
        max_site_m = 1000.0
    if agree_m is None:
        agree_m = 400.0
    if min_share is None:
        min_share = 0.6

    if isinstance(reach, dict):
        reach_order = reach.get("order")
        reach_discharge = reach.get("discharge_m3s")
        points = reach.get("_points") or reach.get("points") or []
    else:
        reach_order = getattr(reach, "order", None) if reach is not None else None
        reach_discharge = getattr(reach, "discharge_m3s", None) if reach is not None else None
        points = getattr(reach, "_points", None) or [] if reach is not None else []

    shares = []
    eligible_flags = []
    expected_flags = [False] * len(metrics)

    for m in metrics:
        coords = getattr(m, "coords", None) or []
        nearest = getattr(m, "nearest_m", None)
        eligible = (
            _is_watercourse(m)
            and nearest is not None
            and _num(nearest) <= float(max_site_m) + 1e-6
        )
        share = None
        if points and len(coords) >= 2:
            try:
                near = 0
                for pt in points:
                    d = _rough_distance_m(float(pt[1]), float(pt[0]), coords)
                    if d <= float(agree_m) + 1e-6:
                        near += 1
                share = near / len(points)
            except Exception:
                share = None
        shares.append(share)
        eligible_flags.append(eligible)

    qualifying = [
        i for i, m in enumerate(metrics)
        if eligible_flags[i] and shares[i] is not None and shares[i] >= float(min_share) - 1e-9
    ]
    if qualifying:
        chosen = max(qualifying, key=lambda i: (shares[i], -i))
        expected_flags[chosen] = True

    scenario_tag = "existing"
    for m in metrics:
        name = getattr(m, "name", "") or ""
        if str(name).startswith("SCN_"):
            scenario_tag = str(name)
            break

    order_now_list = []
    for i, m in enumerate(metrics):
        name = getattr(m, "name", "") or ""
        tag = str(name) if str(name).startswith("SCN_") else "existing"
        order_now = getattr(m, "order", None)
        discharge_now = getattr(m, "discharge_m3s", None)
        order_now_list.append(order_now)

        order_matches = reach is not None and reach_order is not None and order_now == reach_order
        discharge_matches = (
            reach is not None and _close(discharge_now, reach_discharge)
        )
        detail = {
            "tag": tag,
            "name": str(name),
            "kind": _kind(m),
            "nearest_m": getattr(m, "nearest_m", None),
            "order": order_now,
            "discharge_m3s": discharge_now,
            "order_is_null": order_now is None,
            "order_matches": order_matches,
            "discharge_matches": discharge_matches,
            "code_assigned": bool(order_matches and discharge_matches),
            "expected_assigned": expected_flags[i],
            "eligible": eligible_flags[i],
            "share": shares[i],
        }
        emit("HYDRO.ASSIGN.METRIC", req=["REQ-0005", "REQ-0006"], detail=detail)

    warnings = result if isinstance(result, list) else []
    warning_strings = [str(w) for w in warnings]
    assigned_count = sum(1 for value in order_now_list if value is not None)
    call_detail = {
        "tag": scenario_tag,
        "reach_present": reach is not None,
        "has_points": bool(points),
        "warning_count": len(warning_strings),
        "warning_site_hydro": any("site.hydro" in w for w in warning_strings),
        "warning_hydro": any("HydroRIVERS" in w for w in warning_strings),
        "assigned_count": assigned_count,
        "no_assignment": assigned_count == 0,
    }
    emit("HYDRO.ASSIGN.CALL", req=["REQ-0006"], detail=call_detail)


PROVE = {
    "geosite.hydro:_distance_m": prove_distance,
    "geosite.hydro:nearest": prove_nearest,
    "geosite.hydro:reaches_within": prove_reaches_within,
    "geosite.hydro:site_reach": prove_site_reach,
    "geosite.hydro:assign": prove_assign,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np

from geosite import hydro
from geosite.water import WaterMetrics


class _FakeShape:
    def __init__(self, points):
        self.points = list(points)
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        self.bbox = (min(xs), min(ys), max(xs), max(ys))


class _FakeRecord:
    def __init__(self, data):
        self._data = dict(data)

    def as_dict(self):
        return dict(self._data)


class _FakeReader:
    def __init__(self, shapes, records):
        self._shapes = list(shapes)
        self._records = list(records)

    def __len__(self):
        return len(self._shapes)

    def shape(self, index):
        return self._shapes[index]

    def record(self, index):
        return _FakeRecord(self._records[index])

    def iterShapes(self):
        return iter(self._shapes)


def _metric(name, kind, nearest_m, coords):
    return WaterMetrics(
        id=f"osm-{name}",
        name=name,
        kind=kind,
        order=None,
        nearest_m=nearest_m,
        in_mountain=None,
        out_mountain=None,
        bend=None,
        bend_kind=None,
        curvature_radius_m=None,
        straight_at_site=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=None,
        flow_dem_dir=None,
        flow_osm_dir=None,
        flow_agree=None,
        flow_chosen=None,
        flow_rule=None,
        flow_confidence=None,
        dem_slope_m_per_km=None,
        dem_slope_snr=None,
        dem_reason=None,
        tidal=None,
        tidal_source=None,
        source="osm",
        coords=coords,
    )


def _fake_index(shapes):
    rows = []
    for i, shape in enumerate(shapes):
        xmin, ymin, xmax, ymax = shape.bbox
        rows.append([i, xmin, ymin, xmax, ymax])
    return np.array(rows, dtype="float32")


def _fake_reader():
    shape0 = _FakeShape([(-0.099, 51.500), (-0.099, 51.501)])
    shape1 = _FakeShape([(-0.100, 51.491), (-0.100, 51.492)])
    shape2 = _FakeShape([(-0.100, 51.480), (-0.100, 51.481)])
    base = {
        "MAIN_RIV": 1,
        "ORD_CLAS": 1,
        "LENGTH_KM": 1.0,
        "DIST_DN_KM": 1.0,
        "UPLAND_SKM": 1.0,
    }
    records = [
        dict(base, HYRIV_ID=100, ORD_STRA=1, DIS_AV_CMS=0.18),
        dict(base, HYRIV_ID=200, ORD_STRA=5, DIS_AV_CMS=90.0),
        dict(base, HYRIV_ID=300, ORD_STRA=8, DIS_AV_CMS=3000.0),
    ]
    shapes = [shape0, shape1, shape2]
    return _FakeReader(shapes, records), _fake_index(shapes)


def test_scenario_hydro_contracts():
    # _distance_m: метровый масштаб, нулевая вершина.
    hydro._distance_m(0.0, 0.0, [(0.001, 0.0), (0.001, 0.001)])
    hydro._distance_m(51.5, -0.1, [(-0.1, 51.5), (-0.099, 51.5)])

    reader, index = _fake_reader()

    # nearest: ближайший участок и пустой результат за пределами малого радиуса.
    hydro.nearest(51.5, -0.1, reader=reader, index=index)
    hydro.nearest(51.5, -0.1, max_km=0.01, reader=reader, index=index)

    # reaches_within и site_reach по обычному пути через индекс:
    # участок порядка 8 лежит дальше 2 км и не должен выбираться.
    hydro.reaches_within(
        51.5, -0.1, max_km=2.0, reader=reader, index=index, with_geometry=True
    )
    hydro.site_reach(51.5, -0.1, max_km=2.0, reader=reader, index=index)

    # Равенство ORD_STRA: решает больший DIS_AV_CMS.
    reaches_tie = [
        {
            "distance_m": 120.0,
            "ORD_STRA": 5,
            "ORD_CLAS": 1,
            "DIS_AV_CMS": 10.0,
            "HYRIV_ID": 11,
            "_points": [(-0.100, 51.500), (-0.095, 51.500)],
        },
        {
            "distance_m": 250.0,
            "ORD_STRA": 5,
            "ORD_CLAS": 1,
            "DIS_AV_CMS": 90.0,
            "HYRIV_ID": 12,
            "_points": [(-0.100, 51.501), (-0.095, 51.501)],
        },
    ]
    hydro.site_reach(51.5, -0.1, reaches=reaches_tie)

    # Переданный список reaches с участком вне 2 км:
    # главным должен остаться участок внутри радиуса.
    reaches_with_outside = [
        {
            "distance_m": 2500.0,
            "ORD_STRA": 8,
            "ORD_CLAS": 1,
            "DIS_AV_CMS": 3000.0,
            "HYRIV_ID": 900,
            "_points": [(-0.100, 51.4775), (-0.100, 51.4785)],
        },
        {
            "distance_m": 900.0,
            "ORD_STRA": 5,
            "ORD_CLAS": 1,
            "DIS_AV_CMS": 90.0,
            "HYRIV_ID": 901,
            "_points": [(-0.100, 51.4915), (-0.100, 51.4925)],
        },
    ]
    hydro.site_reach(51.5, -0.1, reaches=reaches_with_outside)

    # assign: 3 из 5 точек в 400 м — ровно 60%, назначать нужно.
    exact_points = [
        (-0.100, 51.500),
        (-0.099, 51.500),
        (-0.098, 51.500),
        (-0.080, 51.500),
        (-0.079, 51.500),
    ]
    channel_near_three = [(-0.1005, 51.500), (-0.0975, 51.500)]
    disposition = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0}
    hydro.assign(
        [_metric("SCN_EXACT_60", "river", 500.0, channel_near_three)],
        dict(disposition, _points=exact_points),
    )

    # 2 из 5 точек — меньше 60%, порядок не назначается.
    below_points = [
        (-0.100, 51.500),
        (-0.099, 51.500),
        (-0.080, 51.500),
        (-0.079, 51.500),
        (-0.078, 51.500),
    ]
    channel_near_two = [(-0.1005, 51.500), (-0.0985, 51.500)]
    hydro.assign(
        [_metric("SCN_BELOW_60", "river", 500.0, channel_near_two)],
        dict(disposition, _points=below_points),
    )

    # Водоток дальше 1 км от участка.
    hydro.assign(
        [_metric("SCN_TOO_FAR", "river", 1200.0, channel_near_three)],
        dict(disposition, _points=exact_points),
    )

    # Док — не водоток.
    hydro.assign(
        [_metric("SCN_DOCK", "dock", 500.0, channel_near_three)],
        dict(disposition, _points=exact_points),
    )

    # Канал — водоток и получает порядок при совпадении.
    hydro.assign(
        [_metric("SCN_CANAL", "canal", 500.0, channel_near_three)],
        dict(disposition, _points=exact_points),
    )

    # Участок есть, но геометрия русла с ним не совпадает.
    no_match_points = [
        (-0.080, 51.500),
        (-0.079, 51.500),
        (-0.078, 51.500),
    ]
    hydro.assign(
        [_metric("SCN_NO_MATCH", "river", 500.0, channel_near_three)],
        dict(disposition, _points=no_match_points),
    )

    # Участок HydroRIVERS без точек геометрии.
    hydro.assign(
        [_metric("SCN_NO_POINTS", "river", 500.0, channel_near_three)],
        dict(disposition, _points=[]),
    )

    # HydroRIVERS вообще не выбран.
    hydro.assign(
        [_metric("SCN_NO_REACH", "river", 500.0, channel_near_three)],
        None,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0004#C1": "site_reach при переданном списке reaches не применяет max_km (по умолчанию 2 км): выбирает участок с большим ORD_STRA вне радиуса и возвращает его расстояние больше 2000 м. Нарушено требование выбирать главный участок только в радиусе 2 км."
}
>>>
