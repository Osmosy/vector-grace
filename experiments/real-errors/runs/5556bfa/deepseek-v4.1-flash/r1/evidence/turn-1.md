<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 50988, "completion_tokens": 66025, "total_tokens": 117013, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 55671}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0472632, "allowance": 0.02835792, "tokens": {"input": 50988, "output": 66025, "reasoning": 55671, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Видимость ухода воды измеряется прямой видимостью по рельефу из точки участка (глаз на высоте 2 м), а не из посторонней точки координатной системы.",
    "source": "README.md, таблица «Вода»; geosite.water._line_of_sight docstring",
    "claims": [
      {
        "id": "C1",
        "text": "На ровной местности вокруг участка, когда выход воды лежит в пределах DEM, outflow_visible должен быть true.",
        "expect": [
          {
            "match": {
              "event": "WATER.FEATURE",
              "detail.name": "VIS_TEST",
              "detail.outflow_visible": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "flow_agree фиксирует согласие направления, выбранного по DEM, с направлением OSM; при противоположных направлениях flow_agree должно быть false.",
    "source": "README.md, раздел «Вода», поле направления течения; смысл полей flow_dem_dir / flow_osm_dir / flow_agree",
    "claims": [
      {
        "id": "C1",
        "text": "Не должно быть записи, где направления DEM и OSM различаются, а flow_agree равно true.",
        "expect": [
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.flow_dir_mismatch": true,
              "detail.flow_agree": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Пустой ответ Overpass не принимается за ответ о местности, пока пустоту не подтвердили все зеркала.",
    "source": "geosite.water._ask docstring и комментарий к зеркалам",
    "claims": [
      {
        "id": "C1",
        "text": "Если пустой ответ дало только одно зеркало, а остальные недоступны, _ask не должен возвращать пустой набор как результат.",
        "expect": [
          {
            "none": {
              "event": "WATER.ASK",
              "detail.query": "TEST_EMPTY_CONFIRM",
              "detail.empty": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "В выборку исходных полигонов для доли воды входят water=*, natural=water, landuse=reservoir и landuse=basin, поэтому запрос Overpass должен запрашивать эти теги.",
    "source": "docs/calc/water_share.md, раздел «Как считается теперь»",
    "claims": [
      {
        "id": "C1",
        "text": "Запрос должен содержать фильтры landuse=reservoir и landuse=basin.",
        "expect": [
          {
            "match": {
              "event": "WATER.QUERY",
              "detail.has_landuse_reservoir": true,
              "detail.has_landuse_basin": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Запрос должен содержать отдельный фильтр по ключу water.",
        "expect": [
          {
            "match": {
              "event": "WATER.QUERY",
              "detail.has_water_filter": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Запрос должен содержать фильтр natural=water.",
        "expect": [
          {
            "match": {
              "event": "WATER.QUERY",
              "detail.has_natural_water": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Замкнутые полигоны с тегами water=*, landuse=reservoir или landuse=basin должны приниматься как водные объекты, а не отбрасываться разбором.",
    "source": "docs/calc/water_share.md, список берущихся полигонов",
    "claims": [
      {
        "id": "C1",
        "text": "Синтетические замкнутые полигоны с landuse=reservoir, landuse=basin и water=* не должны пропадать при parse_features.",
        "expect": [
          {
            "none": {
              "event": "WATER.PARSE",
              "detail.marker_input": true,
              "detail.missed_promised": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Пересечения ломаной с окружностью и обрезка по кругу должны находить любой отрезок, проходящий через круг, не терять такой участок при обеих внешних вершинах и не дублировать одну точку пересечения.",
    "source": "geosite.water._crossings_with_circle, clip_near, clip_runs_near — описания функций",
    "claims": [
      {
        "id": "C1",
        "text": "Отрезок с обеими вершинами вне круга, проходящий через него, должен дать две точки пересечения с окружностью.",
        "expect": [
          {
            "none": {
              "event": "WATER.CIRCLE",
              "detail.missed_through": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Вершина, лежащая точно на окружности, не должна давать две одинаковые точки пересечения.",
        "expect": [
          {
            "none": {
              "event": "WATER.CIRCLE",
              "detail.vertex_duplicate": true
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "clip_near должен вернуть кусок отрезка, проходящего через круг, даже если обе исходные вершины снаружи.",
        "expect": [
          {
            "none": {
              "event": "WATER.CLIP_NEAR",
              "detail.missed_through": true
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "clip_runs_near должен сохранить диапазон исходных индексов для отрезка, проходящего через круг при обеих внешних вершинах.",
        "expect": [
          {
            "none": {
              "event": "WATER.CLIP_RUNS",
              "detail.missed_through": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Водные врата считаются по правилам water_mouth.md: при двух упёршихся сторонах closure_index=null и closure_reason=flat_valley; width_capped соответствует числу упёршихся сторон; closure_confidence следует порогам; closure_index лежит в [0, 1).",
    "source": "docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "При capped_sides=2 должны одновременно быть closure_index=null и closure_reason=flat_valley.",
        "expect": [
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.flat_rule_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "closure_confidence должен соответствовать правилам: low при упоре или enclosure<0.05, high при enclosure>=0.2, иначе medium.",
        "expect": [
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.confidence_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "width_capped должен быть true тогда и только тогда, когда capped_sides больше нуля.",
        "expect": [
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.widthcap_ok": false
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "Непустой closure_index должен быть строго меньше 1 и не меньше 0.",
        "expect": [
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.range_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Петля признаётся только при отношении длины к разрыву не меньше 3, повороте русла не меньше 180° и площади кольца не меньше 0.05·gap²; ниже отношения 1.5 результат петли не возвращается.",
    "source": "README.md, раздел «Вода», строка «Петля или изгиб»; geosite.water._detect_loop docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Флаг is_loop не должен быть true без выполнения всех трёх порогов.",
        "expect": [
          {
            "none": {
              "event": "WATER.LOOP",
              "detail.loop_rule_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Возвращённый кандидат-петля не должен иметь отношение длины к разрыву меньше 1.5.",
        "expect": [
          {
            "none": {
              "event": "WATER.LOOP",
              "detail.min_ratio_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Куски одной реки склеиваются в линии с уникальными идентификаторами; доля скрытой длины лежит в [0,1]; при hidden_share не меньше 0.8 водоток становится culvert и visible=false.",
    "source": "README.md, раздел «Вода», строки о склейке рек и скрытой воде",
    "claims": [
      {
        "id": "C1",
        "text": "Все склеенные линии должны иметь непустые уникальные uid.",
        "expect": [
          {
            "none": {
              "event": "WATER.MERGE",
              "detail.uids_unique": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "hidden_share склеенной линии должен находиться в пределах от 0 до 1 включительно.",
        "expect": [
          {
            "none": {
              "event": "WATER.MERGE",
              "detail.hidden_share_valid": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "При hidden_share не меньше 0.8 вид должен быть culvert, а visible — false.",
        "expect": [
          {
            "none": {
              "event": "WATER.FEATURE",
              "detail.culvert_rule_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Слияния собираются для водотоков в пределах радиуса выборки, с ограничением числа записей на линию и обязательными полями расстояния, горы и типа.",
    "source": "README.md, таблица «Вода», строка «Слияния»; geosite.water.find_confluences docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Пересечение двух разных рек на расстоянии 5 км от участка, внутри радиуса 8 км, должно попасть в слияния ближайшей реки.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.name": "CONF_MAIN",
              "detail.has_conf_trib": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Число слияний на одну линию не должно превышать max_per_line.",
        "expect": [
          {
            "none": {
              "event": "WATER.CONFLUENCE_LIST",
              "detail.cap_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Каждая запись слияния должна иметь with, dist_m, mountain и kind.",
        "expect": [
          {
            "none": {
              "event": "WATER.CONFLUENCE_LIST",
              "detail.entries_valid": false
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "Расстояние у записанного слияния не должно превышать переданный радиус.",
        "expect": [
          {
            "none": {
              "event": "WATER.CONFLUENCE_LIST",
              "detail.radius_ok": false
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


def _g(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _arg(args, name, index=0):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if index in args:
            return args[index]
        if str(index) in args:
            return args[str(index)]
        return None
    if isinstance(args, (list, tuple)):
        return args[index] if len(args) > index else None
    return None


def _segment_distance_origin(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    ab = b - a
    den = float(np.dot(ab, ab))
    if den <= 1e-18:
        return float(np.hypot(a[0], a[1]))
    t = float(-np.dot(a, ab) / den)
    t = max(0.0, min(1.0, t))
    p = a + ab * t
    return float(np.hypot(p[0], p[1]))


def _num_or_none(value):
    try:
        return float(value)
    except Exception:
        return None


def prove_measure_feature(args, result):
    try:
        feature = _arg(args, "feature", 0)
        name = _g(result, "name", None) if result is not None else _g(feature, "name", None)
        outflow = _g(result, "outflow_visible", None) if result is not None else None
        kind = _g(result, "kind", None) if result is not None else None
        visible = _g(result, "visible", None) if result is not None else None
        share = _g(result, "hidden_share", None) if result is not None else None
        rule = _g(result, "flow_rule", None) if result is not None else None
        conf = _g(result, "flow_confidence", None) if result is not None else None

        culvert_rule_ok = True
        if share is not None:
            try:
                if float(share) >= 0.8:
                    culvert_rule_ok = bool(kind == "culvert" and visible is False)
            except Exception:
                culvert_rule_ok = True

        emit(
            "WATER.FEATURE",
            req=["REQ-0001", "REQ-0002", "REQ-0009"],
            detail={
                "name": name,
                "outflow_visible": None if outflow is None else bool(outflow),
                "kind": kind,
                "visible": None if visible is None else bool(visible),
                "hidden_share": None if share is None else _num_or_none(share),
                "flow_rule": rule,
                "flow_confidence": conf,
                "culvert_rule_ok": bool(culvert_rule_ok),
            },
        )
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        if not isinstance(result, (list, tuple)):
            return
        for metric in result:
            name = _g(metric, "name", None)
            fd = _g(metric, "flow_dem_dir", None)
            fo = _g(metric, "flow_osm_dir", None)
            agree = _g(metric, "flow_agree", None)
            rule = _g(metric, "flow_rule", None)
            conf = _g(metric, "flow_confidence", None)
            tram = _g(metric, "tidal", None)

            mismatch = bool(fd is not None and fo is not None and fd != fo)
            match = bool(fd is not None and fo is not None and fd == fo)

            confs = _g(metric, "confluences", []) or []
            cnames = []
            for item in confs:
                other = _g(item, "with", None)
                if other is not None:
                    cnames.append(str(other))
            has_conf_trib = any("conf_trib" in value.lower() for value in cnames)

            emit(
                "WATER.METRIC",
                req=["REQ-0002", "REQ-0010"],
                detail={
                    "name": name,
                    "flow_dem_dir": fd,
                    "flow_osm_dir": fo,
                    "flow_dir_mismatch": mismatch,
                    "flow_dir_match": match,
                    "flow_agree": None if agree is None else bool(agree),
                    "flow_rule": rule,
                    "flow_confidence": conf,
                    "tidal": None if tram is None else bool(tram),
                    "confluence_count": len(confs),
                    "has_conf_trib": bool(has_conf_trib),
                },
            )
    except Exception:
        return


def prove_merge_by_name(args, result):
    try:
        lines = result if isinstance(result, (list, tuple)) else []
        uids = [str(_g(line, "uid", "") or "") for line in lines]
        uid_present = all(bool(value) for value in uids)
        uids_unique = bool(uid_present and len(set(uids)) == len(uids))

        hidden_valid = True
        for line in lines:
            share = _g(line, "hidden_share", None)
            if share is None:
                continue
            try:
                value = float(share)
                if value < 0.0 or value > 1.0:
                    hidden_valid = False
            except Exception:
                hidden_valid = False

        emit(
            "WATER.MERGE",
            req=["REQ-0009"],
            detail={
                "line_count": len(lines),
                "uids_unique": bool(uids_unique),
                "hidden_share_valid": bool(hidden_valid),
            },
        )
    except Exception:
        return


def prove_find_confluences(args, result):
    try:
        if not isinstance(result, dict):
            return
        cap_raw = _arg(args, "max_per_line", 5)
        try:
            cap = int(cap_raw) if cap_raw is not None else 5
        except Exception:
            cap = 5

        radius_raw = _arg(args, "radius_m", 3)
        try:
            radius = float(radius_raw) if radius_raw is not None else 8000.0
        except Exception:
            radius = 8000.0

        counts = [len(items or []) for items in result.values()]
        cap_ok = all(value <= cap for value in counts)

        entries_valid = True
        radius_ok = True
        needed = ("with", "dist_m", "mountain", "kind")
        for items in result.values():
            for item in items or []:
                if isinstance(item, dict):
                    if not all(key in item for key in needed):
                        entries_valid = False
                else:
                    if not all(hasattr(item, key) for key in needed):
                        entries_valid = False
                dist = _num_or_none(_g(item, "dist_m", None))
                if dist is not None and dist > radius + 0.5:
                    radius_ok = False

        emit(
            "WATER.CONFLUENCE_LIST",
            req=["REQ-0010"],
            detail={
                "line_count": len(result),
                "max_len": max(counts) if counts else 0,
                "cap_ok": bool(cap_ok),
                "entries_valid": bool(entries_valid),
                "radius_ok": bool(radius_ok),
            },
        )
    except Exception:
        return


def prove_water_mouth(args, result):
    try:
        if not isinstance(result, dict):
            return
        capped = result.get("capped_sides")
        ci = result.get("closure_index")
        reason = result.get("closure_reason")
        enc = result.get("enclosure")
        conf = result.get("closure_confidence")
        wc = result.get("width_capped")

        try:
            capped_i = int(capped)
        except Exception:
            capped_i = 0

        flat_rule_ok = True
        if capped_i >= 2:
            flat_rule_ok = bool(ci is None and reason == "flat_valley")

        widthcap_ok = bool(wc) == bool(capped_i > 0)

        expected_conf = None
        if capped_i > 0 or (enc is not None and float(enc) < 0.05):
            expected_conf = "low"
        elif enc is not None and float(enc) >= 0.2:
            expected_conf = "high"
        elif enc is not None:
            expected_conf = "medium"
        confidence_ok = bool(expected_conf is None or conf == expected_conf)

        range_ok = bool(ci is None or (0.0 <= float(ci) < 1.0))

        emit(
            "WATER.MOUTH",
            req=["REQ-0007"],
            detail={
                "capped_sides": capped_i,
                "width_capped": wc,
                "closure_index": None if ci is None else _num_or_none(ci),
                "closure_reason": reason,
                "enclosure": None if enc is None else _num_or_none(enc),
                "closure_confidence": conf,
                "flat_rule_ok": bool(flat_rule_ok),
                "confidence_ok": bool(confidence_ok),
                "widthcap_ok": bool(widthcap_ok),
                "range_ok": bool(range_ok),
            },
        )
    except Exception:
        return


def prove_detect_loop(args, result):
    try:
        if not isinstance(result, dict):
            return
        is_loop = bool(result.get("is_loop"))
        ratio = _num_or_none(result.get("ratio"))
        turn = _num_or_none(result.get("turn_deg"))
        area_k = _num_or_none(result.get("area_k"))

        ratio = ratio if ratio is not None else 0.0
        turn = turn if turn is not None else 0.0
        area_k = area_k if area_k is not None else 0.0

        loop_rule_ok = True
        if is_loop:
            loop_rule_ok = bool(ratio >= 2.99 and turn >= 179.5 and area_k >= 0.045)
        else:
            if ratio > 3.05 and turn > 181.0 and area_k > 0.051:
                loop_rule_ok = False

        min_ratio_ok = bool(ratio >= 1.49)

        emit(
            "WATER.LOOP",
            req=["REQ-0008"],
            detail={
                "is_loop": is_loop,
                "ratio": ratio,
                "turn_deg": turn,
                "area_k": area_k,
                "loop_rule_ok": bool(loop_rule_ok),
                "min_ratio_ok": bool(min_ratio_ok),
            },
        )
    except Exception:
        return


def prove_ask(args, result):
    try:
        if not isinstance(result, dict):
            return
        query_raw = _arg(args, "query", 0)
        query_text = "" if query_raw is None else str(query_raw)
        query_out = query_text if query_text.startswith("TEST_") else query_text[:120]
        elements = result.get("elements") or []
        count = len(elements) if hasattr(elements, "__len__") else 0

        emit(
            "WATER.ASK",
            req=["REQ-0003"],
            detail={
                "query": query_out,
                "element_count": int(count),
                "empty": bool(count == 0),
            },
        )
    except Exception:
        return


def prove_query(args, result):
    try:
        query = "" if result is None else str(result)
        has_res = bool("landuse" in query and "reservoir" in query)
        has_basin = bool("landuse" in query and "basin" in query)
        has_water_filter = bool('["water"' in query or "['water'" in query)
        has_natural_water = bool('"natural"="water"' in query or '"natural" = "water"' in query)
        radius = _num_or_none(_arg(args, "radius_m", 2))

        emit(
            "WATER.QUERY",
            req=["REQ-0004"],
            detail={
                "radius_m": radius,
                "has_landuse_reservoir": has_res,
                "has_landuse_basin": has_basin,
                "has_water_filter": has_water_filter,
                "has_natural_water": has_natural_water,
            },
        )
    except Exception:
        return


def prove_parse_features(args, result):
    try:
        payload = _arg(args, "payload", 0)
        elements = payload.get("elements", []) if isinstance(payload, dict) else []
        marker_tags = []
        for element in elements:
            tags = element.get("tags") or {}
            name = str(tags.get("name", ""))
            if name.startswith("PROBE_POLY"):
                marker_tags.append(tags)

        features = result if isinstance(result, (list, tuple)) else []
        out_tags = []
        for feature in features:
            tags = _g(feature, "tags", {}) or {}
            if isinstance(tags, dict):
                out_tags.append(tags)

        need_res = any(str(t.get("landuse", "")).lower() == "reservoir" for t in marker_tags)
        need_basin = any(str(t.get("landuse", "")).lower() == "basin" for t in marker_tags)
        need_water = any("water" in t for t in marker_tags)

        got_res = any(str(t.get("landuse", "")).lower() == "reservoir" for t in out_tags)
        got_basin = any(str(t.get("landuse", "")).lower() == "basin" for t in out_tags)
        got_water = any("water" in t for t in out_tags)

        missed = bool((need_res and not got_res) or (need_basin and not got_basin) or
                      (need_water and not got_water))

        emit(
            "WATER.PARSE",
            req=["REQ-0005"],
            detail={
                "marker_input": bool(marker_tags),
                "need_reservoir": bool(need_res),
                "need_basin": bool(need_basin),
                "need_water": bool(need_water),
                "missed_promised": missed,
            },
        )
    except Exception:
        return


def prove_crossings(args, result):
    try:
        pts = _arg(args, "pts", 0)
        radius = _num_or_none(_arg(args, "radius", 1))
        if pts is None or radius is None:
            return
        arr = np.asarray(pts, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            return
        points = [] if result is None else list(result)
        count = len(points)

        missed_through = False
        if len(arr) == 2:
            da = float(np.hypot(arr[0, 0], arr[0, 1]))
            db = float(np.hypot(arr[1, 0], arr[1, 1]))
            seg_d = _segment_distance_origin(arr[0], arr[1])
            through = bool(da > radius + 1e-6 and db > radius + 1e-6 and seg_d < radius - 1e-6)
            missed_through = bool(through and count < 2)

        unique = []
        for point in points:
            p = np.asarray(point, dtype=float)
            if all(float(np.hypot(p[0] - u[0], p[1] - u[1])) > 1e-3 for u in unique):
                unique.append(p)
        unique_count = len(unique)

        dists = np.hypot(arr[:, 0], arr[:, 1])
        vertex_on = bool(len(arr) >= 3 and np.any(np.abs(dists - radius) < 1e-4))
        vertex_duplicate = bool(vertex_on and unique_count < count)

        span = float(np.hypot(arr[-1, 0] - arr[0, 0], arr[-1, 1] - arr[0, 1]))

        emit(
            "WATER.CIRCLE",
            req=["REQ-0006"],
            detail={
                "radius_m": float(radius),
                "span_m": span,
                "count": int(count),
                "unique_count": int(unique_count),
                "missed_through": bool(missed_through),
                "vertex_duplicate": bool(vertex_duplicate),
            },
        )
    except Exception:
        return


def prove_clip_near(args, result):
    try:
        pts = _arg(args, "pts", 0)
        limit = _num_or_none(_arg(args, "limit_m", 1))
        if pts is None or limit is None:
            return
        arr = np.asarray(pts, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            return

        pieces = result if isinstance(result, (list, tuple)) else []
        missed_through = False
        if len(arr) == 2:
            da = float(np.hypot(arr[0, 0], arr[0, 1]))
            db = float(np.hypot(arr[1, 0], arr[1, 1]))
            seg_d = _segment_distance_origin(arr[0], arr[1])
            through = bool(da > limit + 1e-6 and db > limit + 1e-6 and seg_d < limit - 1e-6)
            missed_through = bool(through and len(pieces) == 0)

        span = float(np.hypot(arr[-1, 0] - arr[0, 0], arr[-1, 1] - arr[0, 1]))
        emit(
            "WATER.CLIP_NEAR",
            req=["REQ-0006"],
            detail={
                "limit_m": float(limit),
                "span_m": span,
                "piece_count": len(pieces),
                "missed_through": bool(missed_through),
            },
        )
    except Exception:
        return


def prove_clip_runs(args, result):
    try:
        pts = _arg(args, "pts", 0)
        limit = _num_or_none(_arg(args, "limit_m", 1))
        if pts is None or limit is None:
            return
        arr = np.asarray(pts, dtype=float)
        if arr.ndim != 2 or len(arr) < 2:
            return

        runs = result if isinstance(result, (list, tuple)) else []
        missed_through = False
        if len(arr) == 2:
            da = float(np.hypot(arr[0, 0], arr[0, 1]))
            db = float(np.hypot(arr[1, 0], arr[1, 1]))
            seg_d = _segment_distance_origin(arr[0], arr[1])
            through = bool(da > limit + 1e-6 and db > limit + 1e-6 and seg_d < limit - 1e-6)
            missed_through = bool(through and len(runs) == 0)

        span = float(np.hypot(arr[-1, 0] - arr[0, 0], arr[-1, 1] - arr[0, 1]))
        emit(
            "WATER.CLIP_RUNS",
            req=["REQ-0006"],
            detail={
                "limit_m": float(limit),
                "span_m": span,
                "run_count": len(runs),
                "missed_through": bool(missed_through),
            },
        )
    except Exception:
        return


PROVE = {
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_ask": prove_ask,
    "geosite.water:_query": prove_query,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:clip_runs_near": prove_clip_runs,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import math
import urllib.error

import numpy as np
from pyproj import Transformer

from geosite import water

SITE_LAT = 51.5
SITE_LON = -0.1
EPSG = 32630


def _site_xy():
    transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    return transformer.transform(SITE_LON, SITE_LAT)


def _inverse():
    return Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)


def _rel_point(inv, sx, sy, x, y):
    lon, lat = inv.transform(sx + x, sy + y)
    return (lon, lat)


class _FlatNearGrid:
    def __init__(self, sx, sy, radius_m=15000.0):
        self.sx = sx
        self.sy = sy
        self.radius_m = radius_m

    def point_value(self, x, y):
        if math.hypot(x - self.sx, y - self.sy) <= self.radius_m:
            return 0.0
        return float("nan")


class _EastSlopeGrid:
    def __init__(self, sx):
        self.sx = sx

    def point_value(self, x, y):
        return 0.01 * (x - self.sx)


def _way(osm_id, name, lonlat, kind="river"):
    return {
        "type": "way",
        "id": osm_id,
        "tags": {"waterway": kind, "name": name},
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in lonlat],
    }


def _closed_way(osm_id, tags, lon=0.0, lat=51.0):
    delta = 0.001
    ring = [
        {"lon": lon, "lat": lat},
        {"lon": lon + delta, "lat": lat},
        {"lon": lon + delta, "lat": lat + delta},
        {"lon": lon, "lat": lat + delta},
        {"lon": lon, "lat": lat},
    ]
    return {"type": "way", "id": osm_id, "tags": tags, "geometry": ring}


def test_visibility_from_site_on_flat_dem():
    sx, sy = _site_xy()
    inv = _inverse()
    coords = [_rel_point(inv, sx, sy, x, 0.0) for x in np.linspace(-9000.0, 9000.0, 41)]
    line = water.MergedLine(
        key="osm-VIS_TEST-river",
        name="VIS_TEST",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="vis",
        tags={"waterway": "river"},
    )
    water.measure_feature(
        line,
        site_xy=np.array([sx, sy]),
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=_FlatNearGrid(sx, sy, 15000.0),
    )


def test_measure_water_flow_agreement_global_share():
    sx, sy = _site_xy()
    inv = _inverse()
    grid = _EastSlopeGrid(sx)

    up_coords = [_rel_point(inv, sx, sy, x, 1000.0) for x in np.linspace(-2000.0, 2000.0, 21)]

    down1 = [
        _rel_point(inv, sx, sy, 500.0, 2200.0),
        _rel_point(inv, sx, sy, -500.0, 2200.0),
    ]
    down2 = [
        _rel_point(inv, sx, sy, 500.0, 3200.0),
        _rel_point(inv, sx, sy, -500.0, 3200.0),
    ]
    down3 = [
        _rel_point(inv, sx, sy, 500.0, 4200.0),
        _rel_point(inv, sx, sy, -500.0, 4200.0),
    ]

    payload = {
        "elements": [
            _way(7101, "FLOWUP", up_coords),
            _way(7102, "FLOWDOWN1", down1),
            _way(7103, "FLOWDOWN2", down2),
            _way(7104, "FLOWDOWN3", down3),
        ]
    }

    water.measure_water(
        SITE_LAT,
        SITE_LON,
        epsg=EPSG,
        grid=grid,
        site_xy=np.array([sx, sy]),
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )


class _Response:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self.data


def test_ask_does_not_accept_empty_from_single_mirror(monkeypatch):
    def fake_urlopen(req, timeout=None):
        if "partial" in req.full_url:
            return _Response(b'{"elements": []}')
        raise urllib.error.URLError("mirror unavailable")

    monkeypatch.setattr(
        water,
        "MIRRORS",
        ["https://partial.invalid/api", "https://down1.invalid/api", "https://down2.invalid/api"],
    )
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *args, **kwargs: None)

    water._ask("TEST_EMPTY_CONFIRM", retries=1, timeout=1)


def test_query_and_polygon_tags():
    water._query(SITE_LAT, SITE_LON, 8000)
    payload = {
        "elements": [
            _closed_way(8101, {"landuse": "reservoir", "name": "PROBE_POLY_RES"}),
            _closed_way(8102, {"landuse": "basin", "name": "PROBE_POLY_BASIN"}),
            _closed_way(8103, {"water": "pond", "name": "PROBE_POLY_WATER"}),
            _closed_way(8104, {"natural": "water", "name": "PROBE_POLY_NATURAL"}),
        ]
    }
    water.parse_features(payload)


def test_circle_crossings_and_clipping_with_both_vertices_outside():
    through = np.array([[-5000.0, 0.0], [5000.0, 0.0]])
    water._crossings_with_circle(through, 1000.0)
    water.clip_near(through, 1000.0)
    water.clip_runs_near(through, 1000.0)

    vertex_on_circle = np.array([[-2000.0, 0.0], [-1000.0, 0.0], [0.0, 0.0]])
    water._crossings_with_circle(vertex_on_circle, 1000.0)


def test_confluence_at_five_kilometres_inside_eight_kilometre_radius():
    sx, sy = _site_xy()
    inv = _inverse()

    main = [
        _rel_point(inv, sx, sy, 3500.0, 0.0),
        _rel_point(inv, sx, sy, 6500.0, 0.0),
    ]
    trib = [
        _rel_point(inv, sx, sy, 5000.0, -1000.0),
        _rel_point(inv, sx, sy, 5000.0, 1000.0),
    ]

    payload = {
        "elements": [
            _way(9101, "CONF_MAIN", main),
            _way(9102, "CONF_TRIB", trib),
        ]
    }

    water.measure_water(
        SITE_LAT,
        SITE_LON,
        epsg=EPSG,
        grid=None,
        site_xy=np.array([sx, sy]),
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "В measure_feature видимость считается через _line_of_sight(grid, np.zeros(2), absolute_mouth_xy): начало луча передано в локальных нулях, а DEM читается в абсолютных UTM-координатах, поэтому точка участка попадает вне сетки и outflow_visible получается null вместо true/false.",
  "REQ-0002#C1": "measure_water после выбора правила перезаписывает flow_agree значением flow_share >= 0.6, где flow_share — общая доля кусков OSM по всей выборке, а не согласие DEM и OSM для данного водотока. Поэтому при противоположных flow_dem_dir и flow_osm_dir flow_agree может стать true.",
  "REQ-0003#C1": "_ask возвращает пустой ответ, если хотя бы одно зеркало вернуло elements: [], а остальные завершились ошибками; обещание требует подтверждения пустоты всеми зеркалами.",
  "REQ-0004#C1": "Overpass-запрос _query не содержит фильтров landuse=reservoir и landuse=basin, хотя docs/calc/water_share.md включает эти полигоны в расчёт доли воды.",
  "REQ-0004#C2": "Overpass-запрос _query не запрашивает отдельный ключ water=*; есть только waterway=* и natural=water, поэтому вода, размеченная только water=*, не попадает в выборку.",
  "REQ-0005#C1": "_kind_of/parse_features не распознают замкнутые полигоны с landuse=reservoir, landuse=basin или только water=* без natural=water и отбрасывают их как kind=other.",
  "REQ-0006#C1": "_crossings_with_circle пропускает отрезок, если обе его вершины лежат по одну сторону окружности, поэтому проходящий сквозь круг отрезок с двумя внешними вершинами даёт ноль пересечений вместо двух.",
  "REQ-0006#C2": "_crossings_with_circle считает одну и ту же вершину точно на окружности дважды — по двум соседним отрезкам, поэтому число пересечений завышается.",
  "REQ-0006#C3": "clip_near обрабатывает переход границы только когда одна из вершин внутри круга; отрезок с обеими внешними вершинами, проходящий через круг, теряется целиком.",
  "REQ-0006#C4": "clip_runs_near требует хотя бы две вершины внутри круга и возвращает пустой список для отрезка с обеими внешними вершинами, проходящего через круг.",
  "REQ-0010#C1": "measure_water заранее фильтрует линии для поиска слияний условием расстояния меньше 3000 м, хотя find_confluences получает radius_m=8000. Слияние двух рек на 5 км внутри восьмикилометрового радиуса не попадает в пакет."
}
>>>
