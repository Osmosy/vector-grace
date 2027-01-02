<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 76341, "completion_tokens": 57641, "total_tokens": 133982, "prompt_tokens_details": {"cached_tokens": 2816}, "completion_tokens_details": {"reasoning_tokens": 49349}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0456218, "allowance": 0.02737308, "tokens": {"input": 73525, "output": 57641, "reasoning": 49349, "cache_read": 2816, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Поле length_2km_m для I-07 должно быть длиной той части русла, которая действительно лежит внутри круга 2 км вокруг участка.",
    "source": "docs/calc/invariants.md, I-07a; src/geosite/water.py, _coverage_m",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого вызова _coverage_m результат совпадает с независимо посчитанной длиной пересечения ломаной с кругом радиуса 2 км с точностью 1 м.",
        "expect": [
          {
            "match": {
              "event": "WATER.COVERAGE2KM",
              "detail.consistent": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.COVERAGE2KM",
              "detail.consistent": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Отношение-мультиполигон OSM должно собираться в площади целиком: все внешние кольца и все участки берега, а не только ограниченное число полигонов.",
    "source": "docs/calc/water_share.md, «Как считается теперь»; README, раздел «Вода» (Темза — 88 полигонов)",
    "claims": [
      {
        "id": "C1",
        "text": "Для отношения с 12 независимыми замкнутыми внешними кольцами parse_features возвращает все 12 площадей.",
        "expect": [
          {
            "match": {
              "event": "WATER.RELATION_ASSEMBLED",
              "detail.complete": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.RELATION_ASSEMBLED",
              "detail.complete": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "В пакет должны попадать русла ближе 3 км, включая русло на расстоянии 0 м; нулевое расстояние — допустимый измеренный результат, а не отсутствие данных.",
    "source": "README, таблица «Что именно считается» и Water (ближайшее расстояние); src/geosite/pack.py, trim_water",
    "claims": [
      {
        "id": "C1",
        "text": "Русло с nearest_m = 0 сохраняется trim_water.",
        "expect": [
          {
            "match": {
              "event": "WATER.TRIM_ZERO",
              "detail.all_zero_kept": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.TRIM_ZERO",
              "detail.all_zero_kept": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Видимость ухода воды — это прямая видимость из точки участка (глаз 2 м) до точки выхода воды; при наличии рельефа и водных врат результат должен быть логическим, а не отсутствовать.",
    "source": "README, таблица Water, строка «Видимость ухода воды»; src/geosite/water.py, _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "Если у линии есть water_mouth и передан DEM, outflow_visible является true/false и не равен null.",
        "expect": [
          {
            "match": {
              "event": "WATER.OUTFLOW_VISIBILITY",
              "detail.visibility_is_bool": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.OUTFLOW_VISIBILITY",
              "detail.visibility_missing": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Водные врата должны считать width_capped/lat sides, enclosure и closure_index по формуле enclosure/(1+enclosure), а при обоих упёртых бортах давать null/flat_valley; уверенность должна следовать правилам low/high/medium.",
    "source": "docs/calc/water_mouth.md, пункты 1–7 и раздел о width_capped",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого результата _water_mouth формула замыкания, признак flat_valley, width_capped и closure_confidence согласованы между собой.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH_RULE",
              "detail.all_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH_RULE",
              "detail.all_ok": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Обрезка русла окном должна сохранять любой участок, который хотя бы пересекает круг окна, включая случай одного узла внутри и случай отрезка с обоими концами вне круга.",
    "source": "src/geosite/water.py, clip_runs_near и clip_near; docs/calc/invariants.md, I-07 (длина русла в круге)",
    "claims": [
      {
        "id": "C1",
        "text": "clip_runs_near возвращает непустой диапазон для ломаной, которая проходит через круг, даже если внутри круга находится только одна вершина.",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP_RUNS",
              "detail.should_keep": {"eq": true},
              "detail.kept": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CLIP_RUNS",
              "detail.should_keep": {"eq": true},
              "detail.kept": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "clip_near возвращает непустой кусок для отрезка, который пересекает круг, даже если оба его конца лежат вне круга.",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP_NEAR",
              "detail.should_keep": {"eq": true},
              "detail.kept": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CLIP_NEAR",
              "detail.should_keep": {"eq": true},
              "detail.kept": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния водотоков должны находиться в пределах выборки 8 км, независимо от того, что ближайшая к участку точка притока сама находится дальше 3 км.",
    "source": "README, таблица Water, строка «Слияния»; src/geosite/water.py, measure_water/find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Для двух рек, пересекающихся в 5 км от участка, приток с ближайшей точкой дальше 3 км всё равно получает общую запись слияния с главной рекой.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCE_RADIUS",
              "detail.both_found": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.CONFLUENCE_RADIUS",
              "detail.both_found": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Труба — свойство всей линии: водоток считается culvert только при hidden_share не меньше 0.8 (или явном признаке всей линии), а короткий подземный кусок поверхностной реки не делает всю реку трубой.",
    "source": "README, таблица Water, строка «Скрытая вода»; docs/calc/invariants.md, I-07 (исключения)",
    "claims": [
      {
        "id": "C1",
        "text": "Вид, вычисленный measure_feature, совпадает с независимым правилом по hidden/hidden_share всей линии.",
        "expect": [
          {
            "match": {
              "event": "WATER.HIDDEN_KIND",
              "detail.consistent": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.HIDDEN_KIND",
              "detail.consistent": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "При онлайн-запуске после получения узкой выборки воде должен быть разрешён сетевой запрос широкой выборки для определения приливности по известной границе; иначе таблица приливов не может быть применена.",
    "source": "src/geosite/water.py, _resolve_tidal_by_reach; README, таблица Water, строка «Приливность»",
    "claims": [
      {
        "id": "C1",
        "text": "Когда CLI сам загружает узкий ответ Overpass в онлайн-режиме и передаёт его в measure_water, параметр allow_network остаётся истинным для последующего широкого запроса.",
        "expect": [
          {
            "match": {
              "event": "TIDAL.NETWORK_ALLOWED",
              "detail.allowed": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "TIDAL.NETWORK_ALLOWED",
              "detail.allowed": {"eq": false}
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


def _get(args, name, default=None, pos=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        kw = args.get("kwargs")
        if isinstance(kw, dict) and name in kw:
            return kw[name]
        pa = args.get("args")
        if pos is not None and isinstance(pa, (list, tuple)) and len(pa) > pos:
            return pa[pos]
        return default
    if isinstance(args, (list, tuple)) and pos is not None and len(args) > pos:
        return args[pos]
    return default


def _as_float(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _exact_length_inside_circle(coords, site_xy, epsg, radius_m):
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    xs, ys = [], []
    for lon, lat in coords:
        x, y = tr.transform(lon, lat)
        xs.append(float(x))
        ys.append(float(y))
    pts = np.column_stack([xs, ys]) - np.asarray(site_xy, dtype=float)
    radius = float(radius_m)
    total = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 1e-18:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - radius * radius
        disc = bb * bb - 4.0 * aa * cc
        if disc <= 0.0:
            continue
        root = math.sqrt(disc)
        t1 = (-bb - root) / (2.0 * aa)
        t2 = (-bb + root) / (2.0 * aa)
        if t1 > t2:
            t1, t2 = t2, t1
        lo = max(0.0, t1)
        hi = min(1.0, t2)
        if hi > lo:
            total += math.sqrt(aa) * (hi - lo)
    return total


def prove_coverage(args, result):
    try:
        coords = _get(args, "coords", pos=0)
        site_xy = _get(args, "site_xy", pos=1)
        epsg = _get(args, "epsg", pos=2)
        radius_m = _as_float(_get(args, "radius_m", 2000.0, pos=3), 2000.0)
        if not coords or site_xy is None or epsg is None or result is None:
            return
        expected = _exact_length_inside_circle(coords, site_xy, epsg, radius_m)
        got = float(result)
        diff = abs(got - expected)
        emit(
            "WATER.COVERAGE2KM",
            req=["REQ-0001"],
            detail={
                "consistent": bool(diff <= 1.0),
                "diff_m": round(float(diff), 3),
                "result_m": round(got, 3),
                "expected_m": round(float(expected), 3),
                "radius_m": radius_m,
            },
        )
    except Exception:
        return


def prove_parse_features(args, result):
    try:
        payload = _get(args, "payload", pos=0)
        if not isinstance(payload, dict):
            return
        relations = []
        for el in payload.get("elements") or []:
            if not isinstance(el, dict) or el.get("type") != "relation":
                continue
            tags = el.get("tags") or {}
            if tags.get("_req_marker") == "RELATION_MANY_RINGS":
                relations.append(el)
        if not relations:
            return
        rel = relations[0]
        expected = 0
        for member in rel.get("members") or []:
            if not isinstance(member, dict) or member.get("type") != "way":
                continue
            if (member.get("role") or "outer") == "inner":
                continue
            geom = member.get("geometry") or []
            if len(geom) >= 4:
                first, last = geom[0], geom[-1]
                if (first.get("lat") == last.get("lat")
                        and first.get("lon") == last.get("lon")):
                    expected += 1
        features = result or []
        got = 0
        for feature in features:
            tags = getattr(feature, "tags", None) or {}
            if tags.get("_req_marker") == "RELATION_MANY_RINGS":
                got += 1
        complete = bool(expected > 0 and got >= expected)
        emit(
            "WATER.RELATION_ASSEMBLED",
            req=["REQ-0002"],
            detail={
                "complete": complete,
                "expected": int(expected),
                "got": int(got),
            },
        )
    except Exception:
        return


def prove_trim(args, result):
    try:
        objects = _get(args, "objects", pos=0)
        if not isinstance(objects, (list, tuple)):
            return
        zero = []
        for item in objects:
            nearest = _as_float(getattr(item, "nearest_m", None))
            kind = getattr(item, "kind", None)
            geom = getattr(item, "geom", "line")
            if nearest == 0.0 and geom == "line" and kind in {
                    "river", "stream", "canal", "culvert"}:
                zero.append(item)
        if not zero:
            return
        kept = result or []
        kept_ids = {id(item) for item in kept}
        all_kept = all(id(item) in kept_ids for item in zero)
        emit(
            "WATER.TRIM_ZERO",
            req=["REQ-0003"],
            detail={
                "zero_count": len(zero),
                "all_zero_kept": bool(all_kept),
            },
        )
    except Exception:
        return


def prove_measure_feature(args, result):
    try:
        if result is None:
            return
        feature = _get(args, "feature", pos=0)
        grid = _get(args, "grid", pos=5)

        if grid is not None and getattr(result, "water_mouth", None) is not None:
            visible = getattr(result, "outflow_visible", None)
            is_bool = isinstance(visible, bool)
            missing = visible is None
            emit(
                "WATER.OUTFLOW_VISIBILITY",
                req=["REQ-0004"],
                detail={
                    "visibility_is_bool": bool(is_bool),
                    "visibility_missing": bool(missing),
                },
            )

        base_kind = getattr(feature, "kind", None)
        geom = getattr(feature, "geom", "line")
        if geom == "line" and base_kind in {"river", "stream", "canal", "culvert"}:
            hidden = bool(getattr(feature, "hidden", False))
            share = getattr(feature, "hidden_share", None)
            share_f = _as_float(share)
            expected_hidden = hidden or (share_f is not None and share_f >= 0.8)
            expected_kind = "culvert" if expected_hidden else base_kind
            got_kind = getattr(result, "kind", None)
            emit(
                "WATER.HIDDEN_KIND",
                req=["REQ-0008"],
                detail={
                    "consistent": bool(got_kind == expected_kind),
                    "expected_kind": str(expected_kind),
                    "got_kind": str(got_kind),
                },
            )
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        if not isinstance(result, dict):
            return
        capped = int(result.get("capped_sides") or 0)
        width_capped = bool(result.get("width_capped"))
        ci = result.get("closure_index")
        enc = result.get("enclosure")
        reason = result.get("closure_reason")
        confidence = result.get("closure_confidence")

        if capped >= 2:
            flat_ok = bool(ci is None and reason == "flat_valley")
        else:
            flat_ok = True

        width_ok = bool(width_capped == (capped > 0))

        if capped >= 2:
            formula_ok = bool(ci is None)
        elif enc is not None:
            enc_f = float(enc)
            expected_ci = enc_f / (1.0 + enc_f)
            formula_ok = bool(ci is not None and abs(float(ci) - expected_ci) <= 0.005)
        else:
            formula_ok = bool(ci is None)

        if capped > 0 or (enc is not None and float(enc) < 0.05):
            expected_conf = "low"
        elif enc is not None and float(enc) >= 0.2:
            expected_conf = "high"
        else:
            expected_conf = "medium"
        conf_ok = bool(confidence == expected_conf)

        all_ok = bool(flat_ok and width_ok and formula_ok and conf_ok)
        emit(
            "WATER.MOUTH_RULE",
            req=["REQ-0005"],
            detail={
                "all_ok": all_ok,
                "flat_ok": bool(flat_ok),
                "width_ok": bool(width_ok),
                "formula_ok": bool(formula_ok),
                "confidence_ok": bool(conf_ok),
            },
        )
    except Exception:
        return


def _polyline_hits_disk(arr, radius):
    pts = np.asarray(arr, dtype=float)
    if pts.ndim != 2 or pts.shape[1] < 2 or len(pts) == 0:
        return False
    pts = pts[:, :2]
    r = float(radius) + 1e-9
    if np.any(np.hypot(pts[:, 0], pts[:, 1]) <= r):
        return True
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        dd = float(np.dot(d, d))
        if dd <= 1e-18:
            continue
        t = -float(np.dot(a, d)) / dd
        t = min(1.0, max(0.0, t))
        closest = a + t * d
        if float(np.hypot(closest[0], closest[1])) <= r:
            return True
    return False


def prove_clip_runs(args, result):
    try:
        pts = _get(args, "pts", pos=0)
        limit = _as_float(_get(args, "limit_m", pos=1))
        if pts is None or limit is None:
            return
        should_keep = _polyline_hits_disk(pts, limit)
        emit(
            "WATER.CLIP_RUNS",
            req=["REQ-0006"],
            detail={
                "should_keep": bool(should_keep),
                "kept": bool(result),
            },
        )
    except Exception:
        return


def prove_clip_near(args, result):
    try:
        pts = _get(args, "pts", pos=0)
        limit = _as_float(_get(args, "limit_m", pos=1))
        if pts is None or limit is None:
            return
        should_keep = _polyline_hits_disk(pts, limit)
        emit(
            "WATER.CLIP_NEAR",
            req=["REQ-0006"],
            detail={
                "should_keep": bool(should_keep),
                "kept": bool(result),
            },
        )
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        payload = _get(args, "payload")
        elements = payload.get("elements") if isinstance(payload, dict) else None
        elements = elements if isinstance(elements, list) else []

        markers = set()
        names = set()
        for el in elements:
            if not isinstance(el, dict):
                continue
            tags = el.get("tags") or {}
            if tags.get("_req_marker"):
                markers.add(str(tags.get("_req_marker")))
            if tags.get("name"):
                names.add(str(tags.get("name")))

        if "CONFLUENCE_5KM" in markers:
            by_name = {}
            for metric in result or []:
                name = getattr(metric, "name", None)
                if name:
                    by_name[name] = metric
            alpha = by_name.get("ReqAlpha")
            beta = by_name.get("ReqBeta")
            ac = len(getattr(alpha, "confluences", None) or []) if alpha is not None else 0
            bc = len(getattr(beta, "confluences", None) or []) if beta is not None else 0
            emit(
                "WATER.CONFLUENCE_RADIUS",
                req=["REQ-0007"],
                detail={
                    "both_found": bool(ac > 0 and bc > 0),
                    "alpha_confs": int(ac),
                    "beta_confs": int(bc),
                },
            )

        if "TIDAL_ALLOW_1" in markers:
            allowed = bool(_get(args, "allow_network", True))
            emit(
                "TIDAL.NETWORK_ALLOWED",
                req=["REQ-0009"],
                detail={"allowed": allowed},
            )
    except Exception:
        return


PROVE = {
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.pack:trim_water": prove_trim,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:clip_runs_near": prove_clip_runs,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:measure_water": prove_measure_water,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
from pyproj import Transformer


def _site_utm(lat, lon, epsg):
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return float(x), float(y)


def _relative_utm_to_lonlat(site_xy, points, epsg):
    tr = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    out = []
    for dx, dy in points:
        lon, lat = tr.transform(site_xy[0] + dx, site_xy[1] + dy)
        out.append((float(lon), float(lat)))
    return out


def _way_geometry(latlon_points):
    return [{"lat": float(lat), "lon": float(lon)} for lat, lon in latlon_points]


def test_scenario_coverage_length_inside_circle():
    from geosite import water

    epsg = 32630
    lat, lon = 51.5, -0.1
    site_xy = np.array(_site_utm(lat, lon, epsg))
    coords = _relative_utm_to_lonlat(
        site_xy, [(-3000.0, 0.0), (3000.0, 0.0)], epsg
    )
    water._coverage_m(coords, site_xy, epsg, 2000.0)


def test_scenario_relation_has_many_disjoint_outer_rings():
    from geosite import water

    members = []
    for index in range(12):
        cx = -0.1 + (index % 4) * 0.004
        cy = 51.5 + (index // 4) * 0.004
        ring = [
            (cx, cy),
            (cx + 0.001, cy),
            (cx + 0.001, cy + 0.001),
            (cx, cy + 0.001),
            (cx, cy),
        ]
        members.append({
            "type": "way",
            "role": "outer",
            "geometry": [{"lon": lon, "lat": lat} for lon, lat in ring],
        })

    payload = {
        "elements": [{
            "type": "relation",
            "id": 900123456,
            "tags": {
                "natural": "water",
                "_req_marker": "RELATION_MANY_RINGS",
            },
            "members": members,
        }]
    }
    water.parse_features(payload, lat=51.5, lon=-0.1, radius_m=8000.0)


def test_scenario_trim_river_at_zero_distance():
    from geosite import pack as pack_mod

    item = SimpleNamespace(
        id="river-at-site",
        name="River at site",
        nearest_m=0.0,
        kind="river",
        geom="line",
        confluences=[],
    )
    pack_mod.trim_water([item])


def test_scenario_outflow_visibility_at_nonzero_utm_site():
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import water

    epsg = 32630
    lat, lon = 51.5, -0.1
    sx, sy = _site_utm(lat, lon, epsg)
    site_xy = np.array([sx, sy])

    res = 100.0
    n = 501
    left = sx - n * res / 2.0
    top = sy + n * res / 2.0
    grid = DemGrid(
        np.zeros((n, n), dtype="float32"),
        Affine(res, 0.0, left, 0.0, -res, top),
        f"EPSG:{epsg}",
        res,
    )

    coords = _relative_utm_to_lonlat(
        site_xy, [(-1000.0, 0.0), (9000.0, 0.0)], epsg
    )
    feature = water.Feature(
        1, "way", "OutflowTest", "river",
        {"waterway": "river"}, coords, False, "line"
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )


def test_scenario_clipping_sparse_crossings():
    from geosite import water

    water.clip_runs_near(
        np.array([[-20000.0, 0.0], [0.0, 0.0], [20000.0, 0.0]]),
        12000.0,
    )
    water.clip_near(
        np.array([[-20000.0, 0.0], [20000.0, 0.0]]),
        12000.0,
    )


def test_scenario_confluence_at_five_kilometres():
    from geosite import water

    epsg = 32630
    lat, lon = 51.5, -0.1
    site_xy = np.array(_site_utm(lat, lon, epsg))

    main_coords = _relative_utm_to_lonlat(
        site_xy, [(-1000.0, 0.0), (8000.0, 0.0)], epsg
    )
    trib_coords = _relative_utm_to_lonlat(
        site_xy, [(5000.0, -1000.0), (5000.0, 5000.0)], epsg
    )
    main_ll = [(la, lo) for lo, la in main_coords]
    trib_ll = [(la, lo) for lo, la in trib_coords]

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 910001,
                "tags": {
                    "waterway": "river",
                    "name": "ReqAlpha",
                    "_req_marker": "CONFLUENCE_5KM",
                },
                "geometry": _way_geometry(main_ll),
            },
            {
                "type": "way",
                "id": 910002,
                "tags": {
                    "waterway": "river",
                    "name": "ReqBeta",
                    "_req_marker": "CONFLUENCE_5KM",
                },
                "geometry": _way_geometry(trib_ll),
            },
        ]
    }
    water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )


def test_scenario_online_cli_tidal_network_permission(monkeypatch):
    from geosite import cli, water

    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [
        (
            limit[0] + (site[0] - limit[0]) * k / 6.0,
            limit[1] + (site[1] - limit[1]) * k / 6.0,
        )
        for k in range(1, 6)
    ]
    narrow_geom = _way_geometry(between[3:] + [site])
    wide_geom = _way_geometry([limit] + between + [site])
    tags = {
        "waterway": "river",
        "name": "River Thames",
        "_req_marker": "TIDAL_ALLOW_1",
    }
    narrow = {
        "elements": [{
            "type": "way",
            "id": 920001,
            "tags": dict(tags),
            "geometry": narrow_geom,
        }]
    }
    wide = {
        "elements": [{
            "type": "way",
            "id": 920001,
            "tags": dict(tags),
            "geometry": wide_geom,
        }]
    }

    def fake_fetch(lat, lon, radius_m=8000, *, allow_network=True, retries=3, **kwargs):
        if radius_m > 20000:
            if not allow_network:
                raise FileNotFoundError("wide cache absent")
            return wide
        return narrow

    monkeypatch.setattr(water, "fetch_raw", fake_fetch)
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(cli.landcover, "measure", lambda *a, **k: None)

    epsg = 32630
    x0, y0 = _site_utm(site[0], site[1], epsg)
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    resolved = SimpleNamespace(lat=site[0], lon=site[1], precision="district")
    args = SimpleNamespace(
        offline=False,
        osm_file=None,
        osm_file_wide=None,
        worldcover_file=None,
    )
    cli._measure_water(resolved, measured, epsg, payload=None, args=args)
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "_coverage_m засчитывает весь отрезок, если его середина внутри круга, вместо длины части отрезка внутри круга; на отрезке от -3000 до +3000 м при радиусе 2000 м получается 6000 м вместо 4000 м.",
  "REQ-0002#C1": "_assemble_relation вызывается с пределом по умолчанию limit=8 и обрывает сборку мультиполигона после восьми площадей; отношение с 12 кольцами даёт 8 площадей, а Темза по документации должна давать 88.",
  "REQ-0003#C1": "trim_water вычисляет nearest = item.nearest_m or 1e9, поэтому измеренное расстояние 0.0 превращается в 1e9 и русло у самого участка отбрасывается.",
  "REQ-0004#C1": "measure_feature вызывает _line_of_sight с началом np.zeros(2) вместо абсолютных координат site_xy; при ненулевом UTM точка участка оказывается вне DEM и outflow_visible становится null вместо true/false.",
  "REQ-0006#C1": "clip_runs_near требует не менее двух вершин внутри круга (i - start >= 2 и len - start >= 2), поэтому участок, входящий в окно и выходящий из него через единственную внутреннюю вершину, возвращает пустой список.",
  "REQ-0006#C2": "clip_near обрабатывает только случаи, когда хотя бы один конец отрезка внутри круга; отрезок с обоими концами снаружи, пересекающий круг, полностью теряется.",
  "REQ-0007#C1": "measure_water перед find_confluences с радиусом 8 км отбирает только линии, у которых есть точка ближе 3000 м; приток, пересекающий главную реку в 5 км и сам нигде не подходящий ближе 3 км, в поиск не попадает и слияние теряется.",
  "REQ-0009#C1": "cli._measure_water после успешной загрузки узкого payload передаёт в water.measure_water allow_network=(payload is None and not offline), то есть всегда False; широкий запрос для приливности по таблице в онлайн-режиме не выполняется."
}
>>>
