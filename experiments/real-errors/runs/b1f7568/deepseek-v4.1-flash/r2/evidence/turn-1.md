<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 76341, "completion_tokens": 57619, "total_tokens": 133960, "prompt_tokens_details": {"cached_tokens": 2816}, "completion_tokens_details": {"reasoning_tokens": 47306}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0456086, "allowance": 0.02736516, "tokens": {"input": 73525, "output": 57619, "reasoning": 47306, "cache_read": 2816, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля русла фиксируется только при отношении длины к разрыву не меньше 3, повороте не меньше 180° и площади кольца не меньше 0.05·gap²; иначе это не петля.",
    "source": "README.md, раздел «Что именно считается», пункт «Излучина»; src/geosite/water.py, docstring _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "В логе есть хотя бы одна распознанная петля, и нет ни одной распознанной петли, нарушающей хотя бы один из трёх объявленных порогов.",
        "expect": [
          {
            "match": {
              "event": "LOOP.DETECT.CHECK",
              "detail.loop_true": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "LOOP.DETECT.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Уверенность петли определяется по худшему запасу относительно трёх порогов: меньше 10 % — low, до 30 % — medium, дальше — high.",
    "source": "src/geosite/water.py, docstring loop_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого вызова loop_confidence записанная уверенность совпадает с правилом по минимальному относительному запасу.",
        "expect": [
          {
            "match": {
              "event": "LOOP.CONF.CHECK",
              "detail.loop_conf": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "LOOP.CONF.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Водные врата считают ширину и высоты бортов, enclosure = mean(left_hill_m, right_hill_m) / (width_m / 2), closure_index = enclosure / (1 + enclosure); при двух упёршихся сторонах closure_index равен null с причиной flat_valley, при любом упоре уверенность low.",
    "source": "docs/calc/water_mouth.md, разделы «Формула и пороги» и «Предел замера»",
    "claims": [
      {
        "id": "C1",
        "text": "В логе нет водных врат с нарушенной формулой enclosure/closure_index, неверным признаком width_capped, неверной причиной flat_valley или неверной уверенностью по правилам документа.",
        "expect": [
          {
            "match": {
              "event": "MOUTH.CHECK",
              "detail.has_result": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "MOUTH.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Длина русла в круге радиуса radius_m измеряется как длина части ломаной, реально лежащей внутри круга.",
    "source": "src/geosite/water.py, docstring _coverage_m",
    "claims": [
      {
        "id": "C1",
        "text": "На контрольном отрезке, пересекающем круг и имеющем оба конца снаружи, измеренная длина совпадает с длиной хорды внутри круга.",
        "expect": [
          {
            "match": {
              "event": "COVERAGE.CHECK",
              "detail.marker": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "COVERAGE.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Пересечения ломаной с окружностью находятся для каждого отрезка, включая отрезок, оба конца которого лежат вне окружности, но сам отрезок проходит сквозь неё.",
    "source": "src/geosite/water.py, docstring _crossings_with_circle",
    "claims": [
      {
        "id": "C1",
        "text": "На контрольном отрезке от −20000 до +20000 м при радиусе 8000 м найдены две точки пересечения.",
        "expect": [
          {
            "match": {
              "event": "CROSSINGS.CHECK",
              "detail.marker": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "CROSSINGS.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Обрезка ломаной по кругу сохраняет участок внутри круга с точками пересечения на границе, даже если ни один исходный узел не лежит внутри круга.",
    "source": "src/geosite/water.py, docstring clip_near",
    "claims": [
      {
        "id": "C1",
        "text": "Контрольный отрезок от −20000 до +20000 м при окне 12000 м даёт один кусок с границами на ±12000 м.",
        "expect": [
          {
            "match": {
              "event": "CLIP.CHECK",
              "detail.marker": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "CLIP.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Видимость ухода воды — прямая видимость по рельефу из точки участка с глазом 2 м до точки выхода воды; при наличии сетки рельефа и водных врат результат должен быть определён, а не отсутствовать из-за неверной точки старта.",
    "source": "README.md, таблица воды, строка «Видимость ухода воды»; src/geosite/water.py, measure_feature и _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "На контрольном ровном DEM с руслом, пересекающим круг 8 км, водные врата существуют, а outflow_visible не равен null.",
        "expect": [
          {
            "match": {
              "event": "MEASURE.CHECK",
              "detail.visibility_marker": true,
              "detail.has_mouth": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "MEASURE.CHECK",
              "detail.visibility_marker": true,
              "detail.visibility_missing": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "При очистке пакета явные null в полях, где null является ответом, сохраняются, а null в прочих полях и пустые списки/словари удаляются.",
    "source": "src/geosite/pack.py, docstring _prune и константа KEEP_NULL",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого словаря, переданного в _prune, наличие ключей после очистки совпадает с правилом KEEP_NULL и удаления пустых контейнеров.",
        "expect": [
          {
            "match": {
              "event": "PRUNE.CHECK"
            },
            "min": 1
          },
          {
            "none": {
              "event": "PRUNE.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Сериализация пакета оставляет валидный JSON и сохраняет все объекты воды без изменения их числа.",
    "source": "src/geosite/pack.py, docstring _dump_pack",
    "claims": [
      {
        "id": "C1",
        "text": "Для пакета с двумя объектами воды результат _dump_pack разбирается как JSON и содержит два объекта воды.",
        "expect": [
          {
            "match": {
              "event": "DUMP.CHECK",
              "detail.has_water": true,
              "detail.ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "DUMP.CHECK",
              "detail.ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Если фасад не задан, ось по модели направляет спину к горе с наибольшим максимумом в кольце 2–8 км мезо-охвата, а фасад — на 180° от неё.",
    "source": "README.md, раздел «Использование»; src/geosite/cli.py, docstring _model_facing",
    "claims": [
      {
        "id": "C1",
        "text": "Рассчитанный фасад совпадает с противоположным направлением к найденной по кольцу 2–8 км горе, и причина содержит имя этой горы.",
        "expect": [
          {
            "match": {
              "event": "FACING.CHECK",
              "detail.model_case": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "FACING.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Труба — свойство всей линии: hidden_share равна доле скрытой длины; при hidden_share не меньше 0.8 водоток получает kind culvert и visible false.",
    "source": "README.md, таблица воды, строка «Скрытая вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Для составной линии из скрытого и открытого кусков зафиксированная hidden_share равна отношению скрытой длины к полной.",
        "expect": [
          {
            "match": {
              "event": "MERGE.HIDDEN.CHECK",
              "detail.hidden_marker": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "MERGE.HIDDEN.CHECK",
              "detail.bad": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share не меньше 0.8 при измерении получает kind culvert и visible false.",
        "expect": [
          {
            "match": {
              "event": "MEASURE.CHECK",
              "detail.hidden_marker": true,
              "detail.kind": "culvert",
              "detail.visible": false
            },
            "min": 1
          },
          {
            "none": {
              "event": "MEASURE.CHECK",
              "detail.hidden_marker": true,
              "detail.hidden_bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Поля с эвристикой сопровождаются парной уверенностью: flow_chosen — flow_confidence, water_mouth.closure_index и enclosure — water_mouth.closure_confidence.",
    "source": "docs/calc/invariants.md, инвариант I-10",
    "claims": [
      {
        "id": "C1",
        "text": "Среди измеренных водных объектов нет записи с flow_chosen без flow_confidence и нет водных врат с closure_index или enclosure без closure_confidence.",
        "expect": [
          {
            "match": {
              "event": "MEASURE.CHECK"
            },
            "min": 1
          },
          {
            "none": {
              "event": "MEASURE.CHECK",
              "detail.i10_bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Слияния на один водоток ограничены max_per_line, отсортированы по расстоянию и не выходят за радиус поиска.",
    "source": "src/geosite/water.py, docstring find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "В каждом результате find_confluences списки слияний не длиннее max_per_line, отсортированы по dist_m и содержат только dist_m не больше radius_m.",
        "expect": [
          {
            "match": {
              "event": "CONF.CHECK"
            },
            "min": 1
          },
          {
            "none": {
              "event": "CONF.CHECK",
              "detail.bad": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Сохранённый ответ Overpass читается как gzip по магии файла, даже если расширение файла не .gz.",
    "source": "src/geosite/cli.py, docstring _load_osm_file",
    "claims": [
      {
        "id": "C1",
        "text": "Gzip-файл с именем magic_gzip.json успешно прочитан и содержит элементы ответа Overpass.",
        "expect": [
          {
            "match": {
              "event": "OSM.FILE.CHECK",
              "detail.magic_case": true,
              "detail.elements_count": {
                "gt": 0
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Водотоком считается только линейная геометрия вида river, stream, canal или culvert; площадной контур водоёма водотоком не является.",
    "source": "src/geosite/water.py, docstring is_watercourse; E-018",
    "claims": [
      {
        "id": "C1",
        "text": "Результат is_watercourse совпадает с правилом geom == line и kind из {river, stream, canal, culvert}.",
        "expect": [
          {
            "match": {
              "event": "COURSE.CHECK"
            },
            "min": 1
          },
          {
            "none": {
              "event": "COURSE.CHECK",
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

import json
import math
from pathlib import Path

import numpy as np
from probe import emit

_KEEP_NULL = {
    "closure_index", "closure_reason", "tidal", "dem_reason", "flow_dem_dir",
    "water_share", "outflow_visible", "confidence", "source", "exit",
}


def _haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _is_hidden_tags(tags: dict) -> bool:
    tags = tags or {}
    values = " ".join(str(tags.get(k, "")).lower() for k in
                      ("tunnel", "covered", "location", "indoor", "layer")).split()
    if "underground" in values or "culvert" in values:
        return True
    return str(tags.get("tunnel", "")).lower() in {"yes", "culvert"} or \
        str(tags.get("covered", "")).lower() in {"yes", "culvert"}


def _inside_segment_m(a, b, radius: float) -> float:
    ax, ay = float(a[0]), float(a[1])
    bx, by = float(b[0]), float(b[1])
    dx, dy = bx - ax, by - ay
    aa = dx * dx + dy * dy
    if aa <= 0.0:
        return 0.0
    bb = 2.0 * (ax * dx + ay * dy)
    cc = ax * ax + ay * ay - radius * radius
    disc = bb * bb - 4.0 * aa * cc
    cuts = [0.0, 1.0]
    if disc > 0.0:
        root = math.sqrt(disc)
        t1 = (-bb - root) / (2.0 * aa)
        t2 = (-bb + root) / (2.0 * aa)
        for t in (t1, t2):
            if 0.0 < t < 1.0:
                cuts.append(t)
    cuts.sort()
    total = 0.0
    length = math.sqrt(aa)
    for t0, t1 in zip(cuts, cuts[1:]):
        mid = (t0 + t1) / 2.0
        x = ax + dx * mid
        y = ay + dy * mid
        if math.hypot(x, y) <= radius + 1e-9:
            total += (t1 - t0) * length
    return total


def prove_loop_confidence(args, result):
    try:
        ratio = float(args["ratio"])
        turn = float(args["turn_deg"])
        area = float(args["area_k"])
        worst = min(ratio / 3.0 - 1.0, turn / 180.0 - 1.0, area / 0.05 - 1.0)
        expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        confidence = result[1] if isinstance(result, (tuple, list)) and len(result) > 1 else None
        emit("LOOP.CONF.CHECK", req=["REQ-0002"], detail={
            "loop_conf": True,
            "bad": bool(confidence != expected),
            "confidence": confidence,
            "expected": expected,
        })
    except Exception:
        pass


def prove_detect_loop(args, result):
    try:
        if result is None:
            emit("LOOP.DETECT.CHECK", req=["REQ-0001"], detail={
                "loop_true": False, "bad": False,
            })
            return
        is_loop = bool(result.get("is_loop"))
        bad = False
        if is_loop:
            bad = not (
                float(result.get("ratio", 0.0)) >= 3.0 - 1e-9
                and float(result.get("turn_deg", 0.0)) >= 180.0 - 1e-9
                and float(result.get("area_k", 0.0)) >= 0.05 - 1e-9
            )
        emit("LOOP.DETECT.CHECK", req=["REQ-0001"], detail={
            "loop_true": is_loop,
            "bad": bool(bad),
        })
    except Exception:
        pass


def prove_water_mouth(args, result):
    try:
        if result is None:
            emit("MOUTH.CHECK", req=["REQ-0003"], detail={"has_result": False, "bad": False})
            return
        violations = []
        capped = int(result.get("capped_sides") or 0)
        if bool(result.get("width_capped")) != (capped > 0):
            violations.append("width_capped")
        closure_index = result.get("closure_index")
        enclosure = result.get("enclosure")
        conf = result.get("closure_confidence")

        if capped >= 2:
            if closure_index is not None or result.get("closure_reason") != "flat_valley":
                violations.append("flat_valley")
            if conf != "low":
                violations.append("capped2_confidence")
        else:
            if result.get("closure_reason") is not None:
                violations.append("reason_without_two_caps")
            if enclosure is None or closure_index is None:
                violations.append("missing_enclosure_or_closure")
            width = float(result.get("width_m") or 0.0)
            lh = float(result.get("left_hill_m") or 0.0)
            rh = float(result.get("right_hill_m") or 0.0)
            if enclosure is not None and width > 0.0:
                expected_enclosure = ((lh + rh) / 2.0) / (width / 2.0)
                if abs(float(enclosure) - expected_enclosure) > 0.02:
                    violations.append("enclosure_formula")
            if enclosure is not None and float(enclosure) < 90.0 and closure_index is not None:
                expected_ci = round(float(enclosure) / (1.0 + float(enclosure)), 3)
                if abs(float(closure_index) - expected_ci) > 0.002:
                    violations.append("closure_formula")
            if enclosure is not None:
                enc = float(enclosure)
                # не проверяем уверенность вплотную к границе округления порога
                near_threshold = abs(enc - 0.05) < 0.005 or abs(enc - 0.20) < 0.005
                if not near_threshold:
                    if capped > 0 or enc < 0.05:
                        expected_conf = "low"
                    elif enc >= 0.20:
                        expected_conf = "high"
                    else:
                        expected_conf = "medium"
                    if conf != expected_conf:
                        violations.append("confidence")
        emit("MOUTH.CHECK", req=["REQ-0003"], detail={
            "has_result": True,
            "bad": bool(violations),
            "violations": ",".join(violations) if violations else None,
        })
    except Exception:
        pass


def prove_coverage(args, result):
    try:
        coords = args.get("coords")
        if not coords or len(coords) != 2:
            return
        if not (abs(float(coords[0][0]) - 44.0) < 1e-9
                and abs(float(coords[0][1]) - 56.0) < 1e-9
                and abs(float(coords[1][0]) - 44.2) < 1e-9
                and abs(float(coords[1][1]) - 56.0) < 1e-9):
            return
        from pyproj import Transformer

        epsg = int(args.get("epsg"))
        site_xy = args.get("site_xy")
        radius = float(args.get("radius_m"))
        tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        x0, y0 = tr.transform(float(coords[0][0]), float(coords[0][1]))
        x1, y1 = tr.transform(float(coords[1][0]), float(coords[1][1]))
        sx, sy = float(site_xy[0]), float(site_xy[1])
        expected = _inside_segment_m((x0 - sx, y0 - sy), (x1 - sx, y1 - sy), radius)
        got = float(result)
        emit("COVERAGE.CHECK", req=["REQ-0004"], detail={
            "marker": True,
            "bad": bool(abs(got - expected) > 1.0),
            "expected_m": round(expected, 2),
            "got_m": round(got, 2),
        })
    except Exception:
        pass


def prove_crossings(args, result):
    try:
        pts = np.asarray(args.get("pts"), dtype=float)
        radius = float(args.get("radius"))
        if pts.shape != (2, 2):
            return
        if not (abs(pts[0, 0] + 20000.0) < 1e-6 and abs(pts[0, 1]) < 1e-6
                and abs(pts[1, 0] - 20000.0) < 1e-6 and abs(pts[1, 1]) < 1e-6
                and abs(radius - 8000.0) < 1e-6):
            return
        hits = list(result or [])
        bad = len(hits) != 2
        if not bad:
            xs = sorted(float(h[0]) for h in hits)
            ys = [float(h[1]) for h in hits]
            bad = not (abs(xs[0] + 8000.0) < 1.0 and abs(xs[1] - 8000.0) < 1.0
                       and all(abs(y) < 1.0 for y in ys))
        emit("CROSSINGS.CHECK", req=["REQ-0005"], detail={
            "marker": True,
            "bad": bool(bad),
            "count": len(hits),
        })
    except Exception:
        pass


def prove_clip(args, result):
    try:
        pts = np.asarray(args.get("pts"), dtype=float)
        limit = float(args.get("limit_m"))
        if pts.shape != (2, 2):
            return
        if not (abs(pts[0, 0] + 20000.0) < 1e-6 and abs(pts[0, 1]) < 1e-6
                and abs(pts[1, 0] - 20000.0) < 1e-6 and abs(pts[1, 1]) < 1e-6
                and abs(limit - 12000.0) < 1e-6):
            return
        pieces = list(result or [])
        bad = len(pieces) != 1
        if not bad:
            piece = np.asarray(pieces[0], dtype=float)
            bad = not (
                piece.shape[0] >= 2
                and abs(float(piece[0, 0]) + 12000.0) < 1.0
                and abs(float(piece[-1, 0]) - 12000.0) < 1.0
                and abs(float(piece[0, 1])) < 1.0
                and abs(float(piece[-1, 1])) < 1.0
            )
        emit("CLIP.CHECK", req=["REQ-0006"], detail={
            "marker": True,
            "bad": bool(bad),
            "pieces": len(pieces),
        })
    except Exception:
        pass


def prove_prune(args, result):
    try:
        value = args.get("value")
        if not isinstance(value, dict) or not isinstance(result, dict):
            return
        bad = False
        for key, item in value.items():
            if item is None:
                expected_keep = key in _KEEP_NULL
            elif isinstance(item, (list, dict)) and not item:
                expected_keep = False
            else:
                expected_keep = True
            if (key in result) != expected_keep:
                bad = True
        emit("PRUNE.CHECK", req=["REQ-0008"], detail={"bad": bool(bad)})
    except Exception:
        pass


def prove_dump(args, result):
    try:
        payload = args.get("payload") or {}
        water_in = payload.get("water") or []
        ok = False
        try:
            parsed = json.loads(result)
            ok = len(parsed.get("water") or []) == len(water_in)
        except Exception:
            ok = False
        emit("DUMP.CHECK", req=["REQ-0009"], detail={
            "ok": bool(ok),
            "has_water": bool(water_in),
        })
    except Exception:
        pass


def prove_model_facing(args, result):
    try:
        measured = args.get("measured") or {}
        sectors = measured.get("sectors") or []
        if not sectors:
            return
        for sector in sectors:
            rings = sector.get("rings") or []
            if len(rings) < 3:
                return
        best_idx = max(
            range(len(sectors)),
            key=lambda i: sectors[i]["rings"][2]["max_rel_elev_m"],
        )
        expected = (best_idx * 15.0 + 180.0) % 360.0
        facing, why = result
        diff = abs((float(facing) - expected + 180.0) % 360.0 - 180.0)
        best_name = sectors[best_idx].get("mountain")
        bad = diff > 0.05 or (best_name is not None and str(best_name) not in str(why))
        emit("FACING.CHECK", req=["REQ-0010"], detail={
            "model_case": True,
            "bad": bool(bad),
            "expected_deg": round(expected, 3),
            "got_deg": round(float(facing), 3),
        })
    except Exception:
        pass


def prove_merge_by_name(args, result):
    try:
        features = args.get("features") or []
        marker_features = [f for f in features if getattr(f, "name", None) == "HiddenShareClaim"]
        if not marker_features:
            return
        total = 0.0
        hidden = 0.0
        for feature in features:
            coords = getattr(feature, "coords", None) or []
            length = 0.0
            for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
                length += _haversine_m(lon1, lat1, lon2, lat2)
            if getattr(feature, "name", None) == "HiddenShareClaim":
                total += length
                if _is_hidden_tags(getattr(feature, "tags", {}) or {}):
                    hidden += length
        if total <= 0.0:
            return
        expected = round(hidden / total, 2)
        lines = [line for line in (result or []) if getattr(line, "name", None) == "HiddenShareClaim"]
        got = getattr(lines[0], "hidden_share", None) if lines else None
        bad = not lines or got is None or abs(float(got) - expected) > 0.011
        emit("MERGE.HIDDEN.CHECK", req=["REQ-0011"], detail={
            "hidden_marker": True,
            "bad": bool(bad),
            "expected": expected,
            "got": got,
        })
    except Exception:
        pass


def prove_measure_feature(args, result):
    try:
        if result is None:
            return
        detail = {}
        req = ["REQ-0012"]

        flow_chosen = getattr(result, "flow_chosen", None)
        flow_confidence = getattr(result, "flow_confidence", None)
        i10_bad = flow_chosen is not None and flow_confidence is None

        mouth = getattr(result, "water_mouth", None)
        if isinstance(mouth, dict):
            has_pair_field = ("closure_index" in mouth) or ("enclosure" in mouth)
            if has_pair_field and mouth.get("closure_confidence") is None:
                i10_bad = True
        detail["i10_bad"] = bool(i10_bad)

        feature = args.get("feature")
        name = getattr(feature, "name", None)

        if name == "VisibilityClaim":
            req.append("REQ-0007")
            outflow = getattr(result, "outflow_visible", None)
            detail.update({
                "visibility_marker": True,
                "has_mouth": bool(mouth is not None),
                "visibility_missing": bool(outflow is None),
                "outflow_visible": outflow,
            })

        if name == "HiddenShareClaim":
            req.append("REQ-0011")
            kind = getattr(result, "kind", None)
            visible = getattr(result, "visible", None)
            detail.update({
                "hidden_marker": True,
                "kind": kind,
                "visible": visible,
                "hidden_bad": bool(not (kind == "culvert" and visible is False)),
            })

        emit("MEASURE.CHECK", req=req, detail=detail)
    except Exception:
        pass


def prove_find_confluences(args, result):
    try:
        if not isinstance(result, dict):
            return
        radius = float(args.get("radius_m", 8000.0))
        max_per_line = int(args.get("max_per_line", 5))
        bad = False
        for items in result.values():
            if items is None:
                continue
            if len(items) > max_per_line:
                bad = True
            distances = [float(item.get("dist_m", 0.0)) for item in items]
            if distances != sorted(distances):
                bad = True
            if any(d > radius + 0.2 for d in distances):
                bad = True
        emit("CONF.CHECK", req=["REQ-0013"], detail={"bad": bool(bad)})
    except Exception:
        pass


def prove_is_watercourse(args, result):
    try:
        obj = args.get("obj")
        geom = getattr(obj, "geom", "line")
        kind = getattr(obj, "kind", None)
        expected = geom == "line" and kind in {"river", "stream", "canal", "culvert"}
        emit("COURSE.CHECK", req=["REQ-0015"], detail={
            "bad": bool(bool(result) != expected),
            "geom": geom,
            "kind": kind,
        })
    except Exception:
        pass


def prove_load_osm_file(args, result):
    try:
        path = Path(str(args.get("path", "")))
        elements = result.get("elements") if isinstance(result, dict) else None
        emit("OSM.FILE.CHECK", req=["REQ-0014"], detail={
            "magic_case": bool(path.name == "magic_gzip.json"),
            "elements_count": int(len(elements or [])),
        })
    except Exception:
        pass


PROVE = {
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:is_watercourse": prove_is_watercourse,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:_dump_pack": prove_dump,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import gzip
import json
import math


def test_scenario_loop_confidence_and_detection():
    import numpy as np
    from geosite import water

    water.loop_confidence(3.0, 180.0, 0.05)
    water.loop_confidence(3.6, 230.0, 0.08)
    water.loop_confidence(4.5, 300.0, 0.12)

    radius_m = 1200.0
    neck_m = 250.0
    step_deg = 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius_m * math.sin(a), radius_m * (1.0 - math.cos(a))))
        angle += step_deg
    pts.append((neck_m / 2.0, -neck_m / 2.0))
    ring = np.array(pts, dtype=float)
    water._detect_loop(ring - np.array([0.0, 1200.0]))


def test_scenario_water_mouth_formula():
    import numpy as np
    from affine import Affine
    from geosite import water
    from geosite.dem import DemGrid

    res = 50.0
    n = 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2.0
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    grid = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   "EPSG:32630", res)
    site_xy = np.array([n * res / 2.0, n * res / 2.0])
    water._water_mouth(grid, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site_xy)

    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site_xy)


def test_scenario_coverage_crossings_clip():
    import numpy as np
    from pyproj import Transformer
    from geosite import water

    epsg = 32638
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(44.1, 56.0))
    water._coverage_m([(44.0, 56.0), (44.2, 56.0)], site_xy, epsg, 3000.0)

    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]])
    water._crossings_with_circle(pts, 8000.0)
    water.clip_near(pts, 12000.0)


def test_scenario_outflow_visibility():
    import numpy as np
    from affine import Affine
    from pyproj import Transformer
    from geosite import water
    from geosite.dem import DemGrid

    lat, lon = 51.5, -0.1
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_x, site_y = tr.transform(lon, lat)
    site_xy = np.array([site_x, site_y], dtype=float)

    n = 401
    res = 50.0
    x_min = site_x - n * res / 2.0
    y_max = site_y + n * res / 2.0
    data = np.zeros((n, n), dtype="float32")
    grid = DemGrid(data, Affine(res, 0, x_min, 0, -res, y_max),
                   f"EPSG:{epsg}", res)

    metres = [(-10000.0, 0.0), (-5000.0, 0.0), (0.0, 0.0),
              (5000.0, 0.0), (10000.0, 0.0)]
    coords = [inv.transform(site_x + dx, site_y + dy) for dx, dy in metres]
    feature = water.MergedLine(
        "osm-vis-cl-river", "VisibilityClaim", "river", coords, 1, False, 0.0,
        tags={"waterway": "river"},
    )
    water.measure_feature(feature, site_xy=site_xy, lat=lat, lon=lon,
                          epsg=epsg, grid=grid, meso_radius_m=8000.0)


def test_scenario_hidden_share_and_watercourse():
    from geosite.water import Feature, is_watercourse, measure_feature, merge_by_name, to_utm

    hidden = Feature(
        101, "way", "HiddenShareClaim", "river",
        {"waterway": "river", "tunnel": "culvert"},
        [(-0.010, 51.0), (-0.001, 51.0)], False,
    )
    open_part = Feature(
        102, "way", "HiddenShareClaim", "river",
        {"waterway": "river"},
        [(-0.0009, 51.0), (0.0, 51.0)], False,
    )
    merged = merge_by_name([hidden, open_part])
    site_xy = to_utm([(0.0, 51.0)], 32630)[0]
    measure_feature(merged[0], site_xy=site_xy, lat=51.0, lon=0.0,
                    epsg=32630, grid=None)

    area = Feature(
        103, "way", "Lake", "lake", {"natural": "water"},
        [(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.0)],
        True, geom="area",
    )
    line = Feature(
        104, "way", "R", "river", {"waterway": "river"},
        [(0.0, 0.0), (0.01, 0.0)], False,
    )
    is_watercourse(area)
    is_watercourse(line)


def test_scenario_prune_and_dump():
    from geosite import pack

    pack._prune({
        "closure_index": None,
        "other": None,
        "empty_list": [],
        "empty_dict": {},
        "nested": {"a": None, "b": 1},
        "keep": 2,
    })
    pack._dump_pack({
        "schema": "site_pack/2",
        "water": [{"id": "w1"}, {"id": "w2"}],
        "sectors": [],
    })


def test_scenario_osm_gzip_magic(tmp_path):
    from geosite import cli

    path = tmp_path / "magic_gzip.json"
    payload = {"version": 0.6, "elements": [{"type": "way", "id": 1}]}
    path.write_bytes(gzip.compress(json.dumps(payload).encode("utf-8")))
    cli._load_osm_file(str(path))
>>>
<<<FILE bugs.json
{
  "REQ-0004#C1": "_coverage_m считает сегмент целиком по одной проверке его середины. Для сегмента, пересекающего круг и имеющего оба конца снаружи, но середину внутри, он прибавляет всю длину сегмента, а не длину его части внутри круга.",
  "REQ-0005#C1": "_crossings_with_circle пропускает отрезок, у которого оба конца вне окружности: проверка (da-r)*(db-r) > 0 отсекает случай, когда сам отрезок проходит сквозь круг. В результате для хорды от −20000 до +20000 м при радиусе 8000 м возвращается пустой список вместо двух пересечений.",
  "REQ-0006#C1": "clip_near не обнаруживает пересечение сегмента с кругом, если оба конца сегмента вне круга. Контрольный отрезок от −20000 до +20000 м при окне 12000 м возвращает пустой список вместо куска от −12000 до +12000 м.",
  "REQ-0007#C1": "measure_feature вызывает _line_of_sight с начальной точкой np.zeros(2), тогда как координаты сетки и точки выхода воды абсолютные в UTM. Начальная точка попадает вне сетки, z0 получается NaN, и outflow_visible возвращается равным None вместо вычисленной видимости из точки участка."
}
>>>
