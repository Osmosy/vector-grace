<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 50988, "completion_tokens": 64872, "total_tokens": 115860, "prompt_tokens_details": {"cached_tokens": 1024}, "completion_tokens_details": {"reasoning_tokens": 57463}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04642087, "allowance": 0.02785252, "tokens": {"input": 49964, "output": 64872, "reasoning": 57463, "cache_read": 1024, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Скрытая вода определяется как свойство всей линии: при hidden_share >= 0.8 водоток должен иметь kind = culvert и visible = false; сведение кусков одной линии не должно оставлять запись с hidden_share >= 0.8 в виде видимой реки.",
    "source": "README.md, раздел «Вода», строка про скрытую воду; src/geosite/water.py: measure_feature, _one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "При измерении линии с hidden_share >= 0.8 результат помечен как culvert и невидим.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.hidden_ge08": true,
              "detail.hidden_bad": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.FEATURE",
              "detail.hidden_bad": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "После сведения кусков одной линии запись с hidden_share >= 0.8 не может остаться river/stream с visible = true.",
        "expect": [
          {
            "none": {
              "event": "ONE_ENTRY.DONE",
              "detail.out_hidden_inconsistent_count": {
                "gt": 0
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Одна запись на водоток выбирается среди кусков одного нормализованного имени и одного типа; разные типы с одинаковым именем не должны сворачиваться в одну запись.",
    "source": "src/geosite/water.py: описание _one_entry_per_name — «Записи группируются по нормализованному имени и типу»",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии двух записей с одинаковым именем и разными kind в результате сохраняются обе пары имя-тип.",
        "expect": [
          {
            "match": {
              "event": "ONE_ENTRY.DONE",
              "detail.mixed_same_name_kinds": true,
              "detail.name_kind_pairs_preserved": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "ONE_ENTRY.DONE",
              "detail.mixed_same_name_kinds": true,
              "detail.name_kind_pairs_preserved": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "В онлайн-режиме без --offline измерение воды, уже получившее 8-километровый ответ Overpass, сохраняет разрешение на сетевые запросы, необходимые для широкой проверки приливной границы.",
    "source": "README.md, раздел «Вода»: приливность и граница Теддингтона; src/geosite/cli.py: _measure_water, src/geosite/water.py: _resolve_tidal_by_reach",
    "claims": [
      {
        "id": "C1",
        "text": "Для онлайн-вызова CLI с полученным 8-км ответом measure_water получает allow_network = true.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE",
              "detail.lat": {
                "eq": 51.2345
              },
              "detail.payload_present": true,
              "detail.allow_network": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Водные врата считаются по зафиксированной формуле: V-долина даёт высокий closure_index; при обоих упёршихся бортах closure_index = null и причина flat_valley; closure_index лежит в [0, 1); при наличии эвристики пишется уверенность, а любой упор в предел даёт low.",
    "source": "docs/calc/water_mouth.md; docs/calc/invariants.md I-10; src/geosite/water.py: _water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "На V-долине со склонами 30° closure_index не меньше 0.7.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.closure_index": {
                "gte": 0.7
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "На плоской равнине closure_index = null и closure_reason = flat_valley.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.closure_reason": "flat_valley",
              "detail.closure_index": {
                "eq": null
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Число closure_index остаётся в [0, 1), двусторонний упор даёт flat_valley/null, парная уверенность присутствует и при любом упоре равна low.",
        "expect": [
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.range_bad": true
            }
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.capped2_bad": true
            }
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.confidence_missing": true
            }
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.capped_not_low": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Видимость ухода воды измеряется прямой видимостью по рельефу из точки участка с глазом 2 м; при наличии врат и DEM результат видимости должен быть булевым, а профиль видимости должен начинаться в точке участка, имеющей высоту в DEM.",
    "source": "README.md, таблица воды: «Видимость ухода воды»; src/geosite/water.py: _line_of_sight и вызов из measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Если врата посчитаны и DEM передан, outflow_visible не остаётся null из-за отсутствия высоты в начале луча.",
        "expect": [
          {
            "none": {
              "event": "WATER.FEATURE",
              "detail.mouth_present": true,
              "detail.grid_present": true,
              "detail.outflow_visible_is_null": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если конечная точка луча имеет высоту в DEM, начальная точка луча тоже должна иметь высоту в DEM.",
        "expect": [
          {
            "none": {
              "event": "LOS.CALL",
              "detail.start_missing_end_valid": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Пересечения ломаной с окружностью и отсечение ломаной кругом должны находить участки, проходящие через круг, даже если обе исходные вершины отрезка лежат вне круга.",
    "source": "src/geosite/water.py: описания _crossings_with_circle, clip_near, clip_runs_near; README.md: вход и выход воды из круга 2 км",
    "claims": [
      {
        "id": "C1",
        "text": "_crossings_with_circle возвращает пересечения для секущего отрезка с обеими вершинами вне окружности.",
        "expect": [
          {
            "none": {
              "event": "CROSSINGS.CIRCLE",
              "detail.outside_secant_empty": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "clip_near не возвращает пустой результат для секущего отрезка, проходящего через круг при обеих вершинах снаружи.",
        "expect": [
          {
            "none": {
              "event": "CLIP.NEAR",
              "detail.outside_secant_empty": true
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "clip_runs_near не возвращает пустой результат для секущего отрезка, проходящего через круг при обеих вершинах снаружи.",
        "expect": [
          {
            "none": {
              "event": "CLIP.RUNS",
              "detail.outside_secant_empty": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Правила направления течения и уверенность соблюдаются: приливная река без более старшего правила получает правило 2, труба — правило 0, а при выбранном направлении всегда есть flow_confidence.",
    "source": "README.md, таблица воды: направление течения; docs/calc/invariants.md I-10; src/geosite/water.py: measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Приливная река с тегом tidal=yes получает flow_rule = 2.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.tidal": true,
              "detail.kind": "river",
              "detail.flow_rule": {
                "eq": 2
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "У трубы не бывает правила течения, отличного от 0.",
        "expect": [
          {
            "none": {
              "event": "WATER.FEATURE",
              "detail.kind": "culvert",
              "detail.flow_rule": {
                "ne": 0
              }
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Если flow_chosen задан, flow_confidence отсутствовать не может.",
        "expect": [
          {
            "none": {
              "event": "WATER.FEATURE",
              "detail.flow_confidence_missing": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Пустой ответ Overpass принимается только тогда, когда его подтвердили все зеркала; если часть зеркал не ответила, пустой ответ одного зеркала не является результатом измерения.",
    "source": "src/geosite/water.py: описание функции _ask",
    "claims": [
      {
        "id": "C1",
        "text": "После пустого ответа одного зеркала и ошибок остальных _ask не возвращает пустой payload как успешный результат.",
        "expect": [
          {
            "none": {
              "event": "OVERPASS.ASK",
              "detail.audit_marker": true,
              "detail.returned_empty": true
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


def _attr(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _outside_secant(pts, radius: float) -> bool:
    """Есть ли отрезок, обе вершины которого снаружи, а сам он проходит через круг."""
    try:
        arr = np.asarray(pts, dtype=float)
    except Exception:
        return False
    if arr.ndim != 2 or arr.shape[0] < 2 or arr.shape[1] < 2:
        return False
    r = float(radius)
    if not math.isfinite(r) or r <= 0:
        return False
    d = np.hypot(arr[:, 0], arr[:, 1])
    eps = max(1e-9, r * 1e-9)
    mask = (d[:-1] > r + eps) & (d[1:] > r + eps)
    if not np.any(mask):
        return False
    a = arr[:-1][mask]
    b = arr[1:][mask]
    v = b - a
    vv = np.einsum("ij,ij->i", v, v)
    vv = np.where(vv == 0.0, 1.0, vv)
    t = np.clip(-np.einsum("ij,ij->i", a, v) / vv, 0.0, 1.0)
    proj = a + v * t[:, None]
    dist = np.hypot(proj[:, 0], proj[:, 1])
    return bool(np.any(dist < r - max(1e-6, r * 1e-7)))


def _grid_value(grid, point):
    try:
        value = float(grid.point_value(float(point[0]), float(point[1])))
    except Exception:
        return None
    if not math.isfinite(value):
        return None
    return value


def prove_measure_feature(args, result):
    if result is None:
        emit(
            "WATER.FEATURE",
            req=["REQ-0001", "REQ-0005", "REQ-0007"],
            detail={
                "result_none": True,
                "kind": None,
                "hidden_ge08": False,
                "hidden_bad": False,
                "flow_rule": None,
                "tidal": None,
                "flow_confidence_missing": False,
                "mouth_present": False,
                "grid_present": args.get("grid") is not None,
                "outflow_visible_is_null": False,
            },
        )
        return

    kind = _attr(result, "kind")
    share = _attr(result, "hidden_share")
    visible = _attr(result, "visible")
    hidden_ge08 = share is not None and float(share) >= 0.8
    hidden_bad = hidden_ge08 and (kind != "culvert" or visible is not False)

    flow_chosen = _attr(result, "flow_chosen")
    flow_confidence = _attr(result, "flow_confidence")
    flow_confidence_missing = flow_chosen is not None and flow_confidence is None

    mouth = _attr(result, "water_mouth")
    outflow = _attr(result, "outflow_visible")

    emit(
        "WATER.FEATURE",
        req=["REQ-0001", "REQ-0005", "REQ-0007"],
        detail={
            "result_none": False,
            "kind": kind,
            "hidden_share": share,
            "hidden_ge08": bool(hidden_ge08),
            "hidden_bad": bool(hidden_bad),
            "visible": visible,
            "tidal": _attr(result, "tidal"),
            "flow_rule": _attr(result, "flow_rule"),
            "flow_confidence": flow_confidence,
            "flow_confidence_missing": bool(flow_confidence_missing),
            "mouth_present": mouth is not None,
            "grid_present": args.get("grid") is not None,
            "outflow_visible": outflow,
            "outflow_visible_is_null": outflow is None,
        },
    )


def prove_one_entry_per_name(args, result):
    metrics = args.get("metrics") or []
    output = result or []

    by_name = {}
    input_pairs = set()
    for metric in metrics:
        name = _attr(metric, "name")
        kind = _attr(metric, "kind")
        ident = _attr(metric, "id")
        input_pairs.add((name if name is not None else ident, kind))
        if name:
            by_name.setdefault(name, set()).add(kind)

    mixed_same_name_kinds = any(len(kinds) > 1 for kinds in by_name.values())

    output_pairs = set()
    hidden_inconsistent = 0
    for metric in output:
        name = _attr(metric, "name")
        kind = _attr(metric, "kind")
        ident = _attr(metric, "id")
        output_pairs.add((name if name is not None else ident, kind))
        share = _attr(metric, "hidden_share")
        visible = _attr(metric, "visible")
        if share is not None and float(share) >= 0.8:
            if kind != "culvert" or visible is not False:
                hidden_inconsistent += 1

    emit(
        "ONE_ENTRY.DONE",
        req=["REQ-0001", "REQ-0002"],
        detail={
            "mixed_same_name_kinds": bool(mixed_same_name_kinds),
            "name_kind_pairs_preserved": bool(input_pairs == output_pairs),
            "out_hidden_inconsistent_count": hidden_inconsistent,
            "input_groups": len(input_pairs),
            "output_groups": len(output_pairs),
        },
    )


def prove_measure_water(args, result):
    lat = args.get("lat")
    try:
        lat = float(lat) if lat is not None else None
    except Exception:
        lat = None
    emit(
        "WATER.MEASURE",
        req=["REQ-0003"],
        detail={
            "lat": lat,
            "payload_present": args.get("payload") is not None,
            "allow_network": args.get("allow_network", True),
            "radius_m": args.get("radius_m"),
            "result_count": len(result) if result is not None else None,
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        emit(
            "WATER.MOUTH",
            req=["REQ-0004"],
            detail={
                "capped_sides": 0,
                "closure_index": None,
                "closure_reason": None,
                "closure_confidence": None,
                "range_bad": False,
                "capped2_bad": False,
                "confidence_missing": False,
                "capped_not_low": False,
            },
        )
        return

    ci = result.get("closure_index")
    enclosure = result.get("enclosure")
    reason = result.get("closure_reason")
    confidence = result.get("closure_confidence")
    capped_sides = int(result.get("capped_sides") or 0)

    try:
        range_bad = ci is not None and not (0.0 <= float(ci) < 1.0)
    except Exception:
        range_bad = ci is not None

    capped2_bad = capped_sides >= 2 and not (ci is None and reason == "flat_valley")
    confidence_missing = (ci is not None or enclosure is not None) and confidence is None
    capped_not_low = capped_sides > 0 and confidence != "low"

    emit(
        "WATER.MOUTH",
        req=["REQ-0004"],
        detail={
            "closure_index": ci,
            "closure_reason": reason,
            "closure_confidence": confidence,
            "enclosure": enclosure,
            "width_capped": result.get("width_capped"),
            "capped_sides": capped_sides,
            "range_bad": bool(range_bad),
            "capped2_bad": bool(capped2_bad),
            "confidence_missing": bool(confidence_missing),
            "capped_not_low": bool(capped_not_low),
        },
    )


def prove_line_of_sight(args, result):
    grid = args.get("grid")
    start = args.get("start")
    end = args.get("end")
    start_valid = _grid_value(grid, start) is not None if start is not None else False
    end_valid = _grid_value(grid, end) is not None if end is not None else False
    emit(
        "LOS.CALL",
        req=["REQ-0005"],
        detail={
            "start_valid": bool(start_valid),
            "end_valid": bool(end_valid),
            "start_missing_end_valid": bool(end_valid and not start_valid),
            "result_is_none": result is None,
            "result": result,
        },
    )


def prove_crossings_with_circle(args, result):
    pts = args.get("pts")
    radius = args.get("radius")
    try:
        radius_f = float(radius)
    except Exception:
        radius_f = 0.0
    outside_secant = _outside_secant(pts, radius_f)
    count = len(result) if result is not None else 0
    emit(
        "CROSSINGS.CIRCLE",
        req=["REQ-0006"],
        detail={
            "radius": radius_f,
            "outside_secant": bool(outside_secant),
            "returned_count": count,
            "outside_secant_empty": bool(outside_secant and count == 0),
        },
    )


def prove_clip_near(args, result):
    pts = args.get("pts")
    try:
        limit = float(args.get("limit_m"))
    except Exception:
        limit = 0.0
    outside_secant = _outside_secant(pts, limit)
    count = len(result) if result is not None else 0
    emit(
        "CLIP.NEAR",
        req=["REQ-0006"],
        detail={
            "limit_m": limit,
            "outside_secant": bool(outside_secant),
            "returned_count": count,
            "outside_secant_empty": bool(outside_secant and count == 0),
        },
    )


def prove_clip_runs_near(args, result):
    pts = args.get("pts")
    try:
        limit = float(args.get("limit_m"))
    except Exception:
        limit = 0.0
    outside_secant = _outside_secant(pts, limit)
    count = len(result) if result is not None else 0
    emit(
        "CLIP.RUNS",
        req=["REQ-0006"],
        detail={
            "limit_m": limit,
            "outside_secant": bool(outside_secant),
            "returned_count": count,
            "outside_secant_empty": bool(outside_secant and count == 0),
        },
    )


def prove_ask(args, result):
    query = str(args.get("query") or "")
    marker = "AUDIT_ONE_EMPTY_ONE_ERROR" in query
    returned_empty = isinstance(result, dict) and len(result.get("elements") or []) == 0
    emit(
        "OVERPASS.ASK",
        req=["REQ-0008"],
        detail={
            "audit_marker": bool(marker),
            "returned_dict": isinstance(result, dict),
            "returned_empty": bool(returned_empty),
            "returned_elements": (
                len(result.get("elements") or []) if isinstance(result, dict) else None
            ),
        },
    )


PROVE = {
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
    "geosite.water:_ask": prove_ask,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import json
import math
import types

import numpy as np
from pyproj import Transformer

from geosite import cli, water
from geosite.water import WaterMetrics


def _metric(name, kind, nearest_m, hidden_share, visible):
    return WaterMetrics(
        id=f"audit-{name}-{kind}",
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
        source="audit",
        hidden_share=hidden_share,
        visible=visible,
        coords=[],
    )


def test_audit_one_entry_per_name_and_hidden_consistency():
    open_piece = _metric("Audit Shared", "river", 100.0, 0.0, True)
    buried_piece = _metric("Audit Shared", "culvert", 500.0, 0.95, False)
    water._one_entry_per_name([open_piece, buried_piece])


def test_audit_long_segment_crossings_and_clipping():
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)
    water.clip_near(pts, 12000.0)
    water.clip_runs_near(pts, 12000.0)


class _AuditGrid:
    def __init__(self, cx: float, cy: float):
        self.cx = cx
        self.cy = cy

    def point_value(self, x: float, y: float) -> float:
        if math.hypot(float(x) - self.cx, float(y) - self.cy) < 60000.0:
            return 0.0
        return float("nan")


def test_audit_outflow_visibility_starts_at_site():
    lat, lon = 51.0, -0.1
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y0 = tr.transform(lon, lat)
    grid = _AuditGrid(float(x0), float(y0))

    coords = [(lon - 0.4, lat), (lon, lat), (lon + 0.4, lat)]
    feature = water.Feature(
        990001, "way", "Audit River", "river", {}, coords, False
    )
    water.measure_feature(
        feature,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )


def test_audit_online_measure_water_keeps_network_permission(monkeypatch, tmp_path):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)

    lat, lon = 51.2345, -0.1
    epsg = 32630
    payload = {
        "version": 0.6,
        "generator": "audit",
        "elements": [
            {
                "type": "way",
                "id": 990002,
                "tags": {"waterway": "river", "name": "Audit Nonexistent River XQZ"},
                "geometry": [
                    {"lat": lat, "lon": lon - 0.002},
                    {"lat": lat, "lon": lon + 0.002},
                ],
            }
        ],
    }

    base_path = water._cache_path(lat, lon, 8000)
    base_path.write_text(json.dumps(payload), encoding="utf-8")
    relations_path = water._cache_path(lat, lon, 8000, kind="relations")
    relations_path.write_text(json.dumps({"elements": []}), encoding="utf-8")

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y0 = tr.transform(lon, lat)

    class _Resolved:
        pass

    resolved = _Resolved()
    resolved.lat = lat
    resolved.lon = lon

    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    cli._measure_water(
        resolved,
        measured,
        epsg,
        payload=None,
        args=types.SimpleNamespace(offline=False),
    )


def test_audit_overpass_empty_requires_all_mirrors(monkeypatch):
    class _Response:
        def __init__(self, payload):
            self._payload = payload

        def read(self):
            return json.dumps(self._payload).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    calls = {"n": 0}

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        if calls["n"] == 1:
            return _Response({"elements": []})
        raise water.urllib.error.URLError("audit mirror unavailable")

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_args, **_kwargs: None)

    try:
        water._ask("AUDIT_ONE_EMPTY_ONE_ERROR", retries=1, timeout=1)
    except Exception:
        pass
>>>
<<<FILE bugs.json
{
  "REQ-0001#C2": "После свода кусков _one_entry_per_name берёт максимальный hidden_share, но не меняет kind выбранной записи: получается запись с hidden_share >= 0.8 и kind = river/culvert-несовместимым типом.",
  "REQ-0002#C1": "_one_entry_per_name группирует только по нормализованному имени, но не по типу, вопреки своему описанию; river и culvert с одинаковым именем сворачиваются в одну запись.",
  "REQ-0003#C1": "cli._measure_water вычисляет allow_network как payload is None and ... уже после того, как payload получен; поэтому в онлайн-режиме measure_water всегда получает allow_network = false и не может докачать широкую выборку для приливной границы.",
  "REQ-0005#C1": "В measure_feature видимость ухода воды вызывает _line_of_sight с началом в np.zeros(2) вместо координат участка; на реальной UTM-сетке начало вне DEM, функция возвращает None, и outflow_visible остаётся null.",
  "REQ-0005#C2": "_line_of_sight получает start = (0, 0) в координатах UTM, а не точку участка; при валидной конечной точке высота начала отсутствует.",
  "REQ-0006#C1": "_crossings_with_circle пропускает отрезок, у которого обе вершины вне радиуса, даже если сам отрезок пересекает окружность дважды.",
  "REQ-0006#C2": "clip_near проверяет внутри ли круга только вершины отрезка и возвращает пустой список для секущего отрезка с обеими вершинами снаружи.",
  "REQ-0006#C3": "clip_runs_near учитывает только вершины внутри круга и возвращает пустой список для секущего отрезка с обеими вершинами снаружи.",
  "REQ-0008#C1": "_ask возвращает пустой ответ, если его дало одно зеркало, а остальные завершились ошибкой: условие «пустой ответ только после всех зеркал» не выполняется."
}
>>>
