<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 93474, "completion_tokens": 36679, "total_tokens": 130153, "prompt_tokens_details": {"cached_tokens": 82176}, "completion_tokens_details": {"reasoning_tokens": 25674}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02394863, "allowance": 0.01436918, "tokens": {"input": 11298, "output": 36679, "reasoning": 25674, "cache_read": 82176, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля русла распознаётся только при ratio ≥ 3, накопленном повороте ≥ 180° и площади кольца ≥ 0.05·gap²; уверенность петли определяется худшим запасом по трём порогам: <10% — low, <30% — medium, иначе high.",
    "source": "README.md, раздел «Вода» (Петля/излучина); geosite.water.loop_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "Кандидат, удовлетворяющий всем трём порогам, возвращается как петля, а прямая линия без петли не выдаётся за петлю.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.is_loop": true,
              "detail.threshold_ok": true,
              "detail.math_ok": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.is_loop": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Запасы по ratio, turn и area считаются в долях порогов, а confidence берётся по худшему запасу.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP_CONF",
              "detail.margins_ok": true,
              "detail.confidence_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "У площадного контура воды (geom=area) нет речных полей входа/выхода, изгиба, петли, течения и водных врат; площадь контура считается за вычетом дыр-островов.",
    "source": "README.md, раздел «Вода»; geosite.water._measure_waterbody; docs/calc/water_share.md",
    "claims": [
      {
        "id": "C1",
        "text": "Для контура водоёма речные поля остаются незаполненными, а не равными нулю или выдуманными.",
        "expect": [
          {
            "match": {
              "event": "WATER.AREA_CHECK",
              "detail.geom": "area",
              "detail.no_river_fields": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Площадь острова внутри озера вычитается из площади водной поверхности.",
        "expect": [
          {
            "match": {
              "event": "WATER.AREA_CHECK",
              "detail.geom": "area",
              "detail.area_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Водные врата считают ширину долины до подъёма на 20 м в пределах 3 км в каждую сторону, enclosure = mean(hills)/(width/2), closure_index = enclosure/(1+enclosure); при двух упёршихся сторонах closure_index = null и причина flat_valley; любой упор даёт width_capped и confidence low; enclosure < 0.05 также даёт low, enclosure ≥ 0.2 — high.",
    "source": "docs/calc/water_mouth.md; geosite.water._water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "Если обе стороны не нашли борт за 3 км, closure_index отсутствует, причина flat_valley, confidence low.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.case": "both_capped",
              "detail.closure_index": {"eq": null},
              "detail.closure_reason": "flat_valley",
              "detail.confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При одном упоре ширина помечена width_capped, capped_sides=1, confidence low.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.case": "one_capped",
              "detail.capped_sides": 1,
              "detail.width_capped": true,
              "detail.confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "V-образная долина со склонами около 30° даёт высокий closure_index около 0.97 без упора сторон и confidence high.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.case": "high_enclosure",
              "detail.width_capped": false,
              "detail.closure_index": {"gte": 0.95, "lte": 0.99},
              "detail.confidence": "high"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "При отсутствии упора, но enclosure < 0.05 уверенность понижается до low.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.case": "low_enclosure",
              "detail.width_capped": false,
              "detail.confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C5",
        "text": "Числа enclosure, closure_index, ширина и confidence согласованы с формулами.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH",
              "detail.all_invariants_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Члены отношений OSM waterway=river|stream|canal добавляются к выборке; линейное русло из отношения не теряется, а кусок без собственного имени получает имя отношения.",
    "source": "README.md, раздел «Вода» (relation_ways и rеl → way(r)); geosite.water.parse_features",
    "claims": [
      {
        "id": "C1",
        "text": "Линейное отношение waterway=river с незамкнутыми членами даёт в результате линии русла с именем отношения.",
        "expect": [
          {
            "match": {
              "event": "WATER.RELATION_PARSE",
              "detail.relation_name": "Probe River Relation",
              "detail.has_line": true,
              "detail.name_propagated": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Куски одной реки склеиваются по имени и концам, hidden_share считается по длине скрытой части; теги склеенной линии берутся у куска, ближайшего к участку; площадные контуры не сшиваются хордами.",
    "source": "README.md, раздел «Вода»; geosite.water.merge_by_name; E-013, E-017, E-022",
    "claims": [
      {
        "id": "C1",
        "text": "Соединённые куски одной реки дают одну линию, а доля скрытого участка равна отношению скрытой длины к полной, а не доле кусков.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.name": "Probe Merge River",
              "detail.merged_one": true,
              "detail.ways": {"gte": 2},
              "detail.share_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Тег tidal склеенной линии берётся у куска, ближайшего к участку.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.name": "Probe Tag River",
              "detail.nearest_tags_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Одноимённые площадные контуры не сшиваются в одну хордовую линию.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.name": "Probe Area Pond",
              "detail.area_unstitched": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Слияния ищутся только между линейными руслами разных водотоков; пересечение записывается симметрично обоим руслам; площадные контуры в слияниях не участвуют.",
    "source": "README.md, раздел «Вода» (Слияния); geosite.water.find_confluences; E-017",
    "claims": [
      {
        "id": "C1",
        "text": "Пересечение двух разных рек найдено у обеих рек, а пересекающий их контур водоёма в слиянии отсутствует.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCE",
              "detail.probe_has_ab": true,
              "detail.probe_symmetric": true,
              "detail.area_absent": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Вход линейного русла в водоём (конец линии внутри площадного контура) фиксируется отдельно как waterbody_link, а не как слияние.",
    "source": "README.md, раздел «Вода» (Слияния и waterbody_links); geosite.water.find_waterbody_links",
    "claims": [
      {
        "id": "C1",
        "text": "Конец русла внутри контура водоёма даёт запись enters_waterbody.",
        "expect": [
          {
            "match": {
              "event": "WATER.BODY_LINK",
              "detail.probe_link_found": true,
              "detail.link_kind_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Одна именованная река даёт одну запись: из нескольких несоприкасающихся кусков выбирается покрывающий больше всего русла в радиусе участка, число кусков пишется в pieces, а контур воды с тем же именем остаётся отдельной записью.",
    "source": "README.md, раздел «Вода» (pieces); geosite.water._one_entry_per_name; E-014, E-018",
    "claims": [
      {
        "id": "C1",
        "text": "Выбран длинный кусок с большим покрытием, сохранено число pieces, а площадной контур не вытеснил линейную реку.",
        "expect": [
          {
            "match": {
              "event": "WATER.SINGLE_ENTRY",
              "detail.selection_ok": true,
              "detail.pieces_ok": true,
              "detail.area_separate": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Приливность реки без тега OSM определяется по таблице границ только при наличии широкой выгрузки и линии, на которой лежат участок и граница; без выгрузки tidal остаётся null с причиной no_wide_payload, а не угадывается.",
    "source": "README.md, раздел «Вода» (Приливность); geosite.water._resolve_tidal_by_reach; tests/test_cli_offline.py",
    "claims": [
      {
        "id": "C1",
        "text": "Без широкой выгрузки и сети tidal остаётся null, источник не пишется, причина — no_wide_payload.",
        "expect": [
          {
            "match": {
              "event": "WATER.TIDAL_REACH",
              "detail.context": "offline",
              "detail.tidal": {"eq": null},
              "detail.tidal_source": {"eq": null},
              "detail.tidal_reason": "no_wide_payload"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При наличии широкой выгрузки участок ниже границы получает tidal=true по known_limit без причины отказа.",
        "expect": [
          {
            "match": {
              "event": "WATER.TIDAL_REACH",
              "detail.context": "wide_present",
              "detail.tidal": true,
              "detail.tidal_source": "known_limit",
              "detail.tidal_reason": {"eq": null}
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

from probe import emit


def _g(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _haversine_m(lon1, lat1, lon2, lat2):
    r = 6371000.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _line_length(coords):
    total = 0.0
    for a, b in zip(coords[:-1], coords[1:]):
        total += _haversine_m(a[0], a[1], b[0], b[1])
    return total


def _looks_hidden(tags):
    tags = tags or {}
    for key in ("culvert", "covered", "underground", "tunnel", "location"):
        value = tags.get(key)
        if value is None:
            continue
        text = str(value).strip().lower()
        if text and text not in {"no", "false", "0", "none"}:
            return True
    return False


def prove_loop_confidence(args, result):
    try:
        ratio = float(args.get("ratio", 0.0))
        turn = float(args.get("turn_deg", 0.0))
        area_k = float(args.get("area_k", 0.0))
    except Exception:
        return
    expected_margins = {
        "ratio": ratio / 3.0 - 1.0,
        "turn": turn / 180.0 - 1.0,
        "area": area_k / 0.05 - 1.0,
    }
    worst = min(expected_margins.values())
    expected_conf = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    try:
        got_margins, got_conf = result
    except Exception:
        return
    margins_ok = True
    for key, value in expected_margins.items():
        got = got_margins.get(key) if isinstance(got_margins, dict) else None
        if got is None or abs(float(got) - value) > 0.002:
            margins_ok = False
    emit(
        "WATER.LOOP_CONF",
        req=["REQ-0001"],
        detail={
            "margins_ok": bool(margins_ok),
            "confidence_ok": bool(got_conf == expected_conf),
            "confidence": got_conf,
        },
    )


def prove_detect_loop(args, result):
    pts = args.get("pts")
    try:
        n = len(pts)
    except Exception:
        return
    if n not in (80, 60):
        return
    if result is None:
        emit(
            "WATER.LOOP",
            req=["REQ-0001"],
            detail={
                "result_none": True,
                "is_loop": False,
                "threshold_ok": True,
                "math_ok": True,
            },
        )
        return
    try:
        ratio = float(result.get("ratio") or 0.0)
        turn = float(result.get("turn_deg") or 0.0)
        area_k = float(result.get("area_k") or 0.0)
        gap = float(result.get("gap_m") or 0.0)
        along = float(result.get("along_m") or 0.0)
        area_m2 = float(result.get("area_m2") or 0.0)
        is_loop = bool(result.get("is_loop"))
    except Exception:
        return
    # Поля в ответе округлены (gap_m — до 0.1 м, ratio — до 0.01, area_k — до 0.001),
    # поэтому сверка идёт с допуском на это округление, а не на «идеальную» точность.
    ratio_ok = gap > 0.0 and abs(ratio - along / gap) <= 0.05
    area_tol = max(0.02, abs(area_k) * 0.005)
    area_math_ok = gap > 0.0 and abs(area_k - area_m2 / (gap * gap)) <= area_tol
    predicted = ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05
    emit(
        "WATER.LOOP",
        req=["REQ-0001"],
        detail={
            "result_none": False,
            "is_loop": is_loop,
            "threshold_ok": bool(predicted == is_loop),
            "math_ok": bool(ratio_ok and area_math_ok),
        },
    )


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    try:
        cap = int(result.get("capped_sides") or 0)
        width = float(result.get("width_m") or 0.0)
        width_capped = bool(result.get("width_capped"))
        enclosure = result.get("enclosure")
        closure_index = result.get("closure_index")
        reason = result.get("closure_reason")
        conf = result.get("closure_confidence")
        left = result.get("left_hill_m")
        right = result.get("right_hill_m")
    except Exception:
        return

    width_capped_ok = width_capped == (cap > 0)
    flat_ok = True
    if cap >= 2:
        flat_ok = closure_index is None and reason == "flat_valley"

    known_hills = [float(v) for v in (left, right) if isinstance(v, (int, float))]
    enclosure_ok = True
    if enclosure is not None and width > 0.0 and known_hills:
        expected_enc = (sum(known_hills) / len(known_hills)) / (width / 2.0)
        enclosure_ok = abs(float(enclosure) - expected_enc) <= max(0.005, abs(expected_enc) * 0.002)

    closure_ok = True
    if closure_index is not None and enclosure is not None:
        expected_closure = round(float(enclosure) / (1.0 + float(enclosure)), 3)
        closure_ok = abs(float(closure_index) - expected_closure) <= 0.002

    expected_conf = None
    if cap > 0 or (enclosure is not None and float(enclosure) < 0.05):
        expected_conf = "low"
    elif enclosure is not None:
        expected_conf = "high" if float(enclosure) >= 0.2 else "medium"
    confidence_ok = expected_conf is None or conf == expected_conf

    if cap >= 2:
        case = "both_capped"
    elif cap == 1:
        case = "one_capped"
    elif enclosure is not None and float(enclosure) < 0.05:
        case = "low_enclosure"
    elif enclosure is not None and float(enclosure) >= 0.2:
        case = "high_enclosure"
    else:
        case = "medium_enclosure"

    all_ok = bool(
        width_capped_ok
        and flat_ok
        and enclosure_ok
        and closure_ok
        and confidence_ok
    )
    emit(
        "WATER.MOUTH",
        req=["REQ-0003"],
        detail={
            "case": case,
            "capped_sides": cap,
            "width_capped": width_capped,
            "closure_index": closure_index,
            "closure_reason": reason,
            "confidence": conf,
            "enclosure": enclosure,
            "enclosure_formula_ok": bool(enclosure_ok),
            "closure_formula_ok": bool(closure_ok),
            "confidence_ok": bool(confidence_ok),
            "width_capped_ok": bool(width_capped_ok),
            "all_invariants_ok": all_ok,
        },
    )


def prove_measure_feature(args, result):
    if result is None or _g(result, "geom") != "area":
        return
    feature = args.get("feature")
    name = _g(feature, "name") if feature is not None else None
    if not (isinstance(name, str) and name.startswith("Probe")):
        return

    river_fields = (
        "in_mountain",
        "out_mountain",
        "bend",
        "bend_kind",
        "curvature_radius_m",
        "straight_at_site",
        "water_mouth",
        "outflow_visible",
        "flow_dem_dir",
        "flow_osm_dir",
        "flow_agree",
        "flow_chosen",
        "flow_rule",
        "flow_confidence",
        "dem_slope_m_per_km",
        "dem_slope_snr",
        "dem_reason",
        "loop",
        "site_position",
    )
    no_river_fields = all(_g(result, field) is None for field in river_fields)
    no_river_fields = no_river_fields and (_g(result, "confluences", []) == [])

    area_ok = False
    coords = _g(feature, "coords", []) or []
    holes = _g(feature, "holes", []) or []
    crs = args.get("crs")
    if len(coords) >= 4 and crs is not None:
        try:
            from pyproj import Transformer

            crs_text = crs if isinstance(crs, str) else f"EPSG:{crs}"
            tr = Transformer.from_crs("EPSG:4326", crs_text, always_xy=True)

            def ring_area(ring):
                pts = [tr.transform(p[0], p[1]) for p in ring]
                s = 0.0
                for i in range(len(pts)):
                    x1, y1 = pts[i]
                    x2, y2 = pts[(i + 1) % len(pts)]
                    s += x1 * y2 - y1 * x2
                return abs(s) / 2.0

            expected = ring_area(coords) - sum(ring_area(h) for h in holes)
            actual = _g(result, "area_m2")
            if actual is not None:
                area_ok = abs(float(actual) - expected) <= max(5.0, expected * 1e-6)
        except Exception:
            area_ok = False

    emit(
        "WATER.AREA_CHECK",
        req=["REQ-0002"],
        detail={
            "geom": "area",
            "no_river_fields": bool(no_river_fields),
            "area_ok": bool(area_ok),
        },
    )


def prove_parse_features(args, result):
    payload = args.get("payload") or {}
    out = result or []
    for el in payload.get("elements", []) or []:
        if el.get("type") != "relation":
            continue
        tags = el.get("tags") or {}
        waterway = tags.get("waterway")
        if waterway not in {"river", "stream", "canal"}:
            continue
        members = [
            m for m in (el.get("members") or [])
            if m.get("type") == "way" and len(m.get("geometry") or []) >= 2
        ]
        if not members:
            continue
        rel_name = tags.get("name")
        lines = []
        for feature in out:
            if _g(feature, "geom", "line") != "line":
                continue
            if _g(feature, "kind") not in {"river", "stream", "canal"}:
                continue
            fname = _g(feature, "name")
            if rel_name is None or fname == rel_name:
                lines.append(feature)
        name_propagated = bool(
            rel_name is not None
            and any(_g(feature, "name") == rel_name for feature in lines)
        )
        emit(
            "WATER.RELATION_PARSE",
            req=["REQ-0004"],
            detail={
                "relation_name": rel_name or "",
                "waterway": waterway,
                "member_count": len(members),
                "output_line_count": len(lines),
                "has_line": bool(lines),
                "name_propagated": name_propagated,
            },
        )


def prove_merge_by_name(args, result):
    if not isinstance(result, list):
        return
    features = args.get("features") or []
    grouped = {}
    for line in result:
        name = _g(line, "name")
        if isinstance(name, str) and name.startswith("Probe "):
            grouped.setdefault(name, []).append(line)

    for name, lines in grouped.items():
        detail = {"name": name}
        if name == "Probe Merge River":
            detail["merged_one"] = len(lines) == 1
            ways = max([int(_g(line, "ways", 0) or 0) for line in lines] or [0])
            detail["ways"] = ways
            same = [f for f in features if _g(f, "name") == name]
            total_len = sum(_line_length(_g(f, "coords", []) or []) for f in same)
            hidden_len = sum(
                _line_length(_g(f, "coords", []) or [])
                for f in same
                if _looks_hidden(_g(f, "tags", {}) or {})
            )
            expected_share = None if total_len <= 0.0 else round(hidden_len / total_len, 2)
            actual_share = _g(lines[0], "hidden_share") if lines else None
            detail["share_ok"] = bool(
                expected_share is not None
                and actual_share is not None
                and abs(float(actual_share) - expected_share) <= 0.011
            )
        elif name == "Probe Tag River":
            near = args.get("near")
            ok = False
            if near is not None and lines:
                lat0, lon0 = float(near[0]), float(near[1])
                same = [f for f in features if _g(f, "name") == name]
                if same:
                    def feature_dist(f):
                        coords = _g(f, "coords", []) or []
                        return min(
                            (_haversine_m(lon0, lat0, c[0], c[1]) for c in coords),
                            default=1e30,
                        )

                    nearest = min(same, key=feature_dist)
                    expected_tidal = (_g(nearest, "tags", {}) or {}).get("tidal")
                    actual_tidal = (_g(lines[0], "tags", {}) or {}).get("tidal")
                    ok = expected_tidal == actual_tidal
            detail["nearest_tags_ok"] = bool(ok)
        elif name == "Probe Area Pond":
            same = [f for f in features if _g(f, "name") == name]
            detail["area_unstitched"] = bool(
                len(lines) == len(same)
                and len(lines) >= 1
                and all(_g(line, "geom") == "area" for line in lines)
            )
        emit("WATER.MERGE", req=["REQ-0005"], detail=detail)


def prove_find_confluences(args, result):
    if not isinstance(result, dict):
        return
    features = args.get("features") or []
    probe_keys = [
        _g(f, "key") for f in features
        if isinstance(_g(f, "key"), str) and _g(f, "key").startswith("Probe")
    ]
    if not probe_keys:
        return
    has_ab = any(item.get("with") == "ProbeB" for item in result.get("ProbeA", []) or [])
    has_ba = any(item.get("with") == "ProbeA" for item in result.get("ProbeB", []) or [])
    area_present = "ProbeArea" in result
    if not area_present:
        for items in result.values():
            for item in items or []:
                if item.get("with") == "ProbeArea":
                    area_present = True
    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0006"],
        detail={
            "probe_has_ab": bool(has_ab),
            "probe_symmetric": bool(has_ab and has_ba),
            "area_absent": bool(not area_present),
        },
    )


def prove_find_waterbody_links(args, result):
    if not isinstance(result, dict):
        return
    features = args.get("features") or []
    if not any(isinstance(_g(f, "name"), str) and _g(f, "name").startswith("Probe")
               for f in features):
        return
    found = False
    kind_ok = False
    for items in result.values():
        for item in items or []:
            if item.get("kind") == "enters_waterbody":
                found = True
                kind_ok = True
    emit(
        "WATER.BODY_LINK",
        req=["REQ-0007"],
        detail={
            "probe_link_found": bool(found),
            "link_kind_ok": bool(kind_ok),
        },
    )


def prove_one_entry_per_name(args, result):
    if not isinstance(result, list):
        return
    metrics = args.get("metrics") or []
    target = "Probe Coverage River"
    if not any(_g(m, "name") == target for m in metrics):
        return
    site_xy = args.get("site_xy")
    crs = args.get("crs")
    radius = float(args.get("radius_m", 8000.0))
    line_inputs = [
        m for m in metrics
        if _g(m, "name") == target and _g(m, "geom", "line") == "line"
    ]
    area_inputs = [
        m for m in metrics
        if _g(m, "name") == target and _g(m, "geom") == "area"
    ]
    line_results = [
        m for m in result
        if _g(m, "name") == target and _g(m, "geom", "line") == "line"
    ]
    area_results = [
        m for m in result
        if _g(m, "name") == target and _g(m, "geom") == "area"
    ]

    expected_id = None
    if site_xy is not None and crs is not None and line_inputs:
        try:
            from pyproj import Transformer

            crs_text = crs if isinstance(crs, str) else f"EPSG:{crs}"
            tr = Transformer.from_crs("EPSG:4326", crs_text, always_xy=True)
            sx, sy = float(site_xy[0]), float(site_xy[1])

            def coverage(metric):
                coords = _g(metric, "coords", []) or []
                pts = [tr.transform(c[0], c[1]) for c in coords]
                pts = [(x - sx, y - sy) for x, y in pts]
                total = 0.0
                for a, b in zip(pts[:-1], pts[1:]):
                    mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
                    if math.hypot(mx, my) <= radius:
                        total += math.hypot(b[0] - a[0], b[1] - a[1])
                return total

            expected = max(line_inputs, key=coverage)
            expected_id = _g(expected, "id")
        except Exception:
            expected_id = None

    actual_id = _g(line_results[0], "id") if line_results else None
    selection_ok = expected_id is not None and actual_id == expected_id
    pieces_ok = bool(line_results and int(_g(line_results[0], "pieces", 1) or 1) == len(line_inputs))
    area_separate = bool(len(line_results) == 1 and len(area_results) == len(area_inputs) == 1)
    emit(
        "WATER.SINGLE_ENTRY",
        req=["REQ-0008"],
        detail={
            "selection_ok": bool(selection_ok),
            "pieces_ok": bool(pieces_ok),
            "area_separate": bool(area_separate),
            "expected_id": expected_id,
            "actual_id": actual_id,
        },
    )


def prove_resolve_tidal_by_reach(args, result):
    metrics = args.get("metrics") or []
    wide_present = args.get("wide_payload") is not None
    allow_network = bool(args.get("allow_network", True))
    context = "wide_present" if wide_present else ("offline" if not allow_network else "network_allowed")
    for metric in metrics:
        if _g(metric, "name") != "River Thames":
            continue
        emit(
            "WATER.TIDAL_REACH",
            req=["REQ-0009"],
            detail={
                "context": context,
                "tidal": _g(metric, "tidal"),
                "tidal_source": _g(metric, "tidal_source"),
                "tidal_reason": _g(metric, "tidal_reason"),
            },
        )


PROVE = {
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import math

import numpy as np

from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics


CRS = 32631


def _site_xy(lat=0.0, lon=0.0):
    return water.to_utm([(lon, lat)], CRS)[0]


class _ProfileGrid:
    def __init__(self, mode):
        self.mode = mode

    def point_value(self, x, y):
        ay = abs(float(y))
        if self.mode == "valley":
            return 0.6 * ay
        if self.mode == "flat":
            return 0.0
        if self.mode == "one_cap":
            return 0.6 * float(y) if float(y) > 0.0 else 90.0 * 0.0
        if self.mode == "low_enclosure":
            if ay < 1e-9:
                return 0.0
            if ay >= 2999.9:
                return 20.1
            return 0.5
        return 0.0


def test_probe_loop_rules():
    n = 80
    end_angle = 2.0 * math.pi - 0.5
    pts = np.array([
        [300.0 * math.sin(t), 300.0 * (1.0 - math.cos(t))]
        for t in np.linspace(0.0, end_angle, n)
    ])
    water._detect_loop(pts, offset_deg=0.0)

    straight = np.column_stack([
        np.linspace(-1000.0, 1000.0, 60),
        np.zeros(60),
    ])
    water._detect_loop(straight, offset_deg=0.0)
    water.loop_confidence(3.05, 200.0, 0.06)


def test_probe_water_mouth_cases():
    site_xy = np.array([-1000.0, 0.0])
    exit_pt = np.array([1000.0, 0.0])
    flow_pt = np.array([900.0, 0.0])
    for mode in ("valley", "flat", "one_cap", "low_enclosure"):
        water._water_mouth(
            _ProfileGrid(mode), exit_pt, flow_pt, site_xy, offset_deg=0.0
        )


def test_probe_area_feature_with_hole():
    outer = [
        (-0.005, -0.005),
        (0.005, -0.005),
        (0.005, 0.005),
        (-0.005, 0.005),
        (-0.005, -0.005),
    ]
    hole = [
        (0.003, -0.003),
        (0.004, -0.003),
        (0.004, -0.002),
        (0.003, -0.002),
        (0.003, -0.003),
    ]
    feature = Feature(
        osm_id=910001,
        osm_type="relation",
        name="Probe Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[hole],
        source="osm_relation",
    )
    water.measure_feature(
        feature,
        site_xy=_site_xy(),
        lat=0.0,
        lon=0.0,
        crs=CRS,
        grid=None,
    )


def test_probe_linear_relation_parse():
    payload = {
        "elements": [
            {
                "type": "relation",
                "id": 920001,
                "tags": {
                    "type": "waterway",
                    "waterway": "river",
                    "name": "Probe River Relation",
                },
                "members": [
                    {
                        "type": "way",
                        "ref": 920002,
                        "role": "main_stream",
                        "geometry": [
                            {"lon": 0.0, "lat": 0.0},
                            {"lon": 0.001, "lat": 0.0},
                        ],
                    },
                    {
                        "type": "way",
                        "ref": 920003,
                        "role": "main_stream",
                        "geometry": [
                            {"lon": 0.001, "lat": 0.0},
                            {"lon": 0.002, "lat": 0.001},
                        ],
                    },
                ],
            }
        ]
    }
    water.parse_features(payload, lat=0.0, lon=0.0, radius_m=8000.0)


def test_probe_merge_names_hidden_and_tags():
    features = [
        Feature(
            osm_id=930001,
            osm_type="way",
            name="Probe Merge River",
            kind="river",
            tags={
                "waterway": "river",
                "culvert": "yes",
                "tunnel": "yes",
                "covered": "culvert",
                "underground": "yes",
                "location": "underground",
            },
            coords=[(0.0, 0.0), (0.001, 0.0)],
            closed=False,
            geom="line",
        ),
        Feature(
            osm_id=930002,
            osm_type="way",
            name="Probe Merge River",
            kind="river",
            tags={"waterway": "river"},
            coords=[(0.0011, 0.0), (0.002, 0.0)],
            closed=False,
            geom="line",
        ),
        Feature(
            osm_id=930003,
            osm_type="way",
            name="Probe Tag River",
            kind="river",
            tags={"waterway": "river", "tidal": "yes"},
            coords=[(0.0, 0.0), (0.001, 0.0)],
            closed=False,
            geom="line",
        ),
        Feature(
            osm_id=930004,
            osm_type="way",
            name="Probe Tag River",
            kind="river",
            tags={"waterway": "river", "tidal": "no"},
            coords=[(0.0011, 0.0), (0.002, 0.0)],
            closed=False,
            geom="line",
        ),
        Feature(
            osm_id=930005,
            osm_type="way",
            name="Probe Area Pond",
            kind="lake",
            tags={"natural": "water"},
            coords=[
                (0.010, 0.010),
                (0.012, 0.010),
                (0.012, 0.012),
                (0.010, 0.012),
                (0.010, 0.010),
            ],
            closed=True,
            geom="area",
        ),
        Feature(
            osm_id=930006,
            osm_type="way",
            name="Probe Area Pond",
            kind="lake",
            tags={"natural": "water"},
            coords=[
                (0.020, 0.020),
                (0.022, 0.020),
                (0.022, 0.022),
                (0.020, 0.022),
                (0.020, 0.020),
            ],
            closed=True,
            geom="area",
        ),
    ]
    water.merge_by_name(features, near=(0.0, 0.0))


def test_probe_confluences_and_waterbody_links():
    line_a = MergedLine(
        key="ProbeA",
        name="ProbeA",
        kind="river",
        coords=[(-0.001, 0.0), (0.001, 0.0)],
        ways=1,
        hidden=False,
        geom="line",
    )
    line_b = MergedLine(
        key="ProbeB",
        name="ProbeB",
        kind="river",
        coords=[(0.0, -0.001), (0.0, 0.001)],
        ways=1,
        hidden=False,
        geom="line",
    )
    area_conc = MergedLine(
        key="ProbeArea",
        name="ProbeArea",
        kind="river",
        coords=[
            (-0.0005, -0.0005),
            (0.0005, -0.0005),
            (0.0005, 0.0005),
            (-0.0005, 0.0005),
            (-0.0005, -0.0005),
        ],
        ways=1,
        hidden=False,
        geom="area",
    )
    water.find_confluences(
        [line_a, line_b, area_conc],
        site_xy=_site_xy(),
        crs=CRS,
        radius_m=8000.0,
    )

    lake = MergedLine(
        key="ProbeLake",
        name="Probe Lake",
        kind="lake",
        coords=[
            (-0.001, -0.001),
            (0.001, -0.001),
            (0.001, 0.001),
            (-0.001, 0.001),
            (-0.001, -0.001),
        ],
        ways=1,
        hidden=False,
        geom="area",
    )
    inflow = MergedLine(
        key="ProbeInflow",
        name="Probe Inflow",
        kind="river",
        coords=[(0.003, 0.0), (0.0, 0.0)],
        ways=1,
        hidden=False,
        geom="line",
    )
    water.find_waterbody_links(
        [lake, inflow],
        site_xy=_site_xy(),
        crs=CRS,
        radius_m=8000.0,
    )


def _metric(ident, name, coords, nearest, kind="river", geom="line"):
    return WaterMetrics(
        id=ident,
        name=name,
        kind=kind,
        order=None,
        nearest_m=nearest,
        in_mountain=None,
        out_mountain=None,
        bend=None,
        bend_kind=None,
        curvature_radius_m=None,
        straight_at_site=None,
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
        geom=geom,
    )


def test_probe_one_entry_per_name():
    metrics = [
        _metric(
            "probe-short",
            "Probe Coverage River",
            [(0.0, 0.0), (0.0005, 0.0)],
            10.0,
        ),
        _metric(
            "probe-long",
            "Probe Coverage River",
            [(0.02, 0.0), (0.04, 0.0)],
            3000.0,
        ),
        _metric(
            "probe-area",
            "Probe Coverage River",
            [
                (0.001, 0.001),
                (0.0012, 0.001),
                (0.0012, 0.0012),
                (0.001, 0.0012),
                (0.001, 0.001),
            ],
            50.0,
            kind="lake",
            geom="area",
        ),
    ]
    water._one_entry_per_name(
        metrics,
        site_xy=_site_xy(),
        crs=CRS,
        radius_m=8000.0,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0004#C1": "parse_features при переданных lat/lon отправляет любое отношение с членами в _assemble_relation, а тот собирает только polygonize-площади. Линейное отношение waterway=river|stream|canal с незамкнутыми way-членами не даёт ни одного Feature: члены отношения теряются и обещанное наследование имени отношения не происходит."
}
>>>
