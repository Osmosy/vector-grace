<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 70966, "completion_tokens": 66017, "total_tokens": 136983, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 54603}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0502551, "allowance": 0.03015306, "tokens": {"input": 70966, "output": 66017, "reasoning": 54603, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Уверенность петли определяется запасом по худшему из трёх порогов: меньше 10% — low, до 30% — medium, дальше — high.",
    "source": "src/geosite/water.py: loop_confidence; README.md — пороги петли",
    "claims": [
      {
        "id": "C1",
        "text": "Для трёх наборов (ratio, turn_deg, area_k) возвращается ожидаемая уверенность и согласованные запасы по порогам.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP_CONF",
              "detail.expected": "low",
              "detail.ok": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.LOOP_CONF",
              "detail.expected": "medium",
              "detail.ok": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.LOOP_CONF",
              "detail.expected": "high",
              "detail.ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Петля признаётся только при ratio ≥ 3, повороте ≥ 180° и площади кольца ≥ 0.05·gap²; при ratio ≥ 1.5, но без выполнения всех условий, это изгиб, а не петля.",
    "source": "README.md — строка «Петля или изгиб»; src/geosite/water.py: _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Почти замкнутое кольцо с большим ratio, поворотом больше 180° и площадью больше порога распознаётся как петля.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.case": "full",
              "detail.is_loop": true,
              "detail.conditions_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Полуокружность с ratio около 1.57 не считается петлёй, хотя проходит порог изгиба ratio ≥ 1.5.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.case": "half",
              "detail.is_loop": false,
              "detail.ratio_bend": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Положение участка относительно изгиба/петли классифицируется как inside, outside_convex (反弓) или outside_concave.",
    "source": "README.md — поле site_position; src/geosite/water.py: _site_position",
    "claims": [
      {
        "id": "C1",
        "text": "Для трёх геометрий возвращаются соответственно inside, outside_convex и outside_concave.",
        "expect": [
          {
            "match": {
              "event": "WATER.SITE_POSITION",
              "detail.expected": "inside",
              "detail.ok": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.SITE_POSITION",
              "detail.expected": "outside_convex",
              "detail.ok": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.SITE_POSITION",
              "detail.expected": "outside_concave",
              "detail.ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Водные врата считают ширину долины по подъёму борта на 20 м на шаге 50 м до 3 км, высоту борта как максимум превышения по всему профилю, enclosure как среднюю высоту бортов на полуширину и closure_index = enclosure / (1 + enclosure); при одном упёршемся борте ширина помечается width_capped, уверенность low.",
    "source": "docs/calc/water_mouth.md — шаги 1–7; src/geosite/water.py: _water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "На профиле с найденным бортом 300 м и максимумом 40 м и упёршейся второй стороной ширина, максимумы бортов, capped_sides, enclosure, closure_index и уверенность совпадают с независимым расчётом.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.case": "profile",
              "detail.width_ok": true,
              "detail.hills_ok": true,
              "detail.capped_ok": true,
              "detail.closure_ok": true,
              "detail.reason_ok": true,
              "detail.confidence_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Если оба борта не поднялись на 20 м за 3 км, capped_sides = 2, width_capped = true, closure_index = null, closure_reason = flat_valley и уверенность low.",
    "source": "docs/calc/water_mouth.md — предел замера и flat_valley",
    "claims": [
      {
        "id": "C1",
        "text": "На плоской сетке оба борта упёрлись в предел и возвращены flat_valley, null и low.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.case": "flat",
              "detail.capped_sides": 2,
              "detail.closure_null": true,
              "detail.reason": "flat_valley",
              "detail.confidence": "low",
              "detail.width_capped": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Труба — свойство всей линии: при hidden_share ≥ 0.8 вода имеет kind = culvert и visible = false, а при hidden_share < 0.8 остаётся поверхностным водотоком и visible = true.",
    "source": "README.md — строка «Скрытая вода»; src/geosite/water.py: measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share 0.9 получает culvert и visible=false.",
        "expect": [
          {
            "match": {
              "event": "WATER.HIDDEN",
              "detail.case": "hidden",
              "detail.ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share 0.4 остаётся river и visible=true.",
        "expect": [
          {
            "match": {
              "event": "WATER.HIDDEN",
              "detail.case": "surface",
              "detail.ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Контур водоёма не получает речных полей (входа/выхода, изгиба, петли, течения, устья, приливности), его площадь считается за вычетом дыр, а site_inside показывает нахождение участка в воде.",
    "source": "README.md — контуры водоёмов; docs/calc/water_share.md — остров внутри озера есть суша; src/geosite/water.py: _measure_waterbody",
    "claims": [
      {
        "id": "C1",
        "text": "Для контура с отверстием вне участка площадь равна площади внешнего кольца минус площадь отверстия, речные поля пусты, site_inside=true.",
        "expect": [
          {
            "match": {
              "event": "WATER.AREA",
              "detail.probe": "area",
              "detail.area_ok": true,
              "detail.site_inside_ok": true,
              "detail.river_fields_absent": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Если участок лежит внутри дыры мультиполигона (на острове внутри озера), site_inside должен быть false: дыра — суша, а не вода.",
    "source": "docs/calc/water_share.md — остров внутри озера есть суша; смысл поля site_inside",
    "claims": [
      {
        "id": "C1",
        "text": "Для контура воды с отверстием вокруг участка site_inside должен быть false.",
        "expect": [
          {
            "match": {
              "event": "WATER.AREA",
              "detail.probe": "area_hole",
              "detail.expected_site_inside": false,
              "detail.site_inside_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Слияния ищутся между разными линейными водотоками; контуры водоёмов в них не участвуют, а пересечение пары линий даёт запись у обеих рек с расстоянием до точки слияния и типом.",
    "source": "README.md — строка «Слияния»; инвариант E-017/I-13",
    "claims": [
      {
        "id": "C1",
        "text": "Пересечение двух линий в 500 м от участка даёт по записи у обеих, kind=confluence, а площадь-контур игнорируется.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCE",
              "detail.probe": "confluence",
              "detail.only_lines": true,
              "detail.pair_found": true,
              "detail.all_kind_confluence": true,
              "detail.distances_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Видимость ухода воды считается прямой видимостью по рельефу из точки участка с глазом 2 м к точке выхода воды из круга 8 км.",
    "source": "README.md — строка «Видимость ухода воды»; src/geosite/water.py: _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "На ровной сетке от участка до выхода воды видимость должна быть true; результат обязан совпасть с независимым расчётом от координат участка.",
        "expect": [
          {
            "match": {
              "event": "WATER.VISIBILITY",
              "detail.probe": "visibility",
              "detail.mouth_present": true,
              "detail.agree": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "length_2km_m — длина русла, фактически лежащая внутри круга радиуса 2 км вокруг участка, а не длина целых длинных сегментов по их середине.",
    "source": "docs/calc/invariants.md — I-07a; README.md — длина русла в круге 2 км",
    "claims": [
      {
        "id": "C1",
        "text": "Для одного длинного отрезка 17 км через участок длина внутри круга 2 км равна 4 км; ошибка относительно этого значения должна быть меньше 1 м.",
        "expect": [
          {
            "match": {
              "event": "WATER.COVERAGE",
              "detail.probe": "coverage",
              "detail.long_segment": true,
              "detail.abs_error_m": {
                "lt": 1.0
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Если length_2km_m = 0, русла в круге 2 км нет вовсе, поэтому in_mountain и out_mountain не пишутся.",
    "source": "docs/calc/invariants.md — I-07b, причина «вне круга выборки»",
    "claims": [
      {
        "id": "C1",
        "text": "Для русла вне круга 2 км с разными азимутами концов in_mountain и out_mountain должны отсутствовать.",
        "expect": [
          {
            "match": {
              "event": "WATER.FARZERO",
              "detail.probe": "far_zero",
              "detail.expected_zero": true,
              "detail.in_out_absent": true
            },
            "min": 1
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


def _req(value):
    return [value] if isinstance(value, str) else list(value)


def _crs_str(crs):
    if isinstance(crs, (int, np.integer)):
        return f"EPSG:{int(crs)}"
    text = str(crs)
    if text.upper().startswith("EPSG:"):
        return text
    return f"EPSG:{text}"


def _coords_rel(coords, site_xy, crs):
    from pyproj import Transformer

    arr = np.asarray(coords, dtype=float)
    tr = Transformer.from_crs("EPSG:4326", _crs_str(crs), always_xy=True)
    xs, ys = tr.transform(arr[:, 0].tolist(), arr[:, 1].tolist())
    return np.column_stack([np.asarray(xs, dtype=float) - float(site_xy[0]),
                            np.asarray(ys, dtype=float) - float(site_xy[1])])


def _shoelace(points):
    pts = np.asarray(points, dtype=float)
    if len(pts) > 1 and np.allclose(pts[0], pts[-1]):
        pts = pts[:-1]
    if len(pts) < 3:
        return 0.0
    x = pts[:, 0]
    y = pts[:, 1]
    return float(abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2.0)


def _point_in_poly(x, y, points):
    poly = np.asarray(points, dtype=float)
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return bool(inside)


def _exact_coverage(pts, radius):
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 2:
        return 0.0
    r2 = float(radius) * float(radius)
    total = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 0.0:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - r2
        disc = bb * bb - 4.0 * aa * cc
        seg_len = math.sqrt(aa)
        if disc < 0.0:
            if cc <= 0.0:
                total += seg_len
            continue
        root = math.sqrt(max(0.0, disc))
        t1 = (-bb - root) / (2.0 * aa)
        t2 = (-bb + root) / (2.0 * aa)
        lo = max(0.0, min(t1, t2))
        hi = min(1.0, max(t1, t2))
        if hi > lo:
            total += (hi - lo) * seg_len
    return float(total)


def _circle_crossings(pts, radius):
    pts = np.asarray(pts, dtype=float)
    out = []
    r2 = float(radius) * float(radius)
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 0.0:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - r2
        disc = bb * bb - 4.0 * aa * cc
        if disc < 0.0:
            continue
        root = math.sqrt(max(0.0, disc))
        roots = [(-bb - root) / (2.0 * aa), (-bb + root) / (2.0 * aa)]
        for t in roots:
            if -1e-9 <= t <= 1.0 + 1e-9:
                point = a + d * min(1.0, max(0.0, t))
                if not out or float(np.hypot(*(point - out[-1]))) > 1e-6:
                    out.append(point)
    return out


def _expected_los(grid, start, end):
    dx = float(end[0] - start[0])
    dy = float(end[1] - start[1])
    length = math.hypot(dx, dy)
    if length < 1.0:
        return True
    z0 = grid.point_value(float(start[0]), float(start[1]))
    z1 = grid.point_value(float(end[0]), float(end[1]))
    if math.isnan(z0) or math.isnan(z1):
        return None
    h0, h1 = float(z0) + 2.0, float(z1) + 0.5
    n = max(2, int(length / 50.0))
    for k in range(1, n):
        t = k / n
        z = grid.point_value(float(start[0]) + dx * t, float(start[1]) + dy * t)
        if math.isnan(z):
            continue
        if z > h0 + (h1 - h0) * t + 1.0:
            return False
    return True


def prove_loop_confidence(args, result):
    try:
        ratio = float(args["ratio"])
        turn = float(args["turn_deg"])
        area = float(args["area_k"])
        margins = {
            "ratio": ratio / 3.0 - 1.0,
            "turn": turn / 180.0 - 1.0,
            "area": area / 0.05 - 1.0,
        }
        worst = min(margins.values())
        expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        got_margins, got_conf = result
        margins_ok = True
        for key in ("ratio", "turn", "area"):
            if abs(float(got_margins.get(key, 1e9)) - margins[key]) > 0.0015:
                margins_ok = False
        ok = bool(margins_ok and got_conf == expected)
        emit("WATER.LOOP_CONF", req=_req("REQ-0001"), detail={
            "expected": expected,
            "actual": str(got_conf),
            "margins_ok": bool(margins_ok),
            "ok": ok,
        })
    except Exception:
        return


def prove_detect_loop(args, result):
    try:
        pts = np.asarray(args.get("pts"), dtype=float)
        if pts.ndim != 2 or len(pts) < 2:
            return
        case = None
        if len(pts) == 60 and abs(float(pts[0, 0]) - 500.0) < 1e-3 and abs(float(pts[0, 1])) < 1e-3:
            case = "full"
        elif len(pts) == 30 and abs(float(pts[0, 0]) - 500.0) < 1e-3 and abs(float(pts[0, 1])) < 1e-3:
            case = "half"
        if case is None:
            return
        if result is None:
            emit("WATER.LOOP", req=_req("REQ-0002"), detail={
                "case": case,
                "is_loop": False,
                "conditions_ok": False,
                "ratio_bend": False,
            })
            return
        is_loop = bool(result.get("is_loop"))
        ratio = float(result.get("ratio") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        conditions_ok = (not is_loop) or (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05)
        emit("WATER.LOOP", req=_req("REQ-0002"), detail={
            "case": case,
            "is_loop": is_loop,
            "ratio": ratio,
            "turn_deg": turn,
            "area_k": area_k,
            "conditions_ok": bool(conditions_ok),
            "ratio_bend": bool(ratio >= 1.5),
        })
    except Exception:
        return


def prove_site_position(args, result):
    try:
        ring = np.asarray(args.get("ring"), dtype=float)
        mid = np.asarray(args.get("mid"), dtype=float)
        far = np.asarray(args.get("far"), dtype=float)
        if _point_in_poly(0.0, 0.0, ring):
            expected = "inside"
        else:
            bulge = far - mid
            expected = "outside_convex" if float(np.dot(-mid, bulge)) > 0.0 else "outside_concave"
        actual = str(result)
        emit("WATER.SITE_POSITION", req=_req("REQ-0003"), detail={
            "expected": expected,
            "actual": actual,
            "ok": bool(expected == actual),
        })
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        grid = args.get("grid")
        case = getattr(grid, "probe_mouth", None)
        if case is None or not isinstance(result, dict):
            return
        exit_pt = np.asarray(args.get("exit_pt"), dtype=float)
        flow_pt = np.asarray(args.get("flow_pt"), dtype=float)
        site_xy = np.asarray(args.get("site_xy"), dtype=float)
        max_steps = int(args.get("max_steps", 60))
        step_m = float(args.get("step_m", 50.0))

        flow_dir = exit_pt - flow_pt
        norm = float(np.hypot(*flow_dir))
        if norm < 1e-9:
            return
        flow_dir = flow_dir / norm
        perp = np.array([-flow_dir[1], flow_dir[0]])
        exit_abs = site_xy + exit_pt
        z0 = float(grid.point_value(float(exit_abs[0]), float(exit_abs[1])))

        halfs, tops = [], []
        capped = 0
        for sign in (1.0, -1.0):
            half = 0.0
            top = 0.0
            rose = False
            for step_index in range(1, max_steps + 1):
                d = step_index * step_m
                z = float(grid.point_value(
                    float(exit_abs[0] + perp[0] * sign * d),
                    float(exit_abs[1] + perp[1] * sign * d),
                ))
                if math.isnan(z):
                    break
                top = max(top, z - z0)
                half = d
                if z - z0 > 20.0:
                    rose = True
                    for k2 in range(step_index + 1, max_steps + 1):
                        d2 = k2 * step_m
                        z2 = float(grid.point_value(
                            float(exit_abs[0] + perp[0] * sign * d2),
                            float(exit_abs[1] + perp[1] * sign * d2),
                        ))
                        if not math.isnan(z2):
                            top = max(top, z2 - z0)
                    break
            if not rose:
                capped += 1
            halfs.append(half)
            tops.append(top)

        width = halfs[0] + halfs[1]
        expected_reason = "flat_valley" if capped >= 2 else None
        expected_enclosure = None
        expected_closure = None
        if expected_reason is None:
            half_width = width / 2.0
            if half_width <= 1.0:
                expected_enclosure = 99.0
                expected_closure = 1.0
            else:
                expected_enclosure = ((tops[0] + tops[1]) / 2.0) / half_width
                expected_closure = round(expected_enclosure / (1.0 + expected_enclosure), 3)
        expected_conf = (
            "low" if (capped > 0 or (expected_enclosure is not None and expected_enclosure < 0.05))
            else ("high" if (expected_enclosure or 0.0) >= 0.2 else "medium")
        )

        got_width = float(result.get("width_m", -1.0))
        got_capped = int(result.get("capped_sides", -1))
        got_closure = result.get("closure_index")
        got_reason = result.get("closure_reason")
        got_conf = result.get("closure_confidence")

        width_ok = abs(got_width - width) <= 0.2
        capped_ok = got_capped == capped
        if case == "profile":
            hills_ok = (
                result.get("left_hill_m") is not None
                and result.get("right_hill_m") is not None
                and abs(float(result.get("left_hill_m")) - round(tops[0], 1)) <= 0.2
                and abs(float(result.get("right_hill_m")) - round(tops[1], 1)) <= 0.2
            )
        else:
            hills_ok = True
        if expected_closure is None:
            closure_ok = got_closure is None
        else:
            closure_ok = got_closure is not None and abs(float(got_closure) - expected_closure) <= 0.0015
        reason_ok = got_reason == expected_reason
        confidence_ok = got_conf == expected_conf

        emit("WATER.MOUTH", req=_req(["REQ-0004", "REQ-0005"]), detail={
            "case": case,
            "width_ok": bool(width_ok),
            "hills_ok": bool(hills_ok),
            "capped_ok": bool(capped_ok),
            "closure_ok": bool(closure_ok),
            "reason_ok": bool(reason_ok),
            "confidence_ok": bool(confidence_ok),
            "capped_sides": got_capped,
            "closure_null": bool(got_closure is None),
            "reason": None if got_reason is None else str(got_reason),
            "confidence": None if got_conf is None else str(got_conf),
            "width_capped": bool(result.get("width_capped")),
        })
    except Exception:
        return


def prove_measure_feature(args, result):
    try:
        if result is None:
            return
        feature = args.get("feature")
        tags = getattr(feature, "tags", None) or {}
        probe = tags.get("probe")
        if probe is None:
            return
        site_xy = np.asarray(args.get("site_xy"), dtype=float)
        crs = args.get("crs")

        if probe == "hidden":
            share = getattr(feature, "hidden_share", None)
            if share is None:
                return
            share = float(share)
            expected_kind = "culvert" if share >= 0.8 else str(feature.kind)
            expected_visible = bool(share < 0.8)
            actual_kind = str(getattr(result, "kind", ""))
            actual_visible = bool(getattr(result, "visible", False))
            case = "hidden" if share >= 0.8 else "surface"
            ok = actual_kind == expected_kind and actual_visible is expected_visible
            emit("WATER.HIDDEN", req=_req("REQ-0006"), detail={
                "case": case,
                "share": share,
                "expected_kind": expected_kind,
                "actual_kind": actual_kind,
                "expected_visible": expected_visible,
                "actual_visible": actual_visible,
                "ok": bool(ok),
            })
            return

        if probe in ("area", "area_hole"):
            pts = _coords_rel(feature.coords, site_xy, crs)
            expected_area = _shoelace(pts)
            holes = []
            for hole in (getattr(feature, "holes", None) or []):
                hole_pts = _coords_rel(hole, site_xy, crs)
                holes.append(hole_pts)
                expected_area -= _shoelace(hole_pts)
            actual_area = getattr(result, "area_m2", None)
            area_ok = actual_area is not None and abs(float(actual_area) - expected_area) <= 0.6
            outer_inside = _point_in_poly(0.0, 0.0, pts)
            in_hole = any(_point_in_poly(0.0, 0.0, hole_pts) for hole_pts in holes)
            expected_site_inside = bool(outer_inside and not in_hole)
            actual_site_inside = bool(getattr(result, "site_inside", False))
            river_fields = (
                "in_mountain", "out_mountain", "bend", "bend_kind", "curvature_radius_m",
                "straight_at_site", "water_mouth", "outflow_visible", "flow_dem_dir",
                "flow_osm_dir", "flow_agree", "flow_chosen", "flow_rule", "flow_confidence",
                "dem_slope_m_per_km", "dem_slope_snr", "dem_reason", "tidal", "tidal_source",
                "loop", "site_position",
            )
            river_fields_absent = all(getattr(result, key, None) is None for key in river_fields)
            emit("WATER.AREA", req=_req(["REQ-0007", "REQ-0008"]), detail={
                "probe": probe,
                "expected_area_m2": expected_area,
                "actual_area_m2": None if actual_area is None else float(actual_area),
                "area_ok": bool(area_ok),
                "expected_site_inside": expected_site_inside,
                "actual_site_inside": actual_site_inside,
                "site_inside_ok": bool(expected_site_inside == actual_site_inside),
                "river_fields_absent": bool(river_fields_absent),
            })
            return

        if probe == "coverage":
            pts = _coords_rel(feature.coords, site_xy, crs)
            radius = float(args.get("in_radius_m", 2000.0))
            expected = _exact_coverage(pts, radius)
            actual = getattr(result, "length_2km_m", None)
            seg_lengths = [float(np.hypot(*(b - a))) for a, b in zip(pts[:-1], pts[1:])]
            max_seg = max(seg_lengths) if seg_lengths else 0.0
            error = None if actual is None else abs(float(actual) - expected)
            emit("WATER.COVERAGE", req=_req("REQ-0011"), detail={
                "probe": "coverage",
                "expected_m": expected,
                "actual_m": None if actual is None else float(actual),
                "abs_error_m": error,
                "long_segment": bool(max_seg > 4.0 * radius),
                "max_segment_m": max_seg,
            })
            return

        if probe == "far_zero":
            pts = _coords_rel(feature.coords, site_xy, crs)
            radius = float(args.get("in_radius_m", 2000.0))
            expected_cov = _exact_coverage(pts, radius)
            in_out_absent = (
                getattr(result, "in_mountain", None) is None
                and getattr(result, "out_mountain", None) is None
            )
            emit("WATER.FARZERO", req=_req("REQ-0012"), detail={
                "probe": "far_zero",
                "expected_zero": bool(expected_cov < 1e-6),
                "expected_coverage_m": expected_cov,
                "reported_length_m": getattr(result, "length_2km_m", None),
                "in_mountain_present": getattr(result, "in_mountain", None) is not None,
                "out_mountain_present": getattr(result, "out_mountain", None) is not None,
                "in_out_absent": bool(in_out_absent),
            })
            return

        if probe == "visibility":
            if getattr(result, "water_mouth", None) is None:
                emit("WATER.VISIBILITY", req=_req("REQ-0010"), detail={
                    "probe": "visibility",
                    "mouth_present": False,
                    "agree": False,
                })
                return
            grid = args.get("grid")
            if grid is None or not hasattr(grid, "point_value"):
                return
            pts = _coords_rel(feature.coords, site_xy, crs)
            meso = float(args.get("meso_radius_m", 8000.0))
            outer = _circle_crossings(pts, meso)
            if not outer:
                emit("WATER.VISIBILITY", req=_req("REQ-0010"), detail={
                    "probe": "visibility",
                    "mouth_present": False,
                    "agree": False,
                })
                return
            if len(outer) == 1:
                exit_rel = outer[0]
            elif str(getattr(result, "flow_chosen", "")) == "downstream_toward_start":
                exit_rel = outer[0]
            else:
                exit_rel = outer[-1]
            exit_abs = site_xy + exit_rel
            expected = _expected_los(grid, site_xy, exit_abs)
            reported = getattr(result, "outflow_visible", None)
            agree = (expected is reported)
            emit("WATER.VISIBILITY", req=_req("REQ-0010"), detail={
                "probe": "visibility",
                "mouth_present": True,
                "expected_visible": expected,
                "reported_visible": reported,
                "agree": bool(agree),
            })
            return
    except Exception:
        return


def prove_find_confluences(args, result):
    try:
        features = list(args.get("features") or [])
        if len(features) != 3:
            return
        if not all((getattr(f, "tags", None) or {}).get("probe") == "confluence" for f in features):
            return
        if not isinstance(result, dict):
            return
        line_features = [
            f for f in features
            if getattr(f, "geom", "line") == "line"
            and getattr(f, "kind", None) in {"river", "stream", "canal"}
        ]
        entries = [entry for values in result.values() for entry in values]
        only_lines = len(result) == len(line_features)
        pair_found = len(line_features) >= 2 and len(result) >= 2 and all(len(v) > 0 for v in result.values())
        all_kind = bool(entries) and all(entry.get("kind") == "confluence" for entry in entries)
        distances_ok = bool(entries) and all(450.0 <= float(entry.get("dist_m", -1.0)) <= 550.0 for entry in entries)
        emit("WATER.CONFLUENCE", req=_req("REQ-0009"), detail={
            "probe": "confluence",
            "only_lines": bool(only_lines),
            "pair_found": bool(pair_found),
            "all_kind_confluence": bool(all_kind),
            "distances_ok": bool(distances_ok),
            "entries": len(entries),
            "keys": len(result),
        })
    except Exception:
        return


PROVE = {
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_site_position": prove_site_position,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature


LAT = 0.0
LON = 0.0
CRS = 32631

_TO_UTM = Transformer.from_crs("EPSG:4326", f"EPSG:{CRS}", always_xy=True)
_FROM_UTM = Transformer.from_crs(f"EPSG:{CRS}", "EPSG:4326", always_xy=True)
SITE_XY = np.asarray(_TO_UTM.transform(LON, LAT), dtype=float)


def _ll(dx: float, dy: float) -> tuple[float, float]:
    lon, lat = _FROM_UTM.transform(float(SITE_XY[0] + dx), float(SITE_XY[1] + dy))
    return float(lon), float(lat)


def _feature(osm_id: int, kind: str, offsets: list[tuple[float, float]], *,
             geom: str = "line", tags: dict | None = None, holes: list | None = None,
             hidden_share: float | None = None) -> Feature:
    coords = [_ll(dx, dy) for dx, dy in offsets]
    closed = bool(coords and coords[0] == coords[-1])
    return Feature(
        osm_id=osm_id,
        osm_type="way",
        name=f"Probe {osm_id}",
        kind=kind,
        tags=dict(tags or {}),
        coords=coords,
        closed=closed,
        geom=geom,
        holes=list(holes or []),
        source="probe",
        hidden_share=hidden_share,
    )


class _MouthProfileGrid:
    probe_mouth = "profile"

    def __init__(self, exit_y: float):
        self.exit_y = float(exit_y)

    def point_value(self, x: float, y: float) -> float:
        dy = float(y) - self.exit_y
        if dy > 0.0:
            if dy < 300.0:
                return 10.0
            if dy < 400.0:
                return 35.0
            return 50.0
        return 10.0 + min(abs(dy) / 1200.0, 1.0) * 10.0


class _MouthFlatGrid:
    probe_mouth = "flat"

    def point_value(self, x: float, y: float) -> float:
        return 10.0


class _VisibilityGrid:
    def point_value(self, x: float, y: float) -> float:
        if float(x) < 10000.0:
            return float("nan")
        return 0.0


def test_probe_loop_confidence():
    water.loop_confidence(3.05, 185.0, 0.052)
    water.loop_confidence(3.6, 216.0, 0.065)
    water.loop_confidence(6.0, 360.0, 0.2)


def test_probe_loop_detection():
    angles_full = np.linspace(0.0, 2.0 * math.pi - 0.05, 60)
    full = np.column_stack([500.0 * np.cos(angles_full), 500.0 * np.sin(angles_full)])
    water._detect_loop(full)

    angles_half = np.linspace(0.0, math.pi, 30)
    half = np.column_stack([500.0 * np.cos(angles_half), 500.0 * np.sin(angles_half)])
    water._detect_loop(half)


def test_probe_site_position():
    inside_ring = np.array([
        [-100.0, -100.0], [100.0, -100.0], [100.0, 100.0],
        [-100.0, 100.0], [-100.0, -100.0],
    ])
    water._site_position(
        inside_ring,
        np.array([0.0, 0.0]),
        np.array([0.0, 100.0]),
    )

    left_ring = np.array([
        [-200.0, -100.0], [-50.0, -100.0], [-50.0, 100.0],
        [-200.0, 100.0], [-200.0, -100.0],
    ])
    water._site_position(
        left_ring,
        np.array([-100.0, 0.0]),
        np.array([-50.0, 100.0]),
    )
    water._site_position(
        left_ring,
        np.array([-100.0, 0.0]),
        np.array([-150.0, 100.0]),
    )


def test_probe_water_mouth():
    site = np.array([1000.0, 2000.0])
    exit_pt = np.array([0.0, 0.0])
    flow_pt = np.array([-100.0, 0.0])

    water._water_mouth(_MouthProfileGrid(2000.0), exit_pt, flow_pt, site)
    water._water_mouth(_MouthFlatGrid(), exit_pt, flow_pt, site)


def test_probe_hidden_water():
    for share, osm_id in ((0.9, 301), (0.4, 302)):
        feature = _feature(
            osm_id,
            "river",
            [(-500.0, 0.0), (500.0, 0.0)],
            tags={"probe": "hidden"},
            hidden_share=share,
        )
        water.measure_feature(
            feature,
            site_xy=SITE_XY,
            lat=LAT,
            lon=LON,
            crs=CRS,
            grid=None,
        )


def test_probe_area_waterbody():
    outer = [
        (-200.0, -200.0), (200.0, -200.0), (200.0, 200.0),
        (-200.0, 200.0), (-200.0, -200.0),
    ]
    hole_side = [
        (50.0, -50.0), (150.0, -50.0), (150.0, 50.0),
        (50.0, 50.0), (50.0, -50.0),
    ]
    hole_center = [
        (-50.0, -50.0), (50.0, -50.0), (50.0, 50.0),
        (-50.0, 50.0), (-50.0, -50.0),
    ]
    outer_ll = [_ll(x, y) for x, y in outer]
    feature_side = Feature(
        osm_id=401,
        osm_type="way",
        name="Probe Lake Side Hole",
        kind="lake",
        tags={"probe": "area"},
        coords=outer_ll,
        closed=True,
        geom="area",
        holes=[[_ll(x, y) for x, y in hole_side]],
        source="probe",
    )
    water.measure_feature(
        feature_side,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )

    feature_center = Feature(
        osm_id=402,
        osm_type="way",
        name="Probe Lake Center Hole",
        kind="lake",
        tags={"probe": "area_hole"},
        coords=outer_ll,
        closed=True,
        geom="area",
        holes=[[_ll(x, y) for x, y in hole_center]],
        source="probe",
    )
    water.measure_feature(
        feature_center,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )


def test_probe_confluence():
    line_a = _feature(
        501,
        "river",
        [(-500.0, 0.0), (1000.0, 0.0)],
        tags={"probe": "confluence"},
    )
    line_b = _feature(
        502,
        "stream",
        [(500.0, -500.0), (500.0, 500.0)],
        tags={"probe": "confluence"},
    )
    area = _feature(
        503,
        "lake",
        [(450.0, -50.0), (550.0, -50.0), (550.0, 50.0), (450.0, 50.0), (450.0, -50.0)],
        geom="area",
        tags={"probe": "confluence"},
    )
    water.find_confluences(
        [line_a, line_b, area],
        site_xy=SITE_XY,
        crs=CRS,
        radius_m=8000.0,
    )


def test_probe_visibility():
    offsets = [(-9500.0 + 1000.0 * i, 0.0) for i in range(19)]
    feature = _feature(
        601,
        "river",
        offsets,
        tags={"probe": "visibility"},
    )
    water.measure_feature(
        feature,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=_VisibilityGrid(),
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_probe_coverage_and_far_zero():
    line_through = _feature(
        701,
        "river",
        [(-9000.0, 0.0), (8000.0, 0.0)],
        tags={"probe": "coverage"},
    )
    water.measure_feature(
        line_through,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )

    far_line = _feature(
        702,
        "stream",
        [(-3000.0, -3000.0 + 1000.0 * i) for i in range(7)],
        tags={"probe": "far_zero"},
    )
    water.measure_feature(
        far_line,
        site_xy=SITE_XY,
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0008#C1": "site_inside считается по внешнему кольцу и не вычитает дыры мультиполигона: участок на острове внутри озера получает site_inside=true, хотя дыра — суша.",
  "REQ-0010#C1": "При расчёте outflow_visible в measure_feature _line_of_sight вызывается от координат (0, 0) UTM, а не от site_xy: на ровной сетке видимость от участка теряется (None вместо true).",
  "REQ-0011#C1": "_coverage_m относит весь сегмент к длине в круге по его середине: длинный отрезок 17 км через круг 2 км даёт 17 км вместо 4 км.",
  "REQ-0012#C1": "in_mountain/out_mountain очищаются при length_2km_m = 0 только если они совпали; при разных горах на концах русла вне круга 2 км поля остаются заполненными."
}
>>>
