<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 51650, "completion_tokens": 20118, "total_tokens": 71768, "prompt_tokens_details": {"cached_tokens": 41728}, "completion_tokens_details": {"reasoning_tokens": 10305}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01368428, "allowance": 0.00821057, "tokens": {"input": 9922, "output": 20118, "reasoning": 10305, "cache_read": 41728, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Доля воды по секторам считается аналитически в UTM по замкнутым площадным водным объектам, с вычитанием дыр и отбрасыванием объектов меньше 2000 м²; для всех 24 гор возвращается доля в диапазоне 0…1, а линейные русла — включая замкнутый waterway с area=no — площади не дают.",
    "source": "README.md, раздел «Вода» (доля воды, water_km, границы метода); docs/calc/water_share.md; docstrings sector_water_share и polygon_features в src/geosite/water_pack.py",
    "claims": [
      {
        "id": "C1",
        "text": "sector_water_share возвращает доли для всех 24 гор, каждая доля лежит в [0,1], а area_km2 не отрицательна.",
        "expect": [
          {
            "match": {
              "event": "SHARE.SHAPE",
              "detail.n_sectors": 24
            },
            "min": 1
          },
          {
            "none": {
              "event": "SHARE.SHAPE",
              "detail.max_share": {
                "gt": 1
              }
            }
          },
          {
            "none": {
              "event": "SHARE.SHAPE",
              "detail.min_share": {
                "lt": 0
              }
            }
          },
          {
            "none": {
              "event": "SHARE.SHAPE",
              "detail.area_km2": {
                "lt": 0
              }
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если на вход подан только линейный водоток с geom=line (в том числе замкнутый waterway=canal с area=no), площадь воды в кольце равна нулю и не попадает в доли секторов.",
        "expect": [
          {
            "match": {
              "event": "SHARE.CLOSED_LINE",
              "detail.line_only": true,
              "detail.area_km2": 0
            },
            "min": 1
          },
          {
            "none": {
              "event": "SHARE.CLOSED_LINE",
              "detail.line_only": true,
              "detail.area_km2": {
                "gt": 0
              }
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Полигон площадью меньше 2000 м² не учитывается как вода: polygons=0 и area_km2=0.",
        "expect": [
          {
            "match": {
              "event": "SHARE.SMALL",
              "detail.area_km2": 0,
              "detail.polygons": 0
            },
            "min": 1
          },
          {
            "none": {
              "event": "SHARE.SMALL",
              "detail.area_km2": {
                "gt": 0
              }
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "Площадь кольца считается за вычетом дыр: остров внутри водоёма не является водой.",
        "expect": [
          {
            "match": {
              "event": "SHARE.HOLES",
              "detail.abs_error_km2": {
                "lte": 0.01
              }
            },
            "min": 1
          },
          {
            "none": {
              "event": "SHARE.HOLES",
              "detail.abs_error_km2": {
                "gt": 0.01
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "linear_water_by_sector возвращает в каждом из 24 секторов кольца длину именно той части линейных водотоков, которая лежит внутри этого кольца и этого сектора, в километрах.",
    "source": "README.md, таблица «Вода» (water_km рядом с долей); docs/calc/water_share.md; docstring linear_water_by_sector в src/geosite/water_pack.py",
    "claims": [
      {
        "id": "C1",
        "text": "Суммарная длина по всем секторам равна геометрической длине линейных водотоков внутри кольца с точностью до округления.",
        "expect": [
          {
            "match": {
              "event": "LINEAR.DONE",
              "detail.abs_error_km": {
                "lte": 0.02
              }
            },
            "min": 1
          },
          {
            "none": {
              "event": "LINEAR.DONE",
              "detail.abs_error_km": {
                "gt": 0.02
              }
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Длина каждого сегмента распределяется по секторам по той части сегмента, которая действительно лежит в секторе; ошибка по любому сектору не превышает округления.",
        "expect": [
          {
            "match": {
              "event": "LINEAR.SECTOR",
              "detail.max_sector_error_km": {
                "lte": 0.002
              }
            },
            "min": 1
          },
          {
            "none": {
              "event": "LINEAR.SECTOR",
              "detail.max_sector_error_km": {
                "gt": 0.002
              }
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Длины по секторам неотрицательны.",
        "expect": [
          {
            "match": {
              "event": "LINEAR.DONE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "LINEAR.DONE",
              "detail.min_reported_km": {
                "lt": 0
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "polygon_features выбирает только замкнутые площадные водные объекты; незамкнутая линия и замкнутый waterway с area=no (geom=line) полигоном не становятся.",
    "source": "docstring polygon_features в src/geosite/water_pack.py; тесты E-017/E-018 в tests/test_water.py; docs/calc/water_share.md («Линия русла площади не имеет»)",
    "claims": [
      {
        "id": "C1",
        "text": "Среди возвращённых объектов нет объектов с geom, отличным от area (в частности, нет geom=line).",
        "expect": [
          {
            "match": {
              "event": "POLY.CHECK"
            },
            "min": 1
          },
          {
            "none": {
              "event": "POLY.CHECK",
              "detail.included_non_area": {
                "gt": 0
              }
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Незамкнутые координаты не возвращаются как полигон.",
        "expect": [
          {
            "match": {
              "event": "POLY.CHECK"
            },
            "min": 1
          },
          {
            "none": {
              "event": "POLY.CHECK",
              "detail.included_open": {
                "gt": 0
              }
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Замкнутый объект с geom=area не теряется при отборе.",
        "expect": [
          {
            "none": {
              "event": "POLY.CHECK",
              "detail.missed_closed_area": {
                "gt": 0
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "to_objects переносит измеренные признаки в WaterObject без потери пользовательских полей: все объекты сохраняются; у слияний сохраняются with, dist_m, mountain и kind; у водных врат — уверенность, enclosure и флаги упора; сохраняется причина приливности.",
    "source": "README.md, таблица «Вода» (слияния: расстояние, гора, тип; скрытая вода; приливность); комментарии R1/E-042/E-028 в src/geosite/water_pack.py; поля WaterObject",
    "claims": [
      {
        "id": "C1",
        "text": "Число WaterObject равно числу входных WaterMetrics.",
        "expect": [
          {
            "match": {
              "event": "PACK.COUNT",
              "detail.count_preserved": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "PACK.COUNT",
              "detail.count_preserved": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Тип слияния kind сохраняется в объекте слияния.",
        "expect": [
          {
            "match": {
              "event": "PACK.CONFLUENCE",
              "detail.kind_preserved": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "PACK.CONFLUENCE",
              "detail.kind_preserved": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Поля слияния with, dist_m и mountain сохраняются.",
        "expect": [
          {
            "match": {
              "event": "PACK.CONFLUENCE",
              "detail.core_preserved": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "PACK.CONFLUENCE",
              "detail.core_preserved": false
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "Поля водных врат (closure_confidence, width_capped, capped_sides, enclosure) доходят до объекта без искажения.",
        "expect": [
          {
            "match": {
              "event": "PACK.MOUTH",
              "detail.pair_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "PACK.MOUTH",
              "detail.pair_ok": false
            }
          }
        ]
      },
      {
        "id": "C5",
        "text": "Причина приливности tidal_reason сохраняется.",
        "expect": [
          {
            "match": {
              "event": "PACK.TIDAL",
              "detail.tidal_reason_preserved": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "PACK.TIDAL",
              "detail.tidal_reason_preserved": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Водные врата при упоре обеих сторон в предел дают closure_index=null и closure_reason=flat_valley; при любом упоре уверенность low; упёршаяся сторона не получает нулевую высоту борта, а остаётся без значения.",
    "source": "docs/calc/water_mouth.md (формула, flat_valley, closure_confidence, width_capped); tests/test_water.py, I-12",
    "claims": [
      {
        "id": "C1",
        "text": "При capped_sides=2 closure_index отсутствует, а причина равна flat_valley.",
        "expect": [
          {
            "match": {
              "event": "MOUTH.DONE",
              "detail.flat_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "MOUTH.DONE",
              "detail.flat_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "При capped_sides≥1 уверенность равна low.",
        "expect": [
          {
            "match": {
              "event": "MOUTH.DONE",
              "detail.capped_conf_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "MOUTH.DONE",
              "detail.capped_conf_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Число отсутствующих высот борта равно числу упёршихся сторон: упёршаяся сторона не пишется как 0.",
        "expect": [
          {
            "match": {
              "event": "MOUTH.DONE",
              "detail.capped_hills_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "MOUTH.DONE",
              "detail.capped_hills_ok": false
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

import numpy as np

from probe import emit


MOUNTAIN_NAMES = (
    "子", "癸", "丑", "艮", "寅", "甲",
    "卯", "乙", "辰", "巽", "巳", "丙",
    "午", "丁", "未", "坤", "申", "庚",
    "酉", "辛", "戌", "乾", "亥", "壬",
)


def _field(obj, name, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _as_dict(obj):
    """Приводит модель/объект к словарю с именами полей по алиасам (важно для поля `with`)."""
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    dump = getattr(obj, "model_dump", None)
    if callable(dump):
        try:
            return dump(by_alias=True)
        except TypeError:
            try:
                return dump()
            except Exception:
                pass
        except Exception:
            pass
    d = getattr(obj, "dict", None)
    if callable(d):
        try:
            return d(by_alias=True)
        except Exception:
            try:
                return d()
            except Exception:
                pass
    if hasattr(obj, "__dict__"):
        try:
            return {k: v for k, v in vars(obj).items()}
        except Exception:
            return {}
    return {}


def _dict_get(d, key):
    if not isinstance(d, dict):
        return None
    if key in d:
        return d[key]
    if key == "with":
        return d.get("with_")
    return None


def _coords(obj):
    return getattr(obj, "coords", None) or []


def _closed(coords) -> bool:
    try:
        if len(coords) < 4:
            return False
        return (
            abs(float(coords[0][0]) - float(coords[-1][0])) <= 1e-8
            and abs(float(coords[0][1]) - float(coords[-1][1])) <= 1e-8
        )
    except Exception:
        return False


def _to_utm_many(coords, crs):
    from pyproj import Transformer

    if isinstance(crs, str):
        crs_s = crs
    elif isinstance(crs, (int, np.integer)):
        crs_s = f"EPSG:{int(crs)}"
    else:
        crs_s = str(crs)

    tr = Transformer.from_crs("EPSG:4326", crs_s, always_xy=True)
    lons = [float(p[0]) for p in coords]
    lats = [float(p[1]) for p in coords]
    xs, ys = tr.transform(lons, lats)
    return np.column_stack((np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)))


def _raw_polygon_area_m2(feature, crs):
    from shapely.geometry import Polygon

    coords = _coords(feature)
    if len(coords) < 4:
        return None
    try:
        shell = _to_utm_many(coords, crs)
        holes = []
        for hole in (getattr(feature, "holes", None) or []):
            if hole:
                holes.append(_to_utm_many(hole, crs))
        geom = Polygon(shell, holes) if holes else Polygon(shell)
        if not geom.is_valid:
            geom = geom.buffer(0)
        return float(geom.area)
    except Exception:
        return None


def _sector_name(bearing_deg: float, offset_deg: float = 0.0) -> str:
    bearing = (bearing_deg + offset_deg) % 360.0
    idx = int((bearing + 7.5) // 15.0) % 24
    return MOUNTAIN_NAMES[idx]


def _segment_expected_length(p0, p1, r0, r1, *, do_sector):
    dx = float(p1[0] - p0[0])
    dy = float(p1[1] - p0[1])
    length = math.hypot(dx, dy)
    if length <= 0.0:
        return 0.0, {}

    p0x = float(p0[0])
    p0y = float(p0[1])
    a = dx * dx + dy * dy
    b = p0x * dx + p0y * dy
    c0 = p0x * p0x + p0y * p0y

    ts = [0.0, 1.0]

    for radius in (r0, r1):
        if radius < 0:
            continue
        cc = c0 - radius * radius
        disc = b * b - a * cc
        if disc >= -1e-9:
            disc = max(0.0, disc)
            root = math.sqrt(disc)
            for t in ((-b - root) / a, (-b + root) / a):
                if 1e-12 < t < 1.0 - 1e-12:
                    ts.append(float(t))

    if do_sector:
        for k in range(24):
            theta = math.radians(7.5 + 15.0 * k)
            ux = math.sin(theta)
            uy = math.cos(theta)
            ar = dx * uy - dy * ux
            br = p0x * uy - p0y * ux
            if abs(ar) <= 1e-12:
                continue
            t = -br / ar
            if not (1e-12 < t < 1.0 - 1e-12):
                continue
            vx = p0x + dx * t
            vy = p0y + dy * t
            if vx * ux + vy * uy > 0.0:
                ts.append(float(t))

    ts.sort()
    uniq = []
    for t in ts:
        if not uniq or abs(t - uniq[-1]) > 1e-10:
            uniq.append(t)

    total_m = 0.0
    by_sector = {}
    for ta, tb in zip(uniq[:-1], uniq[1:]):
        if tb - ta <= 1e-12:
            continue
        tm = (ta + tb) / 2.0
        vx = p0x + dx * tm
        vy = p0y + dy * tm
        dist = math.hypot(vx, vy)
        if not (r0 <= dist < r1):
            continue
        part = (tb - ta) * length
        total_m += part
        if do_sector:
            bearing = math.degrees(math.atan2(vx, vy))
            name = _sector_name(bearing, 0.0)
            by_sector[name] = by_sector.get(name, 0.0) + part
    return total_m, by_sector


def _expected_linear(features, crs, site_xy, ring_m, *, do_sector):
    r0, r1 = float(ring_m[0]), float(ring_m[1])
    site = np.asarray(site_xy, dtype=float).reshape(-1)[:2]
    total_m = 0.0
    by_sector = {name: 0.0 for name in MOUNTAIN_NAMES}

    for f in features:
        coords = _coords(f)
        geom = getattr(f, "geom", None)
        if geom == "area":
            continue
        if geom is None and _closed(coords):
            continue
        if len(coords) < 2:
            continue
        try:
            pts = _to_utm_many(coords, crs) - site
        except Exception:
            continue
        for i in range(len(pts) - 1):
            part_m, parts = _segment_expected_length(
                pts[i], pts[i + 1], r0, r1, do_sector=do_sector
            )
            total_m += part_m
            if do_sector:
                for name, value in parts.items():
                    by_sector[name] += value

    return total_m / 1000.0, {k: v / 1000.0 for k, v in by_sector.items()}


def prove_polygon_features(args, result):
    features = args.get("features") or []
    try:
        features = list(features)
    except Exception:
        features = []
    out = list(result) if isinstance(result, (list, tuple)) else []
    out_ids = {id(x) for x in out}

    included_non_area = 0
    included_open = 0
    for x in out:
        geom = getattr(x, "geom", None)
        if geom is not None and geom != "area":
            included_non_area += 1
        if not _closed(_coords(x)):
            included_open += 1

    missed_closed_area = 0
    for f in features:
        if getattr(f, "geom", None) == "area" and _closed(_coords(f)):
            if id(f) not in out_ids:
                missed_closed_area += 1

    emit(
        "POLY.CHECK",
        req=["REQ-0003"],
        detail={
            "n_in": len(features),
            "n_out": len(out),
            "included_non_area": int(included_non_area),
            "included_open": int(included_open),
            "missed_closed_area": int(missed_closed_area),
        },
    )


def prove_sector_water_share(args, result):
    if not isinstance(result, dict):
        return

    by_mountain = result.get("by_mountain") or {}
    vals = []
    for value in by_mountain.values():
        try:
            vals.append(float(value))
        except Exception:
            pass

    area_km2 = float(result.get("area_km2") or 0.0)
    ring_km2 = float(result.get("ring_km2") or 0.0)

    emit(
        "SHARE.SHAPE",
        req=["REQ-0001"],
        detail={
            "n_sectors": int(len(by_mountain)),
            "min_share": float(min(vals)) if vals else 0.0,
            "max_share": float(max(vals)) if vals else 0.0,
            "area_km2": area_km2,
            "ring_km2": ring_km2,
        },
    )

    features = args.get("features") or []
    try:
        features = list(features)
    except Exception:
        features = []
    crs = args.get("crs")
    site_xy = args.get("site_xy")

    area_features = [f for f in features if getattr(f, "geom", None) == "area"]
    has_area = bool(area_features)

    closed_lines = [
        f for f in features
        if getattr(f, "geom", None) == "line" and _closed(_coords(f))
    ]
    if closed_lines:
        emit(
            "SHARE.CLOSED_LINE",
            req=["REQ-0001"],
            detail={
                "line_only": not has_area,
                "area_km2": area_km2,
                "closed_lines": int(len(closed_lines)),
            },
        )

    if area_features and crs is not None:
        raw_areas = []
        for f in area_features:
            raw_areas.append(_raw_polygon_area_m2(f, crs))
        if all(a is not None for a in raw_areas):
            min_area = float(args.get("min_area_m2", 2000.0) or 2000.0)
            if raw_areas and all(float(a) < min_area for a in raw_areas):
                emit(
                    "SHARE.SMALL",
                    req=["REQ-0001"],
                    detail={
                        "area_km2": area_km2,
                        "polygons": int(result.get("polygons") or 0),
                        "n_small": int(len(raw_areas)),
                    },
                )

            if len(area_features) == 1 and site_xy is not None:
                f = area_features[0]
                holes = getattr(f, "holes", None) or []
                ring_m = args.get("ring_m") or (0.0, 0.0)
                r0, r1 = float(ring_m[0]), float(ring_m[1])
                if holes and r0 <= 1e-9 and raw_areas[0] is not None:
                    try:
                        site = np.asarray(site_xy, dtype=float).reshape(-1)[:2]
                        pts = _to_utm_many(_coords(f), crs) - site
                        max_r = float(np.hypot(pts[:, 0], pts[:, 1]).max())
                        if max_r < r1:
                            expected = float(raw_areas[0]) / 1e6
                            delta = abs(area_km2 - expected)
                            emit(
                                "SHARE.HOLES",
                                req=["REQ-0001"],
                                detail={
                                    "expected_area_km2": expected,
                                    "area_km2": area_km2,
                                    "abs_error_km2": delta,
                                },
                            )
                    except Exception:
                        pass


def prove_linear_water_by_sector(args, result):
    if not isinstance(result, dict):
        return

    features = args.get("features") or []
    try:
        features = list(features)
    except Exception:
        features = []
    crs = args.get("crs")
    site_xy = args.get("site_xy")
    ring_m = args.get("ring_m")
    if crs is None or site_xy is None or ring_m is None:
        return

    lat = args.get("lat")
    lon = args.get("lon")
    do_sector = lat is None or lon is None

    try:
        expected_total, expected_by = _expected_linear(
            features, crs, site_xy, ring_m, do_sector=do_sector
        )
    except Exception:
        return

    vals = []
    for value in result.values():
        try:
            vals.append(float(value))
        except Exception:
            pass
    reported_total = float(sum(vals))
    min_reported = float(min(vals)) if vals else 0.0
    abs_error = abs(reported_total - expected_total)

    emit(
        "LINEAR.DONE",
        req=["REQ-0002"],
        detail={
            "expected_total_km": expected_total,
            "reported_total_km": reported_total,
            "abs_error_km": abs_error,
            "min_reported_km": min_reported,
        },
    )

    if do_sector:
        max_error = 0.0
        for name in MOUNTAIN_NAMES:
            try:
                reported = float(result.get(name, 0.0) or 0.0)
            except Exception:
                reported = 0.0
            err = abs(reported - expected_by.get(name, 0.0))
            if err > max_error:
                max_error = err
        emit(
            "LINEAR.SECTOR",
            req=["REQ-0002"],
            detail={
                "max_sector_error_km": float(max_error),
                "reported_total_km": reported_total,
                "expected_total_km": expected_total,
            },
        )


def _num_equal(a, b, eps=1e-6) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    try:
        return abs(float(a) - float(b)) <= eps
    except Exception:
        return a == b


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    try:
        metrics = list(metrics)
    except Exception:
        metrics = []
    objects = list(result) if isinstance(result, (list, tuple)) else []

    emit(
        "PACK.COUNT",
        req=["REQ-0004"],
        detail={
            "n_in": len(metrics),
            "n_out": len(objects),
            "count_preserved": len(metrics) == len(objects),
        },
    )

    for metric, obj in zip(metrics, objects):
        in_confs = _field(metric, "confluences", []) or []
        out_confs = _field(obj, "confluences", []) or []

        for c_in, c_out in zip(in_confs, out_confs):
            di = _as_dict(c_in)
            do = _as_dict(c_out)

            kind_in = _dict_get(di, "kind")
            kind_out = _dict_get(do, "kind")

            with_ok = _dict_get(di, "with") == _dict_get(do, "with")
            dist_ok = _num_equal(_dict_get(di, "dist_m"), _dict_get(do, "dist_m"))
            mountain_ok = _dict_get(di, "mountain") == _dict_get(do, "mountain")

            emit(
                "PACK.CONFLUENCE",
                req=["REQ-0004"],
                detail={
                    "kind_in": kind_in,
                    "kind_out": kind_out,
                    "kind_preserved": kind_in == kind_out,
                    "core_preserved": bool(with_ok and dist_ok and mountain_ok),
                },
            )

        in_mouth = _field(metric, "water_mouth", None)
        out_mouth = _field(obj, "water_mouth", None)
        if in_mouth is not None:
            confidence_ok = (
                _field(in_mouth, "closure_confidence", None)
                == _field(out_mouth, "closure_confidence", None)
            )
            width_capped_ok = (
                _field(in_mouth, "width_capped", None)
                == _field(out_mouth, "width_capped", None)
            )
            capped_ok = (
                _field(in_mouth, "capped_sides", None)
                == _field(out_mouth, "capped_sides", None)
            )
            enclosure_ok = _num_equal(
                _field(in_mouth, "enclosure", None),
                _field(out_mouth, "enclosure", None),
            )
            emit(
                "PACK.MOUTH",
                req=["REQ-0004"],
                detail={
                    "closure_confidence_match": bool(confidence_ok),
                    "width_capped_match": bool(width_capped_ok),
                    "capped_sides_match": bool(capped_ok),
                    "enclosure_match": bool(enclosure_ok),
                    "pair_ok": bool(
                        confidence_ok and width_capped_ok and capped_ok and enclosure_ok
                    ),
                },
            )

        tidal_reason_in = _field(metric, "tidal_reason", None)
        if tidal_reason_in is not None:
            tidal_reason_out = _field(obj, "tidal_reason", None)
            emit(
                "PACK.TIDAL",
                req=["REQ-0004"],
                detail={
                    "tidal_reason_in": tidal_reason_in,
                    "tidal_reason_out": tidal_reason_out,
                    "tidal_reason_preserved": tidal_reason_in == tidal_reason_out,
                },
            )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return

    try:
        capped = int(result.get("capped_sides") or 0)
    except Exception:
        capped = 0

    flat_ok = None
    if capped >= 2:
        flat_ok = (
            result.get("closure_index") is None
            and result.get("closure_reason") == "flat_valley"
        )

    capped_conf_ok = None
    hills_ok = None
    if capped >= 1:
        capped_conf_ok = result.get("closure_confidence") == "low"
        none_hills = (
            int(result.get("left_hill_m") is None)
            + int(result.get("right_hill_m") is None)
        )
        hills_ok = (none_hills == capped)

    emit(
        "MOUTH.DONE",
        req=["REQ-0005"],
        detail={
            "capped_sides": capped,
            "flat_ok": flat_ok,
            "capped_conf_ok": capped_conf_ok,
            "capped_hills_ok": hills_ok,
            "closure_index": result.get("closure_index"),
            "closure_reason": result.get("closure_reason"),
            "closure_confidence": result.get("closure_confidence"),
        },
    )


PROVE = {
    "geosite.water_pack:polygon_features": prove_polygon_features,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
    "geosite.water_pack:linear_water_by_sector": prove_linear_water_by_sector,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water:_water_mouth": prove_water_mouth,
}
>>>
<<<FILE test_scenario.py
import math

import numpy as np

from geosite import geo, water, water_pack
from geosite.water import Feature, WaterMetrics


LAT = 51.5
LON = 0.0


def _offset_point(dx_m, dy_m):
    lon = LON + dx_m / (111320.0 * math.cos(math.radians(LAT)))
    lat = LAT + dy_m / 111320.0
    return (lon, lat)


def _square(lat, lon, half_m):
    dlat = half_m / 111320.0
    dlon = half_m / (111320.0 * math.cos(math.radians(lat)))
    return [
        (lon - dlon, lat - dlat),
        (lon + dlon, lat - dlat),
        (lon + dlon, lat + dlat),
        (lon - dlon, lat + dlat),
        (lon - dlon, lat - dlat),
    ]


def _circle(lat, lon, radius_m, steps=48):
    pts = []
    dlon_scale = 111320.0 * math.cos(math.radians(lat))
    for k in range(steps + 1):
        a = 2.0 * math.pi * k / steps
        east = radius_m * math.sin(a)
        north = radius_m * math.cos(a)
        pts.append((lon + east / dlon_scale, lat + north / 111320.0))
    return pts


def _line_feature(osm_id, name, coords, kind="river"):
    f = Feature(osm_id, "way", name, kind, {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    f.geom = "line"
    return f


def _area_feature(osm_id, name, coords, kind="lake", holes=None):
    f = Feature(osm_id, "way", name, kind, {"natural": "water"}, coords, True)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    f.geom = "area"
    if holes is not None:
        f.holes = holes
    return f


def test_scenario_closed_waterway_is_not_area():
    epsg = geo.utm_epsg(LAT, LON)
    site = water.to_utm([(LON, LAT)], epsg)[0]

    closed_line = _line_feature(
        9001,
        "Closed Canal",
        _circle(LAT, LON, 1000.0),
        kind="canal",
    )

    water_pack.polygon_features([closed_line])
    water_pack.sector_water_share(
        [closed_line],
        crs=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )
    water_pack.linear_water_by_sector(
        [closed_line],
        crs=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )


def test_scenario_linear_length_is_clipped_to_ring_and_sectors():
    epsg = geo.utm_epsg(LAT, LON)
    site = water.to_utm([(LON, LAT)], epsg)[0]

    northward = _line_feature(
        9002,
        "Northward",
        [_offset_point(0.0, 0.0), _offset_point(0.0, 3000.0)],
        kind="river",
    )
    water_pack.linear_water_by_sector(
        [northward],
        crs=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )

    diagonal = _line_feature(
        9006,
        "Diagonal",
        [_offset_point(-800.0, -800.0), _offset_point(800.0, 800.0)],
        kind="river",
    )
    water_pack.linear_water_by_sector(
        [diagonal],
        crs=epsg,
        site_xy=site,
        ring_m=(0.0, 2000.0),
    )


def test_scenario_sector_water_share_small_pond_and_hole():
    epsg = geo.utm_epsg(LAT, LON)
    site = water.to_utm([(LON, LAT)], epsg)[0]

    small = _area_feature(
        9004,
        "Small Pond",
        _square(LAT, LON, 20.0),
        kind="lake",
    )
    water_pack.sector_water_share(
        [small],
        crs=epsg,
        site_xy=site,
        ring_m=(0.0, 2000.0),
    )

    outer = _square(LAT, LON, 800.0)
    hole = _square(LAT, LON, 300.0)
    with_hole = _area_feature(
        9005,
        "Lake With Island",
        outer,
        kind="lake",
        holes=[hole],
    )
    water_pack.sector_water_share(
        [with_hole],
        crs=epsg,
        site_xy=site,
        ring_m=(0.0, 2000.0),
    )


def test_scenario_to_objects_keeps_confluence_kind():
    metric = WaterMetrics(
        id="osm-A-river",
        name="A",
        kind="river",
        order=None,
        nearest_m=500.0,
        in_mountain="坤",
        out_mountain="辰",
        bend="outer",
        bend_kind="bend",
        curvature_radius_m=2000.0,
        straight_at_site=False,
        confluences=[
            {
                "with": "osm-B-river",
                "dist_m": 123.0,
                "mountain": "子",
                "kind": "canal_junction",
            }
        ],
        water_mouth={
            "mountain": "乙",
            "closure_index": 0.01,
            "closure_reason": None,
            "closure_confidence": "low",
            "enclosure": 0.01,
            "width_m": 4850.0,
            "left_hill_m": 5.7,
            "right_hill_m": 44.5,
            "width_capped": True,
            "capped_sides": 1,
            "_x": 0.0,
            "_y": 0.0,
        },
        outflow_visible=True,
        flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end",
        flow_chosen="downstream_toward_end",
        flow_rule=2,
        flow_confidence="medium",
        flow_agree=True,
        flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason=None,
        tidal=True,
        tidal_source="osm_tag",
        tidal_reason="тестовая причина",
        source="osm",
        loop=None,
        between_branches=False,
        crossings_2km=2,
        crossing_angle_deg=90.0,
    )

    water_pack.to_objects([metric])
>>>
<<<FILE bugs.json
{
  "REQ-0001#C2": "polygon_features и sector_water_share определяют полигон только по замкнутости координат и не проверяют geom: замкнутый waterway=canal с area=no (geom=line) учитывается как площадь и даёт area_km2 > 0.",
  "REQ-0002#C1": "linear_water_by_sector относит всю длину сегмента по его середине и не режет сегмент по границам кольца; сегмент 0–3 км при кольце 0.5–2 км даёт 3 км вместо 1.5 км. Замкнутые линейные русла дополнительно отбрасываются через polygon_features.",
  "REQ-0002#C2": "linear_water_by_sector назначает всю длину сегмента одному сектору по азимуту середины: диагональный сегмент через участок целиком уходит в один сектор вместо распределения по пересекаемым секторам.",
  "REQ-0003#C1": "polygon_features проверяет только длину и совпадение концов координат и не проверяет geom; Feature с явным geom=line и замкнутыми координатами попадает в список полигонов.",
  "REQ-0004#C2": "to_objects собирает слияние только из with, dist_m и mountain и теряет поле kind — тип слияния."
}
>>>
