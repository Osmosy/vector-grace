<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 83667, "completion_tokens": 64264, "total_tokens": 147931, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 51384, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.05110845, "allowance": 0.03066507, "tokens": {"input": 83667, "output": 64264, "reasoning": 51384, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "length_2km_m — это длина русла водотока, лежащая внутри круга радиусом 2 км вокруг участка; проверка I-07a опирается на эту величину.",
    "source": "docs/calc/invariants.md, I-07a; поле WaterMetrics.length_2km_m",
    "claims": [
      {
        "id": "C1",
        "text": "_coverage_m возвращает длину части ломаной внутри круга, а не сумму целых отрезков по попаданию середины.",
        "expect": [
          {
            "match": {
              "event": "WATER.COVERAGE.EXACT",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.COVERAGE.EXACT",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Пересечение ломаной с окружностью должно находиться для всех отрезков, включая отрезок, оба конца которого снаружи, а сам он проходит через круг.",
    "source": "описание функции water._crossings_with_circle; поля crossings_2km, crossing_angle_deg, I-07a",
    "claims": [
      {
        "id": "C1",
        "text": "Все точки пересечения отрезков с окружностью возвращаются, ни одна не пропадает.",
        "expect": [
          {
            "match": {
              "event": "WATER.CROSSINGS.ALL",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CROSSINGS.ALL",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "clip_near возвращает куски ломаной внутри круга, включая случай, когда оба конца отрезка вне круга, а отрезок пересекает круг.",
    "source": "описание water.clip_near",
    "claims": [
      {
        "id": "C1",
        "text": "Суммарная длина возвращённых кусков равна длине ломаной внутри круга.",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP.NEAR",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CLIP.NEAR",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Для площадного водоёма site_inside истинно только тогда, когда участок лежит на поверхности воды; остров внутри озера — суша, а не вода.",
    "source": "docs/calc/water_share.md — площадь считается за вычетом дыр, остров внутри озера — суша; смысл поля WaterMetrics.site_inside",
    "claims": [
      {
        "id": "C1",
        "text": "site_inside учитывает дыры мультиполигона.",
        "expect": [
          {
            "match": {
              "event": "WATER.AREA.INSIDE",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.AREA.INSIDE",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "У контура водоёма нет речных полей: входа и выхода воды, изгиба, петли, направления течения и водных врат.",
    "source": "water.is_watercourse, water._measure_waterbody; E-018; README",
    "claims": [
      {
        "id": "C1",
        "text": "Поля речного русла у площадного водоёма остаются пустыми, а не получают нули или значения по умолчанию.",
        "expect": [
          {
            "match": {
              "event": "WATER.AREA.FIELDS",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.AREA.FIELDS",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "nearest_coast_m возвращает ближайшее расстояние до береговой линии в метрах, то есть расстояние до её отрезков, а не только до отдельных вершин.",
    "source": "описание water.nearest_coast_m и water._coast_distance_m; поле site.distance_to_coast_m",
    "claims": [
      {
        "id": "C1",
        "text": "Расстояние до берега не завышается из-за выборки только части вершин.",
        "expect": [
          {
            "match": {
              "event": "WATER.COAST.DIST",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.COAST.DIST",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "clip_coast оставляет линии берега, которые могут оказаться ближе max_m к участку, в том числе когда ближайшая точка лежит внутри длинного отрезка, а все вершины дальше max_m.",
    "source": "описание water.clip_coast",
    "claims": [
      {
        "id": "C1",
        "text": "Линия, проходящая ближе max_m к участку, не выбрасывается из результата.",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP.COAST",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CLIP.COAST",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Члены отношений waterway=river|stream|canal сохраняются как линейные водотоки, даже если соответствующие way не пришли отдельными элементами ответа Overpass.",
    "source": "README.md, раздел «Вода» — добавляются члены отношений waterway и кусок получает имя отношения; water.relation_ways, water.parse_features",
    "claims": [
      {
        "id": "C1",
        "text": "Линейное отношение водотока с геометрией в радиусе участка не исчезает при разборе.",
        "expect": [
          {
            "match": {
              "event": "WATER.PARSE.REL",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.PARSE.REL",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Петля ставится только при ratio >= 3, повороте русла >= 180° и площади кольца >= 0.05·gap²; уверенность петли определяется худшим запасом относительно этих трёх порогов.",
    "source": "README.md, раздел «Вода»; описание water.loop_confidence; константы LOOP_MIN_*",
    "claims": [
      {
        "id": "C1",
        "text": "Результат _detect_loop не противоречит порогам петли и соотношению ratio/area.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP.CRITERIA",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.LOOP.CRITERIA",
              "detail.bad": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "loop_confidence считает запасы и уровень уверенности по худшему из трёх условий.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP.CONF",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.LOOP.CONF",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Водные врата считают closure_index = enclosure / (1 + enclosure), при двух упёршихся сторонах дают null и flat_valley, а closure_confidence понижают при упоре и малой enclosure.",
    "source": "docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "Результат _water_mouth согласован с формулой, флагом width_capped и правилами уверенности.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH.FORMULA",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH.FORMULA",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Слияния собираются только между линейными руслами, в пределах радиуса участка, с ограничением числа записей на линию и сортировкой по расстоянию.",
    "source": "README.md — слияния только между руслами, контуры водоёмов не участвуют; описание water.find_confluences; I-13",
    "claims": [
      {
        "id": "C1",
        "text": "Результат find_confluences содержит только допустимые участники и допустимые расстояния/типы.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCES",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CONFLUENCES",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "measure_water публикует воду в радиусе измерения, по одной записи на имя и тип геометрии, с ближайшими первыми, и поле visible согласовано с hidden_share.",
    "source": "описание water.measure_water и water._one_entry_per_name; README — одна река одна запись, ближайшие воды",
    "claims": [
      {
        "id": "C1",
        "text": "Список метрик удовлетворяет ограничениям радиуса, уникальности, сортировки и visible.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE.RESULTS",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MEASURE.RESULTS",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Если фасад не задан пользователем, ось по модели ставится спиной к горе с наибольшим превышением в кольце 2–8 км, фасадом в противоположную сторону; при отсутствии числовых высот ось не выдумывается.",
    "source": "README.md — если фасад не задан, ось считается по модели; описание cli._model_facing",
    "claims": [
      {
        "id": "C1",
        "text": "_model_facing выбирает ту же сторону по максимальной высоте кольца и иначе возвращает None.",
        "expect": [
          {
            "match": {
              "event": "ORIENT.MODEL",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "ORIENT.MODEL",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "При сведении нескольких кусков одной реки в одну запись pieces показывает число сведённых кусков.",
    "source": "описание water._one_entry_per_name; README — Темза видна как pieces",
    "claims": [
      {
        "id": "C1",
        "text": "Число pieces у оставленной записи равно числу входных кусков её группы.",
        "expect": [
          {
            "match": {
              "event": "WATER.ONE_ENTRY.PIECES",
              "detail.bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.ONE_ENTRY.PIECES",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

import math
from collections import Counter

import numpy as np
from probe import emit


_COUNTS = {}


def _allow(event: str, bad: bool) -> bool:
    slot = _COUNTS.setdefault(event, [0, 0])
    if bad:
        slot[0] += 1
        return slot[0] <= 25
    slot[1] += 1
    return slot[1] <= 3


def _arg(args, name, default=None):
    if isinstance(args, dict) and name in args:
        return args[name]
    return default


def _crs_text(crs) -> str:
    if isinstance(crs, int):
        return f"EPSG:{crs}"
    text = str(crs)
    if text.isdigit():
        return f"EPSG:{text}"
    try:
        from geosite import geo

        return geo.crs_str(crs)
    except Exception:
        return text


def _to_relative(coords, crs, site_xy) -> np.ndarray:
    if not coords:
        return np.empty((0, 2), dtype=float)
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", _crs_text(crs), always_xy=True)
    xs, ys = tr.transform([p[0] for p in coords], [p[1] for p in coords])
    arr = np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])
    return arr - np.asarray(site_xy, dtype=float)


def _inside_length(a: np.ndarray, b: np.ndarray, radius: float) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = b - a
    seg_len = float(np.hypot(d[0], d[1]))
    if seg_len <= 1e-12:
        return 0.0
    A = float(np.dot(d, d))
    B = 2.0 * float(np.dot(a, d))
    C = float(np.dot(a, a)) - radius * radius
    disc = B * B - 4.0 * A * C
    if disc < 0.0:
        return seg_len if C <= 0.0 else 0.0
    root = math.sqrt(max(0.0, disc))
    t1 = (-B - root) / (2.0 * A)
    t2 = (-B + root) / (2.0 * A)
    lo = max(0.0, min(t1, t2))
    hi = min(1.0, max(t1, t2))
    if hi <= lo:
        return 0.0
    return (hi - lo) * seg_len


def _polyline_inside_length(pts: np.ndarray, radius: float) -> float:
    if pts is None or len(pts) < 2:
        return 0.0
    arr = np.asarray(pts, dtype=float)
    total = 0.0
    for a, b in zip(arr[:-1], arr[1:]):
        total += _inside_length(a, b, radius)
    return total


def _point_segment_distance_origin(a: np.ndarray, b: np.ndarray) -> float:
    d = b - a
    denom = float(np.dot(d, d))
    if denom <= 1e-18:
        return float(np.hypot(a[0], a[1]))
    t = -float(np.dot(a, d)) / denom
    t = max(0.0, min(1.0, t))
    q = a + t * d
    return float(np.hypot(q[0], q[1]))


def _payload_geometry_lines(payload):
    out = []
    for el in (payload or {}).get("elements") or []:
        geom = el.get("geometry") or []
        pts = [
            (float(p["lon"]), float(p["lat"]))
            for p in geom
            if p.get("lon") is not None and p.get("lat") is not None
        ]
        if len(pts) >= 2:
            out.append((el, pts))
    return out


def _aeqd_transformer(lat: float, lon: float):
    from pyproj import CRS, Transformer

    crs = CRS.from_proj4(
        f"+proj=aeqd +lat_0={lat:.8f} +lon_0={lon:.8f} "
        "+datum=WGS84 +units=m +no_defs"
    )
    return Transformer.from_crs("EPSG:4326", crs, always_xy=True)


def _transform_line(tr, pts) -> np.ndarray:
    lons = [p[0] for p in pts]
    lats = [p[1] for p in pts]
    xs, ys = tr.transform(lons, lats)
    return np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)])


def _min_distance_origin(xy: np.ndarray) -> float | None:
    if len(xy) == 0:
        return None
    if len(xy) == 1:
        return float(np.hypot(xy[0, 0], xy[0, 1]))
    best = None
    for a, b in zip(xy[:-1], xy[1:]):
        d = _point_segment_distance_origin(a, b)
        if best is None or d < best:
            best = d
    return best


def _element_key(el):
    if el.get("id") is not None:
        return ("id", el.get("id"))
    geom = el.get("geometry") or []
    if geom:
        first = geom[0]
        last = geom[-1]
        return (
            "geom",
            round(float(first.get("lon", 0.0)), 7),
            round(float(first.get("lat", 0.0)), 7),
            round(float(last.get("lon", 0.0)), 7),
            round(float(last.get("lat", 0.0)), 7),
        )
    return ("raw", repr(sorted(el.items())))


def _near_lonlat(lon: float, lat: float, lat0: float, lon0: float,
                 radius_m: float) -> bool:
    dy = (lat - lat0) * 111132.0
    dx = (lon - lon0) * 111320.0 * max(0.05, math.cos(math.radians(lat0)))
    return math.hypot(dx, dy) <= radius_m


def _norm_name(name):
    if name is None:
        return None
    try:
        from geosite import hydronym

        return hydronym.normalize_name(name)
    except Exception:
        return str(name).strip().lower()


def _cluster_points(points, tolerance: float):
    out = []
    for point in points:
        p = np.asarray(point, dtype=float)
        if all(float(np.hypot(*(p - q))) > tolerance for q in out):
            out.append(p)
    return out


def prove_coverage_m(args, result):
    coords = _arg(args, "coords")
    site_xy = _arg(args, "site_xy")
    crs = _arg(args, "crs")
    radius = float(_arg(args, "radius_m", 2000.0))
    if coords is None or site_xy is None or crs is None:
        return
    try:
        pts = _to_relative(coords, crs, site_xy)
        expected = _polyline_inside_length(pts, radius)
        got = float(result or 0.0)
        bad = abs(got - expected) > 1.0
        if _allow("WATER.COVERAGE.EXACT", bad):
            emit(
                "WATER.COVERAGE.EXACT",
                req=["REQ-0001"],
                detail={
                    "bad": bool(bad),
                    "got": round(got, 2),
                    "expected": round(expected, 2),
                    "radius_m": radius,
                },
            )
    except Exception:
        return


def _segment_circle_points(a, b, radius):
    d = b - a
    A = float(np.dot(d, d))
    if A <= 1e-18:
        return []
    B = 2.0 * float(np.dot(a, d))
    C = float(np.dot(a, a)) - radius * radius
    disc = B * B - 4.0 * A * C
    if disc < -1e-6:
        return []
    disc = max(0.0, disc)
    root = math.sqrt(disc)
    roots = [(-B - root) / (2.0 * A), (-B + root) / (2.0 * A)]
    out = []
    for t in roots:
        if -1e-9 <= t <= 1.0 + 1e-9:
            tt = max(0.0, min(1.0, t))
            out.append(a + d * tt)
    return out


def prove_crossings(args, result):
    pts = _arg(args, "pts")
    radius = float(_arg(args, "radius", 2000.0))
    if pts is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        if len(arr) < 2:
            return
        expected = []
        for a, b in zip(arr[:-1], arr[1:]):
            expected.extend(_segment_circle_points(a, b, radius))
        tol = max(2.0, radius * 1e-4)
        expected = _cluster_points(expected, tol)
        got = _cluster_points(list(result or []), tol)
        bad = len(expected) != len(got)
        if not bad:
            for p in expected:
                if not any(float(np.hypot(*(p - q))) <= tol for q in got):
                    bad = True
                    break
        if not bad:
            for q in got:
                if not any(float(np.hypot(*(p - q))) <= tol for p in expected):
                    bad = True
                    break
        if _allow("WATER.CROSSINGS.ALL", bad):
            emit(
                "WATER.CROSSINGS.ALL",
                req=["REQ-0002"],
                detail={
                    "bad": bool(bad),
                    "got_count": len(got),
                    "expected_count": len(expected),
                    "radius_m": radius,
                },
            )
    except Exception:
        return


def prove_clip_near(args, result):
    pts = _arg(args, "pts")
    limit = _arg(args, "limit_m")
    if pts is None or limit is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        expected = _polyline_inside_length(arr, float(limit))
        got = 0.0
        for piece in result or []:
            piece_arr = np.asarray(piece, dtype=float)
            if len(piece_arr) >= 2:
                diffs = np.diff(piece_arr, axis=0)
                got += float(np.hypot(diffs[:, 0], diffs[:, 1]).sum())
        bad = abs(got - expected) > 1.0
        if _allow("WATER.CLIP.NEAR", bad):
            emit(
                "WATER.CLIP.NEAR",
                req=["REQ-0003"],
                detail={
                    "bad": bool(bad),
                    "got": round(got, 2),
                    "expected": round(expected, 2),
                    "limit_m": float(limit),
                },
            )
    except Exception:
        return


def prove_measure_feature(args, result):
    if result is None:
        return
    if getattr(result, "geom", "line") != "area":
        return
    feature = _arg(args, "feature")

    river_fields = (
        "in_mountain",
        "out_mountain",
        "bend",
        "bend_kind",
        "curvature_radius_m",
        "straight_at_site",
        "loop",
        "flow_dem_dir",
        "flow_osm_dir",
        "flow_agree",
        "flow_chosen",
        "flow_rule",
        "flow_confidence",
        "water_mouth",
        "outflow_visible",
    )
    bad_fields = any(getattr(result, name, None) is not None for name in river_fields)
    if _allow("WATER.AREA.FIELDS", bad_fields):
        emit(
            "WATER.AREA.FIELDS",
            req=["REQ-0005"],
            detail={"bad": bool(bad_fields)},
        )

    holes = list(getattr(feature, "holes", None) or [])
    if not holes:
        wrong = False
    else:
        try:
            site_xy = np.asarray(_arg(args, "site_xy"), dtype=float)
            crs = _arg(args, "crs")
            exterior = _to_relative(getattr(feature, "coords"), crs, site_xy)
            hole_rings = [
                _to_relative(hole, crs, site_xy).tolist()
                for hole in holes
            ]
            from shapely.geometry import Point, Polygon

            poly = Polygon(exterior.tolist(), hole_rings)
            if not poly.is_valid:
                poly = poly.buffer(0)
            expected = bool(poly.contains(Point(0.0, 0.0)))
            got = getattr(result, "site_inside", None)
            wrong = got is not None and bool(got) != expected
        except Exception:
            wrong = False
    if _allow("WATER.AREA.INSIDE", wrong):
        emit(
            "WATER.AREA.INSIDE",
            req=["REQ-0004"],
            detail={
                "bad": bool(wrong),
                "has_holes": bool(holes),
                "got": getattr(result, "site_inside", None),
            },
        )


def _coast_expected(payload, lat, lon):
    lines = _payload_geometry_lines(payload)
    if not lines:
        return None
    try:
        tr = _aeqd_transformer(lat, lon)
        best = None
        for _, pts in lines:
            xy = _transform_line(tr, pts)
            dist = _min_distance_origin(xy)
            if dist is not None and (best is None or dist < best):
                best = dist
        return best
    except Exception:
        return None


def prove_nearest_coast_m(args, result):
    payload = _arg(args, "payload")
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    if lat is None or lon is None:
        return
    expected = _coast_expected(payload, float(lat), float(lon))
    if expected is None:
        return
    try:
        got = None if result is None else float(result)
        if got is None:
            bad = True
        else:
            tolerance = max(50.0, 0.1 * expected)
            bad = abs(got - expected) > tolerance
        if _allow("WATER.COAST.DIST", bad):
            emit(
                "WATER.COAST.DIST",
                req=["REQ-0006"],
                detail={
                    "bad": bool(bad),
                    "got": None if got is None else round(got, 1),
                    "expected": round(expected, 1),
                },
            )
    except Exception:
        return


def prove_clip_coast(args, result):
    payload = _arg(args, "payload")
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    max_m = float(_arg(args, "max_m", 9000.0))
    if payload is None or lat is None or lon is None:
        return
    lines = _payload_geometry_lines(payload)
    if not lines:
        return
    try:
        tr = _aeqd_transformer(float(lat), float(lon))
        expected_keep = set()
        for el, pts in lines:
            xy = _transform_line(tr, pts)
            dist = _min_distance_origin(xy)
            if dist is not None and dist <= max_m:
                expected_keep.add(_element_key(el))
        kept = set()
        if isinstance(result, dict):
            for el in result.get("elements") or []:
                kept.add(_element_key(el))
        missing = sorted(expected_keep - kept)
        bad = bool(missing)
        if _allow("WATER.CLIP.COAST", bad):
            emit(
                "WATER.CLIP.COAST",
                req=["REQ-0007"],
                detail={
                    "bad": bool(bad),
                    "missing": len(missing),
                    "expected_keep": len(expected_keep),
                    "kept": len(kept),
                },
            )
    except Exception:
        return


def prove_parse_features(args, result):
    payload = _arg(args, "payload")
    lat = _arg(args, "lat")
    lon = _arg(args, "lon")
    if payload is None or lat is None or lon is None:
        return
    try:
        radius = float(_arg(args, "radius_m", 8000.0))
        way_ids = {
            el.get("id")
            for el in payload.get("elements") or []
            if el.get("type") == "way" and el.get("id") is not None
        }
        relation_only = 0
        waterway_kinds = {"river", "stream", "canal", "drain", "ditch"}
        for el in payload.get("elements") or []:
            if el.get("type") != "relation":
                continue
            tags = el.get("tags") or {}
            ww = tags.get("waterway")
            if ww not in waterway_kinds:
                continue
            if tags.get("natural") == "water" or ww == "riverbank":
                continue
            refs = set()
            for member in el.get("members") or []:
                if member.get("type") != "way":
                    continue
                role = str(member.get("role") or "").lower()
                if role in {"inner", "outer"}:
                    continue
                ref = member.get("ref")
                if ref in way_ids or ref in refs:
                    continue
                geom = member.get("geometry") or []
                near = False
                for point in geom:
                    if point.get("lon") is None or point.get("lat") is None:
                        continue
                    if _near_lonlat(
                        float(point["lon"]), float(point["lat"]),
                        float(lat), float(lon), radius + 100.0
                    ):
                        near = True
                        break
                if near:
                    refs.add(ref)
                    relation_only += 1
        line_near = 0
        for feat in result or []:
            if getattr(feat, "geom", "line") != "line":
                continue
            coords = getattr(feat, "coords", None) or []
            if any(
                _near_lonlat(float(c[0]), float(c[1]), float(lat), float(lon), radius + 100.0)
                for c in coords
            ):
                line_near += 1
        bad = relation_only > 0 and line_near == 0
        if _allow("WATER.PARSE.REL", bad):
            emit(
                "WATER.PARSE.REL",
                req=["REQ-0008"],
                detail={
                    "bad": bool(bad),
                    "relation_only_members": relation_only,
                    "line_features_near": line_near,
                },
            )
    except Exception:
        return


def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    try:
        ratio = float(result.get("ratio") or 0.0)
        gap = float(result.get("gap_m") or 0.0)
        along = float(result.get("along_m") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        area_m2 = float(result.get("area_m2") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        bad = False
        if gap > 0.0:
            if abs(ratio - along / gap) > 0.05:
                bad = True
            if abs(area_k - area_m2 / (gap * gap)) > 0.02:
                bad = True
        if bool(result.get("is_loop")):
            if ratio < 2.99 or turn < 179.9 or area_k < 0.0495:
                bad = True
        if result.get("confidence") not in {"low", "medium", "high"}:
            bad = True
        if _allow("WATER.LOOP.CRITERIA", bad):
            emit(
                "WATER.LOOP.CRITERIA",
                req=["REQ-0009"],
                detail={
                    "bad": bool(bad),
                    "is_loop": bool(result.get("is_loop")),
                    "ratio": round(ratio, 3),
                    "turn_deg": round(turn, 1),
                    "area_k": round(area_k, 3),
                },
            )
    except Exception:
        return


def prove_loop_confidence(args, result):
    ratio = _arg(args, "ratio")
    turn = _arg(args, "turn_deg")
    area_k = _arg(args, "area_k")
    if ratio is None or turn is None or area_k is None:
        return
    if not isinstance(result, (tuple, list)) or len(result) != 2:
        return
    try:
        margins, confidence = result
        expected = {
            "ratio": float(ratio) / 3.0 - 1.0,
            "turn": float(turn) / 180.0 - 1.0,
            "area": float(area_k) / 0.05 - 1.0,
        }
        worst = min(expected.values())
        expected_conf = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        bad = confidence != expected_conf
        for key, value in expected.items():
            if abs(float(margins.get(key, 0.0)) - round(value, 3)) > 0.002:
                bad = True
        if _allow("WATER.LOOP.CONF", bad):
            emit(
                "WATER.LOOP.CONF",
                req=["REQ-0009"],
                detail={
                    "bad": bool(bad),
                    "confidence": confidence,
                    "expected_confidence": expected_conf,
                },
            )
    except Exception:
        return


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    try:
        cs = int(result.get("capped_sides") or 0)
        bad = False
        if bool(result.get("width_capped")) != (cs > 0):
            bad = True
        closure = result.get("closure_index")
        enclosure = result.get("enclosure")
        reason = result.get("closure_reason")
        if cs >= 2:
            if closure is not None or reason != "flat_valley":
                bad = True
        else:
            if closure is not None and enclosure is not None:
                expected = round(float(enclosure) / (1.0 + float(enclosure)), 3)
                if abs(float(closure) - expected) > 0.002:
                    bad = True
            if closure is None and reason != "flat_valley":
                bad = True
        if closure is not None and not (0.0 <= float(closure) < 1.0):
            bad = True
        if cs > 0 or (enclosure is not None and float(enclosure) < 0.05):
            expected_conf = "low"
        elif float(enclosure or 0.0) >= 0.2:
            expected_conf = "high"
        else:
            expected_conf = "medium"
        if result.get("closure_confidence") != expected_conf:
            bad = True
        if _allow("WATER.MOUTH.FORMULA", bad):
            emit(
                "WATER.MOUTH.FORMULA",
                req=["REQ-0010"],
                detail={
                    "bad": bool(bad),
                    "capped_sides": cs,
                    "closure_index": closure,
                    "enclosure": enclosure,
                    "closure_confidence": result.get("closure_confidence"),
                },
            )
    except Exception:
        return


def prove_find_confluences(args, result):
    features = _arg(args, "features") or []
    radius = float(_arg(args, "radius_m", 8000.0))
    max_per_line = int(_arg(args, "max_per_line", 5))
    if not isinstance(result, dict):
        return
    try:
        identifiers = set()
        for idx, feat in enumerate(features):
            for attr in ("uid", "key", "name"):
                value = getattr(feat, attr, None)
                if value:
                    identifiers.add(str(value))
            osm_type = getattr(feat, "osm_type", None)
            osm_id = getattr(feat, "osm_id", None)
            if osm_type and osm_id is not None:
                identifiers.add(f"osm-{osm_type}-{osm_id}-{idx}")
        bad = False
        for key, items in result.items():
            if str(key) not in identifiers:
                bad = True
            if len(items) > max_per_line:
                bad = True
            distances = []
            for item in items:
                dist = item.get("dist_m")
                if dist is None or float(dist) > radius + 1.0:
                    bad = True
                else:
                    distances.append(float(dist))
                if item.get("kind") not in {
                    "confluence", "culvert_outfall", "canal_junction"
                }:
                    bad = True
                if str(item.get("with")) not in identifiers:
                    bad = True
                if not item.get("mountain"):
                    bad = True
            if distances != sorted(distances):
                bad = True
        if _allow("WATER.CONFLUENCES", bad):
            emit(
                "WATER.CONFLUENCES",
                req=["REQ-0011"],
                detail={
                    "bad": bool(bad),
                    "lines_in_result": len(result),
                },
            )
    except Exception:
        return


def prove_measure_water(args, result):
    if result is None:
        return
    try:
        radius = float(_arg(args, "radius_m", 8000.0))
        items = list(result)
        bad = False
        nearest = []
        seen_named = set()
        for metric in items:
            value = getattr(metric, "nearest_m", None)
            if value is None:
                bad = True
            else:
                nearest.append(float(value))
                if float(value) > radius + 1.0:
                    bad = True
            name = getattr(metric, "name", None)
            geom = getattr(metric, "geom", "line")
            if name:
                key = (str(name), geom)
                if key in seen_named:
                    bad = True
                seen_named.add(key)
            hidden_share = getattr(metric, "hidden_share", None)
            visible = getattr(metric, "visible", None)
            if hidden_share is not None and visible is not None:
                if bool(visible) != (float(hidden_share) < 0.8):
                    bad = True
            if int(getattr(metric, "pieces", 1) or 1) < 1:
                bad = True
        if nearest != sorted(nearest):
            bad = True
        if _allow("WATER.MEASURE.RESULTS", bad):
            emit(
                "WATER.MEASURE.RESULTS",
                req=["REQ-0012"],
                detail={
                    "bad": bool(bad),
                    "count": len(items),
                },
            )
    except Exception:
        return


def prove_model_facing(args, result):
    measured = _arg(args, "measured")
    if not isinstance(measured, dict):
        return
    try:
        facing = result[0] if isinstance(result, (tuple, list)) and result else None
        sectors = measured.get("sectors") or []
        seen = []
        for sector in sectors:
            rings = sector.get("rings") or []
            if len(rings) <= 2:
                continue
            value = (rings[2] or {}).get("max_rel_elev_m")
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                seen.append(sector)
        if not seen:
            expected = None
        else:
            best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
            from geosite import geo

            idx = geo.MOUNTAINS.index(best["mountain"])
            expected = (idx * 15.0 + 180.0) % 360.0
        if expected is None or facing is None:
            bad = expected is not None or facing is not None
        else:
            diff = abs(((float(facing) - float(expected) + 180.0) % 360.0) - 180.0)
            bad = diff > 0.05
        if _allow("ORIENT.MODEL", bad):
            emit(
                "ORIENT.MODEL",
                req=["REQ-0013"],
                detail={
                    "bad": bool(bad),
                    "facing": None if facing is None else round(float(facing), 2),
                    "expected": None if expected is None else round(float(expected), 2),
                },
            )
    except Exception:
        return


def prove_one_entry_per_name(args, result):
    metrics = _arg(args, "metrics") or []
    if not isinstance(result, list):
        return
    try:
        def key_of(metric):
            name = getattr(metric, "name", None)
            ident = getattr(metric, "id", None)
            geom = getattr(metric, "geom", "line")
            return ((_norm_name(name) or ident), geom)

        input_counts = Counter(key_of(metric) for metric in metrics)
        output_counts = Counter(key_of(metric) for metric in result)
        bad = set(input_counts) != set(output_counts)
        if any(count != 1 for count in output_counts.values()):
            bad = True
        for metric in result:
            key = key_of(metric)
            pieces = int(getattr(metric, "pieces", 1) or 1)
            if pieces < 1:
                bad = True
            expected_pieces = input_counts.get(key, 1)
            if expected_pieces > 1 and pieces != expected_pieces:
                bad = True
        if _allow("WATER.ONE_ENTRY.PIECES", bad):
            emit(
                "WATER.ONE_ENTRY.PIECES",
                req=["REQ-0014"],
                detail={
                    "bad": bool(bad),
                    "input_groups": len(input_counts),
                    "output_groups": len(output_counts),
                },
            )
    except Exception:
        return


PROVE = {
    "geosite.water:_coverage_m": prove_coverage_m,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:nearest_coast_m": prove_nearest_coast_m,
    "geosite.water:clip_coast": prove_clip_coast,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite import cli


LAT = 51.5138
LON = -0.0984
CRS = 32630

_FWD = Transformer.from_crs("EPSG:4326", f"EPSG:{CRS}", always_xy=True)
_INV = Transformer.from_crs(f"EPSG:{CRS}", "EPSG:4326", always_xy=True)
_SITE_X, _SITE_Y = _FWD.transform(LON, LAT)
_SITE_XY = np.array([_SITE_X, _SITE_Y], dtype=float)


def _ll_from_xy(x: float, y: float) -> tuple[float, float]:
    lon, lat = _INV.transform(x, y)
    return float(lon), float(lat)


def _ll_from_offset(dx: float, dy: float) -> tuple[float, float]:
    return _ll_from_xy(_SITE_X + dx, _SITE_Y + dy)


def _square_ring(half: float):
    offsets = [
        (-half, -half),
        (half, -half),
        (half, half),
        (-half, half),
        (-half, -half),
    ]
    return [_ll_from_offset(dx, dy) for dx, dy in offsets]


def test_scenario_geometry_edges():
    # _coverage_m: отрезок входит в круг 2 км, середина уже снаружи.
    inside_then_out = [_ll_from_offset(100.0, 0.0), _ll_from_offset(5000.0, 0.0)]
    water._coverage_m(inside_then_out, _SITE_XY, CRS, 2000.0)
    # Корректный полностью внутренний отрезок.
    inside = [_ll_from_offset(-500.0, 0.0), _ll_from_offset(500.0, 0.0)]
    water._coverage_m(inside, _SITE_XY, CRS, 2000.0)

    # Пересечения окружности: оба конца снаружи, отрезок проходит через круг.
    pts_outside = np.array([[-5000.0, 0.0], [5000.0, 0.0]])
    water._crossings_with_circle(pts_outside, 2000.0)
    # Один конец внутри, один снаружи.
    pts_mixed = np.array([[-1000.0, 0.0], [3000.0, 0.0]])
    water._crossings_with_circle(pts_mixed, 2000.0)

    # clip_near: тот же случай с двумя внешними концами и корректный внутренний кусок.
    water.clip_near(pts_outside, 2000.0)
    water.clip_near(np.array([[-500.0, 0.0], [500.0, 0.0]]), 2000.0)


def test_scenario_area_hole_and_fields():
    # Водоём без дыры: участок внутри воды.
    outer = _square_ring(400.0)
    plain = water.Feature(
        osm_id=1001,
        osm_type="way",
        name="Test Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        source="test",
    )
    water.measure_feature(
        plain,
        site_xy=_SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )

    # Водоём с островом-дырой: участок на острове, а не на воде.
    hole = _square_ring(80.0)
    island = water.Feature(
        osm_id=1002,
        osm_type="way",
        name="Pond With Island",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[hole],
        source="test",
    )
    water.measure_feature(
        island,
        site_xy=_SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )


def test_scenario_coast_segments():
    # Горизонтальный отрезок берега проходит в километре от участка,
    # а его вершины — за десятки километров.
    long_coast = {
        "elements": [
            {
                "type": "way",
                "id": 7001,
                "geometry": [
                    {"lat": 51.52, "lon": -0.5},
                    {"lat": 51.52, "lon": 0.5},
                ],
            }
        ]
    }
    water.nearest_coast_m(long_coast, LAT, LON)
    water.clip_coast(long_coast, LAT, LON, max_m=9000.0)

    # Короткая линия рядом с участком — корректный случай.
    short_coast = {
        "elements": [
            {
                "type": "way",
                "id": 7002,
                "geometry": [
                    {"lat": 51.5143, "lon": -0.0989},
                    {"lat": 51.5143, "lon": -0.0979},
                ],
            }
        ]
    }
    water.nearest_coast_m(short_coast, LAT, LON)
    water.clip_coast(short_coast, LAT, LON, max_m=9000.0)


def test_scenario_relation_and_loop():
    # Линейное отношение водотока без отдельных way в ответе.
    relation_payload = {
        "elements": [
            {
                "type": "relation",
                "id": 9001,
                "tags": {
                    "type": "waterway",
                    "waterway": "river",
                    "name": "Relation River",
                },
                "members": [
                    {
                        "type": "way",
                        "ref": 90011,
                        "role": "main_stream",
                        "geometry": [
                            {"lat": 51.5100, "lon": -0.1100},
                            {"lat": 51.5100, "lon": -0.0900},
                        ],
                    }
                ],
            }
        ]
    }
    water.parse_features(relation_payload, lat=LAT, lon=LON, radius_m=8000.0)
    # Пустой ответ — корректный случай для проверки отсутствия ложного срабатывания.
    water.parse_features({"elements": []}, lat=LAT, lon=LON, radius_m=8000.0)

    # Петля: почти замкнутая окружность, длина много больше разрыва.
    angles = np.linspace(0.0, 2.0 * math.pi - 0.15, 120)
    radius = 500.0
    loop_pts = np.column_stack([
        2000.0 + radius * np.cos(angles),
        radius * np.sin(angles),
    ])
    water._detect_loop(loop_pts, offset_deg=0.0)


def test_scenario_mouth_and_confluences():
    class FlatGrid:
        def point_value(self, x, y):  # noqa: ARG002
            return 0.0

    water._water_mouth(
        FlatGrid(),
        np.array([1000.0, 0.0]),
        np.array([0.0, 0.0]),
        _SITE_XY,
        offset_deg=0.0,
    )

    a = water.Feature(
        osm_id=201,
        osm_type="way",
        name="A",
        kind="river",
        tags={"waterway": "river"},
        coords=[_ll_from_offset(-1000.0, 0.0), _ll_from_offset(1000.0, 0.0)],
        closed=False,
        geom="line",
        source="test",
    )
    b = water.Feature(
        osm_id=202,
        osm_type="way",
        name="B",
        kind="river",
        tags={"waterway": "river"},
        coords=[_ll_from_offset(0.0, -1000.0), _ll_from_offset(0.0, 1000.0)],
        closed=False,
        geom="line",
        source="test",
    )
    water.find_confluences(
        [a, b],
        site_xy=_SITE_XY,
        crs=CRS,
        offset_deg=0.0,
        radius_m=8000.0,
    )

    # Ось по модели: гора на севере даёт фасад на юг.
    sectors = []
    from geosite import geo

    for name in geo.MOUNTAINS:
        value = 200.0 if name == "子" else 5.0
        sectors.append({
            "mountain": name,
            "rings": [
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": value},
            ],
        })
    cli._model_facing({"sectors": sectors})
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "_coverage_m относит к кругу весь отрезок по одной середине: отрезок 100–5000 м при радиусе 2 км даёт 0 вместо ~1900 м.",
  "REQ-0002#C1": "_crossings_with_circle пропускает отрезок, если оба его конца вне окружности, даже когда он проходит через круг: отрезок −5…+5 км при радиусе 2 км даёт 0 пересечений вместо двух.",
  "REQ-0003#C1": "clip_near не обнаруживает пересечение круга отрезком, у которого оба конца снаружи, и возвращает пустой список вместо кусков внутри круга.",
  "REQ-0004#C1": "_measure_waterbody считает site_inside только по внешнему кольцу и не вычитает дыры: участок на острове внутри озера получает site_inside=true.",
  "REQ-0006#C1": "nearest_coast_m / _coast_distance_m измеряют расстояние только до части вершин и не проецируют точку на отрезки береговой линии: длинный отрезок берега в ~0.7 км даёт расстояние в десятки километров.",
  "REQ-0007#C1": "clip_coast отбрасывает линию берега, если все её вершины дальше max_m, хотя сам отрезок проходит ближе max_m к участку.",
  "REQ-0008#C1": "parse_features при заданных lat/lon пропускает линейное отношение waterway=river через площадную сборку _assemble_relation; без отдельных way геометрия водотока теряется."
}
>>>
