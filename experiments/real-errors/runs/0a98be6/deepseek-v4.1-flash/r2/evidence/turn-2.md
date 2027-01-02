<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 98101, "completion_tokens": 29866, "total_tokens": 127967, "prompt_tokens_details": {"cached_tokens": 83456}, "completion_tokens_details": {"reasoning_tokens": 15295}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02036672, "allowance": 0.01222003, "tokens": {"input": 14645, "output": 29866, "reasoning": 15295, "cache_read": 83456, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Длина русла в круге 2 км — это фактическая протяжённость частей отрезков внутри круга, а не длина отрезков, чья середина попала в круг.",
    "source": "docs/calc/invariants.md (I-07a, length_2km_m); src/geosite/water.py: _coverage_m",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого односегментного вызова _coverage_m найденная длина совпадает с точной длиной пересечения отрезка с кругом radii radius_m (допуск 1 м).",
        "expect": [
          {
            "match": {
              "event": "WATER.COVERAGE",
              "detail.segments": {"eq": 1}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.COVERAGE",
              "detail.segments": {"eq": 1},
              "detail.abs_diff_m": {"gt": 1.0}
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Участок ломаной, пересекающий круг окна выборки, должен сохраняться при нарезке окном; его нельзя терять только потому, что внутри круга нет вершины или она одна.",
    "source": "src/geosite/water.py: clip_runs_near, measure_water; README «Вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Если ломаная пересекает круг limit_m, результат clip_runs_near не пуст.",
        "expect": [
          {
            "match": {
              "event": "CLIP.RUNS",
              "detail.segments": {"gt": 0}
            },
            "min": 1
          },
          {
            "none": {
              "event": "CLIP.RUNS",
              "detail.empty": {"eq": true},
              "detail.intersects": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Ближайшее расстояние до береговой линии измеряется до ломаной берега, а не только до её вершин.",
    "source": "src/geosite/water.py: _coast_distance_m, nearest_coast_m; README «Вода», приливность у берега",
    "claims": [
      {
        "id": "C1",
        "text": "Для береговой линии из не более чем двух вершин расстояние до неё совпадает с расстоянием до отрезка (допуск 50 м).",
        "expect": [
          {
            "match": {
              "event": "COAST.DIST",
              "detail.max_vertices": {"lte": 2}
            },
            "min": 1
          },
          {
            "none": {
              "event": "COAST.DIST",
              "detail.max_vertices": {"lte": 2},
              "detail.abs_diff_m": {"gt": 50.0}
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "clip_coast оставляет береговую линию, если какой-либо её сегмент проходит в пределах max_m от участка, даже если обе вершины далеко.",
    "source": "src/geosite/water.py: clip_coast; E-046",
    "claims": [
      {
        "id": "C1",
        "text": "Береговая линия из отрезка, проходящего ближе max_m, не отбрасывается.",
        "expect": [
          {
            "match": {
              "event": "CLIP.COAST",
              "detail.line_vertices": {"lte": 2}
            },
            "min": 1
          },
          {
            "none": {
              "event": "CLIP.COAST",
              "detail.dropped_near": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Мультиполигон OSM собирается целиком: все замкнутые внешние кольца дают отдельные полигоны, без произвольного усечения по числу частей.",
    "source": "docs/calc/water_share.md (E-022, «берег собирается в 88 полигонов»); src/geosite/water.py: _assemble_relation",
    "claims": [
      {
        "id": "C1",
        "text": "Для отношения из более чем восьми замкнутых внешних колец число собранных частей равно числу колец.",
        "expect": [
          {
            "match": {
              "event": "RELATION.ASSEMBLED",
              "detail.ring_count": {"gt": 8}
            },
            "min": 1
          },
          {
            "none": {
              "event": "RELATION.ASSEMBLED",
              "detail.truncated": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Остров внутри озера — суша: дыры мультиполигона вычитаются из площади, а участок на острове не считается находящимся внутри водоёма.",
    "source": "docs/calc/water_share.md: «Площадь считается за вычетом дыр: остров внутри озера — суша»; src/geosite/water.py: _measure_waterbody",
    "claims": [
      {
        "id": "C1",
        "text": "Для площадного водоёма с дырой site_inside не бывает true, когда участок лежит внутри дыры; площадь равна площади внешнего кольца минус площадь дыр.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.geom": {"eq": "area"}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.site_inside_hole_bad": {"eq": true}
            }
          },
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.area_hole_mismatch": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Выборка воды из OSM включает площадные way-полигоны landuse=reservoir и landuse=basin, а не только natural=water и отношения.",
    "source": "docs/calc/water_share.md: берутся natural=water, landuse=reservoir, landuse=basin; src/geosite/water.py: _query",
    "claims": [
      {
        "id": "C1",
        "text": "Запрос _query содержит условие way с тегом landuse для reservoir/basin.",
        "expect": [
          {
            "match": {
              "event": "QUERY.CHECK",
              "detail.has_way_landuse": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Водные врата: два упёршихся борта дают closure_index=null и flat_valley; любой упор понижает уверенность до low; width_capped означает именно предел 3 км; малый enclosure<0.05 даёт low; closure_index сопровождается closure_confidence.",
    "source": "docs/calc/water_mouth.md; docs/calc/invariants.md I-10; src/geosite/water.py: _water_mouth",
    "claims": [
      {
        "id": "C1",
        "text": "При capped_sides >= 2 closure_reason равен flat_valley и closure_index отсутствует.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.double_cap_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "При любом capped_sides > 0 уверенность closure_confidence равна low.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.cap_conf_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Если width_capped=true, одна из сторон действительно дошла до предела 3 км, поэтому суммарная ширина не меньше 3000 м.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.width_cap_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "При enclosure < 0.05 уверенность closure_confidence равна low.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.low_enc_conf_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C5",
        "text": "Если closure_index присутствует, рядом присутствует closure_confidence.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH",
              "detail.closure_pair_bad": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Если в круге 2 км русла нет вовсе (length_2km_m=0), у видимого линейного русла вход и выход воды не записываются.",
    "source": "docs/calc/invariants.md I-07b: «вне круга выборки ... in_mountain/out_mountain не пишутся»; src/geosite/water.py: measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "У видимого линейного объекта с length_2km_m <= 0 ни in_mountain, ни out_mountain не заполнены.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.outside_entry_bad": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "У площадного контура водоёма нет речных полей: входа/выхода, изгиба, петли, выбранного течения и водных врат.",
    "source": "docs/calc/invariants.md (E-018); src/geosite/water.py: _measure_waterbody",
    "claims": [
      {
        "id": "C1",
        "text": "Для geom=area речные поля не заполнены.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.geom": {"eq": "area"}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.area_river_fields_present": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Труба — свойство всей линии: при hidden_share >= 0.8 линейное русло получает kind=culvert и visible=false, при hidden_share < 0.8 линия не объявляется трубой; площадные контуры как трубы не описываются.",
    "source": "README «Скрытая вода»; src/geosite/water.py: measure_feature, _measure_waterbody",
    "claims": [
      {
        "id": "C1",
        "text": "Для линейного русла kind=culvert и visible=false появляются ровно при hidden_share >= 0.8.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.hidden_share_present": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.hidden_contract_bad": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Петлёй русло считается только при ratio >= 3, повороте >= 180° и площади кольца >= 0.05·gap²; уверенность петли определяется худшим запасом по трём порогам.",
    "source": "README «Вода»; src/geosite/water.py: _detect_loop, loop_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "Объект loop присутствует только при выполнении всех трёх порогов, и bend_kind=loop согласован с ним.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.loop_contract_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "loop_confidence возвращает low при худшем запасе < 10%, medium при < 30%, иначе high.",
        "expect": [
          {
            "match": {
              "event": "LOOP.CONF"
            },
            "min": 1
          },
          {
            "none": {
              "event": "LOOP.CONF",
              "detail.conf_mismatch": {"eq": true}
            }
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Контур водоёма не считается рекой; замкнутый waterway без area=no считается площадью, а area=no — линией.",
    "source": "src/geosite/water.py: _kind_of, _geom_of; docs/calc/invariants.md E-018",
    "claims": [
      {
        "id": "C1",
        "text": "Тег natural=water + water=river даёт вид lake, а waterway=river — вид river.",
        "expect": [
          {
            "match": {
              "event": "WATER.KIND",
              "detail.probe": {"eq": "area_river"},
              "detail.result": {"eq": "lake"}
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.KIND",
              "detail.probe": {"eq": "river"},
              "detail.result": {"eq": "river"}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "natural=water и замкнутый waterway дают area; waterway с area=no даёт line.",
        "expect": [
          {
            "match": {
              "event": "WATER.GEOM",
              "detail.probe": {"eq": "natural_water"},
              "detail.result": {"eq": "area"}
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.GEOM",
              "detail.probe": {"eq": "closed_river"},
              "detail.result": {"eq": "area"}
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.GEOM",
              "detail.probe": {"eq": "area_no"},
              "detail.result": {"eq": "line"}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "При отсутствии заданного фасада ось берётся по модели: спина к горе с максимальным превышением в кольце 2–8 км, фасад — в противоположную сторону; без пригодного рельефа ось не выдумывается.",
    "source": "README «Использование»; src/geosite/cli.py: _model_facing; tests/test_pack.py: test_axis_does_not_depend_on_hemisphere",
    "claims": [
      {
        "id": "C1",
        "text": "Результат _model_facing совпадает с противоположным азимутом самой высокой горы кольца 2–8 км; при отсутствии числовых превышений возвращается null.",
        "expect": [
          {
            "match": {
              "event": "MODEL.FACING"
            },
            "min": 1
          },
          {
            "none": {
              "event": "MODEL.FACING",
              "detail.matches": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "truncated распознаёт remark Overpass; merge_payloads убирает дубли по (type,id) и сохраняет признак обрезанности, если он был хотя бы в одной части.",
    "source": "src/geosite/water.py: truncated, merge_payloads; fetch_payload docstring",
    "claims": [
      {
        "id": "C1",
        "text": "truncated возвращает true при непустом remark и false без него.",
        "expect": [
          {
            "match": {
              "event": "TRUNCATED",
              "detail.probe": {"eq": "remark"},
              "detail.result": {"eq": true}
            },
            "min": 1
          },
          {
            "match": {
              "event": "TRUNCATED",
              "detail.probe": {"eq": "clean"},
              "detail.result": {"eq": false}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "merge_payloads оставляет два уникальных элемента из трёх записей и сохраняет remark.",
        "expect": [
          {
            "match": {
              "event": "MERGE.PAYLOAD",
              "detail.unique_count": {"eq": 2},
              "detail.has_remark": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Добавление членов отношений в fetch_raw не должно терять remark исходного ответа: иначе fetch_payload не увидит обрезанность и не повторит запрос плитками.",
    "source": "src/geosite/water.py: fetch_raw, fetch_payload, truncated; README «Вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Если к кешированному ответу с remark добавлены члены отношений, результат fetch_raw сохраняет remark.",
        "expect": [
          {
            "match": {
              "event": "FETCH.RAW",
              "detail.marker_scenario": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "FETCH.RAW",
              "detail.marker_scenario": {"eq": true},
              "detail.has_remark": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Выбранное направление течения всегда сопровождается flow_confidence; при теге tidal=yes и отсутствии явного направления действует правило 2: flow_rule=2, flow_chosen=downstream_toward_end, уверенность medium с понижением до low по I-07b при объяснённой одной горе (петля/короткий кусок/касательная); при отсутствии русла в круге 2 км flow_confidence и flow_chosen не пишутся.",
    "source": "docs/calc/invariants.md I-07a/I-07b/I-10; README «Вода»: пять правил выбора течения",
    "claims": [
      {
        "id": "C1",
        "text": "Если flow_chosen не null, flow_confidence не null.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.flow_pair_bad": {"eq": true}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "При явном tidal=yes, отсутствии direction/oneway и виде river/stream выбирается правило 2 (OSM); уверенность medium, с понижением до low по I-07b при объяснённой одной горе, а при 'вне круга выборки' направление и уверенность отсутствуют.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.METRIC",
              "detail.tidal_rule_bad": {"eq": true}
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
import re

import numpy as np
from probe import emit


def _crs_str(crs) -> str:
    s = str(crs)
    if s.startswith("EPSG:"):
        return s
    if s.isdigit():
        return f"EPSG:{s}"
    return s


def _xy_rel(coords, crs, site_xy) -> np.ndarray:
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", _crs_str(crs), always_xy=True)
    site = np.asarray(site_xy, dtype=float)
    out = []
    for c in coords:
        x, y = tr.transform(float(c[0]), float(c[1]))
        out.append((x - site[0], y - site[1]))
    return np.asarray(out, dtype=float)


def _poly_area(p: np.ndarray) -> float:
    if p is None or len(p) < 3:
        return 0.0
    x, y = p[:, 0], p[:, 1]
    return float(abs(np.dot(x[:-1], y[1:]) - np.dot(y[:-1], x[1:])) / 2.0)


def _point_in_ring(x: float, y: float, poly: np.ndarray) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-15) + x1
            if x < xin:
                inside = not inside
    return inside


def _segment_length_inside_circle(p: np.ndarray, q: np.ndarray, radius: float) -> float:
    d = q - p
    a = float(np.dot(d, d))
    if a <= 1e-18:
        return 0.0
    b = 2.0 * float(np.dot(p, d))
    c = float(np.dot(p, p)) - radius * radius
    disc = b * b - 4.0 * a * c
    seg_len = math.sqrt(a)
    if disc < 0.0:
        if float(np.dot(p, p)) <= radius * radius and float(np.dot(q, q)) <= radius * radius:
            return seg_len
        return 0.0
    root = math.sqrt(max(0.0, disc))
    r1 = (-b - root) / (2.0 * a)
    r2 = (-b + root) / (2.0 * a)
    lo = max(0.0, min(r1, r2))
    hi = min(1.0, max(r1, r2))
    if hi <= lo:
        return 0.0
    return (hi - lo) * seg_len


def _seg_distance_origin(p: np.ndarray, q: np.ndarray) -> float:
    d = q - p
    a = float(np.dot(d, d))
    if a <= 1e-18:
        return float(np.hypot(p[0], p[1]))
    t = max(0.0, min(1.0, -float(np.dot(p, d)) / a))
    z = p + d * t
    return float(np.hypot(z[0], z[1]))


def _dist_point_to_polyline_local(point, line) -> float:
    lon0, lat0 = float(point[0]), float(point[1])
    if not line:
        return float("inf")
    coslat = math.cos(math.radians(lat0))
    pts = []
    for lo, la in line:
        dx = math.radians(float(lo) - lon0) * coslat * 6371000.0
        dy = math.radians(float(la) - lat0) * 6371000.0
        pts.append((dx, dy))
    pts = np.asarray(pts, dtype=float)
    if len(pts) == 1:
        return float(np.hypot(pts[0, 0], pts[0, 1]))
    best = float("inf")
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        aa = float(np.dot(d, d))
        if aa <= 1e-18:
            dist = float(np.hypot(a[0], a[1]))
        else:
            t = max(0.0, min(1.0, -float(np.dot(a, d)) / aa))
            z = a + d * t
            dist = float(np.hypot(z[0], z[1]))
        if dist < best:
            best = dist
    return best


def prove_query(args, result):
    q = result if isinstance(result, str) else ""
    has_way = bool(
        re.search(r'way\(around:[^)]*\)\["landuse"', q)
        or re.search(r'\bway\[[^\]]*\]\["landuse"', q)
    )
    has_rel = bool(re.search(r'relation\(around:[^)]*\)\["landuse"', q))
    emit("QUERY.CHECK", req=["REQ-0007"],
         detail={"has_way_landuse": has_way, "has_relation_landuse": has_rel})


def prove_assemble(args, result):
    el = args.get("el") or {}
    members = el.get("members") or []
    geoms = []
    for m in members:
        if m.get("type") != "way":
            continue
        role = (m.get("role") or "").lower()
        if role == "inner":
            continue
        geom = m.get("geometry") or []
        if len(geom) >= 2:
            geoms.append(geom)
    if not geoms:
        return
    closed = []
    for g in geoms:
        if len(g) < 4:
            closed.append(False)
            continue
        try:
            same = (
                abs(float(g[0]["lon"]) - float(g[-1]["lon"])) < 1e-12
                and abs(float(g[0]["lat"]) - float(g[-1]["lat"])) < 1e-12
            )
        except Exception:
            same = False
        closed.append(bool(same))
    if not all(closed):
        return
    returned = len(result or [])
    count = len(geoms)
    emit("RELATION.ASSEMBLED", req=["REQ-0005"],
         detail={
             "ring_count": int(count),
             "returned_count": int(returned),
             "truncated": bool(returned < count),
         })


def prove_coverage(args, result):
    coords = args.get("coords")
    if coords is None:
        return
    try:
        if len(coords) != 2:
            return
    except Exception:
        return
    try:
        crs = args.get("crs")
        site_xy = args.get("site_xy")
        radius = float(args.get("radius_m"))
        pts = _xy_rel(coords, crs, site_xy)
        exact = _segment_length_inside_circle(pts[0], pts[1], radius)
        reported = float(result)
        emit("WATER.COVERAGE", req=["REQ-0001"],
             detail={
                 "segments": 1,
                 "reported_m": round(reported, 3),
                 "exact_m": round(exact, 3),
                 "abs_diff_m": round(abs(reported - exact), 3),
             })
    except Exception:
        return


def prove_coast_distance(args, result):
    coast = args.get("coast") or []
    points = args.get("points") or []
    if not coast or not points:
        return
    try:
        maxv = max(len(line) for line in coast)
    except Exception:
        return
    if maxv > 2:
        return
    try:
        # Для разреженного синтетического отрезка; не тащим сюда линии через дату.
        for line in coast:
            if len(line) < 2:
                continue
            lons = [float(c[0]) for c in line]
            lats = [float(c[1]) for c in line]
            if max(lons) - min(lons) > 1.0 or max(lats) - min(lats) > 1.0:
                return
        exact = None
        for line in coast:
            for pt in points:
                d = _dist_point_to_polyline_local(pt, line)
                if exact is None or d < exact:
                    exact = d
        if exact is None or result is None:
            return
        reported = float(result)
        emit("COAST.DIST", req=["REQ-0003"],
             detail={
                 "max_vertices": int(maxv),
                 "reported_m": round(reported, 3),
                 "exact_m": round(exact, 3),
                 "abs_diff_m": round(abs(reported - exact), 3),
             })
    except Exception:
        return


def prove_clip_runs(args, result):
    pts = args.get("pts")
    if pts is None:
        return
    try:
        arr = np.asarray(pts, dtype=float)
        if len(arr) != 3:
            return
        limit = float(args.get("limit_m"))
    except Exception:
        return
    intersects = False
    for a, b in zip(arr[:-1], arr[1:]):
        if _seg_distance_origin(a, b) <= limit + 1e-9:
            intersects = True
            break
    empty = len(result or []) == 0
    emit("CLIP.RUNS", req=["REQ-0002"],
         detail={
             "segments": int(len(arr) - 1),
             "empty": bool(empty),
             "intersects": bool(intersects),
         })


def prove_clip_coast(args, result):
    payload = args.get("payload") or {}
    elements = payload.get("elements") or []
    if len(elements) != 1:
        return
    geom = elements[0].get("geometry") or []
    if len(geom) < 2:
        return
    try:
        lat = float(args.get("lat"))
        lon = float(args.get("lon"))
        max_m = float(args.get("max_m", 9000.0))
        line = [(g.get("lon"), g.get("lat")) for g in geom if g.get("lon") is not None]
        if len(line) < 2:
            return
        lons = [float(c[0]) for c in line]
        lats = [float(c[1]) for c in line]
        if max(lons) - min(lons) > 1.0 or max(lats) - min(lats) > 1.0:
            return
        near = _dist_point_to_polyline_local((lon, lat), line)
        kept = len(((result or {}).get("elements") or []))
        emit("CLIP.COAST", req=["REQ-0004"],
             detail={
                 "line_vertices": int(len(line)),
                 "near_m": round(near, 3),
                 "kept_count": int(kept),
                 "dropped_near": bool(near <= max_m and kept == 0),
             })
    except Exception:
        return


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    width = float(result.get("width_m") or 0.0)
    capped = int(result.get("capped_sides") or 0)
    ci = result.get("closure_index")
    reason = result.get("closure_reason")
    conf = result.get("closure_confidence")
    enc = result.get("enclosure")
    double_cap_bad = bool(capped >= 2 and not (reason == "flat_valley" and ci is None))
    cap_conf_bad = bool(capped > 0 and conf != "low")
    width_cap_bad = bool(result.get("width_capped") and width < 3000.0 - 1e-6)
    low_enc_conf_bad = bool(enc is not None and float(enc) < 0.05 and conf != "low")
    closure_pair_bad = bool(ci is not None and conf is None)
    emit("WATER.MOUTH", req=["REQ-0008"],
         detail={
             "width_m": round(width, 3),
             "capped_sides": capped,
             "width_capped": bool(result.get("width_capped")),
             "closure_reason": reason,
             "closure_confidence": conf,
             "enclosure": None if enc is None else float(enc),
             "double_cap_bad": double_cap_bad,
             "cap_conf_bad": cap_conf_bad,
             "width_cap_bad": width_cap_bad,
             "low_enc_conf_bad": low_enc_conf_bad,
             "closure_pair_bad": closure_pair_bad,
         })


def prove_measure_feature(args, result):
    if result is None:
        return
    feature = args.get("feature")
    geom = getattr(result, "geom", None)
    in_m = getattr(result, "in_mountain", None)
    out_m = getattr(result, "out_mountain", None)
    bend = getattr(result, "bend", None)
    loop = getattr(result, "loop", None)
    flow_chosen = getattr(result, "flow_chosen", None)
    mouth = getattr(result, "water_mouth", None)

    area_river_fields_present = bool(
        geom == "area"
        and any(v is not None for v in (in_m, out_m, bend, loop, flow_chosen, mouth))
    )

    length_2km = getattr(result, "length_2km_m", None)
    visible = getattr(result, "visible", None)
    outside_entry_bad = bool(
        geom == "line"
        and visible is not False
        and length_2km is not None
        and float(length_2km) <= 1e-9
        and (in_m is not None or out_m is not None)
    )

    # Труба — свойство линейного русла (hidden_share >= 0.8). У площадных контуров
    # водоёма полей трубы нет по смыслу: это вода, а не труба.
    share = getattr(result, "hidden_share", None)
    hidden_contract_bad = False
    if geom == "line" and share is not None:
        if float(share) >= 0.8:
            hidden_contract_bad = bool(
                getattr(result, "kind", None) != "culvert"
                or getattr(result, "visible", None) is not False
            )
        else:
            hidden_contract_bad = bool(getattr(result, "kind", None) == "culvert")

    loop_contract_bad = False
    bend_kind = getattr(result, "bend_kind", None)
    if loop is not None:
        try:
            ratio = float(loop.get("ratio"))
            turn = float(loop.get("turn_deg"))
            area_k = float(loop.get("area_k"))
            loop_contract_bad = bool(
                ratio < 3.0 - 1e-6
                or turn < 180.0 - 1e-6
                or area_k < 0.05 - 1e-6
                or bend_kind != "loop"
            )
        except Exception:
            loop_contract_bad = True
    elif bend_kind == "loop":
        loop_contract_bad = True

    site_inside_hole_bad = False
    area_hole_mismatch = False
    if geom == "area":
        try:
            site_xy = args.get("site_xy")
            crs = args.get("crs")
            coords = getattr(feature, "coords", None) or []
            holes = getattr(feature, "holes", None) or []
            outer_xy = _xy_rel(coords, crs, site_xy)
            hole_xys = [_xy_rel(h, crs, site_xy) for h in holes]
            if hole_xys and getattr(result, "site_inside", None) is True:
                for h in hole_xys:
                    if len(h) >= 3 and _point_in_ring(0.0, 0.0, h):
                        site_inside_hole_bad = True
                        break
            got_area = getattr(result, "area_m2", None)
            if got_area is not None and len(outer_xy) >= 3:
                expected = max(0.0, _poly_area(outer_xy) - sum(_poly_area(h) for h in hole_xys))
                tol = max(5.0, 0.01 * expected)
                if abs(float(got_area) - expected) > tol:
                    area_hole_mismatch = True
        except Exception:
            pass

    flow_pair_bad = bool(
        flow_chosen is not None and getattr(result, "flow_confidence", None) is None
    )

    # Правило 2 (tidal=yes, без явного направления): flow_rule=2, направление по OSM.
    # I-07b осознанно понижает уверенность до low, когда вход и выход совпали в горе
    # (петля / короткий кусок / касательная), а при «вне круга выборки» направление
    # и уверенность не пишутся вовсе. Проверка обязана учитывать это не как ошибку.
    tidal_rule_bad = False
    try:
        tags = getattr(feature, "tags", {}) or {}
        direction = str(tags.get("direction") or "").lower()
        explicit = direction in {"up", "down", "forward", "backward"} or bool(tags.get("oneway"))
        tidal_tag = str(tags.get("tidal") or "").lower() == "yes"
        if (
            tidal_tag
            and not explicit
            and getattr(result, "tidal", None) is True
            and getattr(result, "kind", None) in {"river", "stream"}
        ):
            rule = getattr(result, "flow_rule", None)
            conf = getattr(result, "flow_confidence", None)
            chosen = getattr(result, "flow_chosen", None)
            reason = getattr(result, "same_mountain_reason", None)
            if rule != 2:
                tidal_rule_bad = True
            elif reason == "вне круга выборки":
                tidal_rule_bad = bool(conf is not None or chosen is not None)
            elif reason:
                tidal_rule_bad = bool(conf != "low" or chosen != "downstream_toward_end")
            else:
                tidal_rule_bad = bool(conf != "medium" or chosen != "downstream_toward_end")
    except Exception:
        pass

    emit("WATER.METRIC",
         req=["REQ-0006", "REQ-0009", "REQ-0010", "REQ-0011", "REQ-0012", "REQ-0017"],
         detail={
             "geom": geom,
             "kind": getattr(result, "kind", None),
             "hidden_share_present": bool(share is not None),
             "area_river_fields_present": area_river_fields_present,
             "outside_entry_bad": outside_entry_bad,
             "hidden_contract_bad": hidden_contract_bad,
             "loop_contract_bad": loop_contract_bad,
             "site_inside_hole_bad": site_inside_hole_bad,
             "area_hole_mismatch": area_hole_mismatch,
             "flow_pair_bad": flow_pair_bad,
             "tidal_rule_bad": tidal_rule_bad,
         })


def prove_loop_confidence(args, result):
    try:
        ratio = float(args.get("ratio"))
        turn = float(args.get("turn_deg"))
        area_k = float(args.get("area_k"))
        worst = min(ratio / 3.0 - 1.0, turn / 180.0 - 1.0, area_k / 0.05 - 1.0)
        expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        actual = result[1] if isinstance(result, (tuple, list)) and len(result) > 1 else None
        emit("LOOP.CONF", req=["REQ-0012"],
             detail={
                 "worst": round(float(worst), 6),
                 "expected": expected,
                 "actual": actual,
                 "conf_mismatch": bool(actual != expected),
             })
    except Exception:
        return


def prove_kind_of(args, result):
    tags = args.get("tags") or {}
    probe = tags.get("_probe") if isinstance(tags, dict) else None
    if not probe:
        return
    emit("WATER.KIND", req=["REQ-0013"],
         detail={"probe": str(probe), "result": str(result)})


def prove_geom_of(args, result):
    tags = args.get("tags") or {}
    probe = tags.get("_probe") if isinstance(tags, dict) else None
    if not probe:
        return
    emit("WATER.GEOM", req=["REQ-0013"],
         detail={"probe": str(probe), "result": str(result)})


def prove_model_facing(args, result):
    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    expected = None
    try:
        seen = [
            s for s in sectors
            if isinstance(((s.get("rings") or [None, None, None])[2] or {}).get("max_rel_elev_m"), (int, float))
        ]
        if seen:
            from geosite import geo as geo_mod

            best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
            idx = geo_mod.MOUNTAINS.index(best["mountain"])
            expected = float(geo_mod.normalize_deg(idx * 15.0 + 180.0))
        actual = result[0] if isinstance(result, (tuple, list)) and len(result) > 0 else None
        if expected is None or actual is None:
            matches = expected is None and actual is None
        else:
            diff = abs(((float(actual) - expected + 180.0) % 360.0) - 180.0)
            matches = bool(diff < 1e-6)
        why = result[1] if isinstance(result, (tuple, list)) and len(result) > 1 else None
        emit("MODEL.FACING", req=["REQ-0014"],
             detail={
                 "expected": expected,
                 "actual": None if actual is None else float(actual),
                 "matches": matches,
                 "why": None if why is None else str(why),
             })
    except Exception:
        return


def prove_truncated(args, result):
    payload = args.get("payload")
    if not isinstance(payload, dict) or "_probe" not in payload:
        return
    emit("TRUNCATED", req=["REQ-0015"],
         detail={"probe": str(payload.get("_probe")), "result": bool(result)})


def prove_merge_payloads(args, result):
    elements = (result or {}).get("elements") or []
    emit("MERGE.PAYLOAD", req=["REQ-0015"],
         detail={
             "unique_count": int(len(elements)),
             "has_remark": bool((result or {}).get("remark")),
         })


def prove_fetch_raw(args, result):
    if not isinstance(result, dict):
        return
    elements = result.get("elements") or []
    marker = False
    for el in elements:
        try:
            if int(el.get("id") or 0) == 770002:
                marker = True
                break
        except Exception:
            continue
    if not marker:
        return
    emit("FETCH.RAW", req=["REQ-0016"],
         detail={
             "marker_scenario": True,
             "has_remark": bool(result.get("remark")),
         })


PROVE = {
    "geosite.water:_query": prove_query,
    "geosite.water:_assemble_relation": prove_assemble,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_coast_distance_m": prove_coast_distance,
    "geosite.water:clip_runs_near": prove_clip_runs,
    "geosite.water:clip_coast": prove_clip_coast,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_kind_of": prove_kind_of,
    "geosite.water:_geom_of": prove_geom_of,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.water:truncated": prove_truncated,
    "geosite.water:merge_payloads": prove_merge_payloads,
    "geosite.water:fetch_raw": prove_fetch_raw,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.dem import DemGrid

LAT = 51.5
LON = -0.1
CRS = 32630


def _crs_str(crs: int) -> str:
    return f"EPSG:{crs}"


def _site_xy(lat: float, lon: float, crs: int) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", _crs_str(crs), always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y], dtype=float)


def _local_to_lonlat(lat: float, lon: float, crs: int,
                     local_points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    sx, sy = _site_xy(lat, lon, crs)
    inv = Transformer.from_crs(_crs_str(crs), "EPSG:4326", always_xy=True)
    out = []
    for x, y in local_points:
        lo, la = inv.transform(sx + x, sy + y)
        out.append((float(lo), float(la)))
    return out


def test_probe_query_kinds_geometry_and_auxiliary():
    water._query(LAT, LON, 8000)

    water._kind_of({"natural": "water", "water": "river", "_probe": "area_river"})
    water._kind_of({"waterway": "river", "_probe": "river"})

    water._geom_of({"natural": "water", "_probe": "natural_water"}, True)
    water._geom_of({"waterway": "river", "_probe": "closed_river"}, True)
    water._geom_of({"waterway": "river", "area": "no", "_probe": "area_no"}, True)

    water.loop_confidence(4.0, 240.0, 0.10)
    water.loop_confidence(3.1, 200.0, 0.055)
    water.loop_confidence(3.5, 220.0, 0.065)

    water.truncated({"remark": "runtime error", "_probe": "remark"})
    water.truncated({"elements": [], "_probe": "clean"})

    water.merge_payloads([
        {
            "elements": [{"type": "way", "id": 1}],
            "remark": "timeout",
        },
        {
            "elements": [{"type": "way", "id": 1}, {"type": "way", "id": 2}],
        },
    ])

    sectors = []
    for name in geo.MOUNTAINS:
        sectors.append({
            "mountain": name,
            "rings": [
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": 120.0 if name == "午" else 5.0},
            ],
        })
    cli._model_facing({"sectors": sectors})

    empty_sectors = []
    for name in geo.MOUNTAINS:
        empty_sectors.append({
            "mountain": name,
            "rings": [
                {"max_rel_elev_m": None},
                {"max_rel_elev_m": None},
                {"max_rel_elev_m": None},
            ],
        })
    cli._model_facing({"sectors": empty_sectors})


def test_probe_sparse_segments_and_coast():
    sxy = _site_xy(LAT, LON, CRS)

    coords_cov = _local_to_lonlat(LAT, LON, CRS, [(-10000.0, 1000.0), (10000.0, 1000.0)])
    water._coverage_m(coords_cov, sxy, CRS, 2000.0)

    pts = np.array([[-15000.0, 0.0], [0.0, 0.0], [15000.0, 0.0]], dtype=float)
    water.clip_runs_near(pts, 12000.0)

    coast_line = _local_to_lonlat(LAT, LON, CRS, [(-12000.0, 500.0), (12000.0, 500.0)])
    payload = {
        "elements": [{
            "type": "way",
            "id": 880001,
            "geometry": [
                {"lon": coast_line[0][0], "lat": coast_line[0][1]},
                {"lon": coast_line[1][0], "lat": coast_line[1][1]},
            ],
        }]
    }
    water.clip_coast(payload, LAT, LON, max_m=9000.0)
    water._coast_distance_m([coast_line], [(LON, LAT)])


def test_probe_relations_area_holes_and_feature_contracts():
    sxy = _site_xy(LAT, LON, CRS)

    members = []
    for i in range(12):
        cx = (i - 5.5) * 120.0
        corners = [
            (cx - 30.0, -30.0),
            (cx + 30.0, -30.0),
            (cx + 30.0, 30.0),
            (cx - 30.0, 30.0),
            (cx - 30.0, -30.0),
        ]
        ll = _local_to_lonlat(LAT, LON, CRS, corners)
        geom = [{"lon": lo, "lat": la} for lo, la in ll]
        members.append({
            "type": "way",
            "ref": 900000 + i,
            "role": "outer",
            "geometry": geom,
        })
    relation = {
        "type": "relation",
        "id": 990001,
        "tags": {"natural": "water"},
        "members": members,
    }
    water._assemble_relation(relation, lat=LAT, lon=LON, radius_m=8000.0)

    outer_local = [
        (-500.0, -500.0),
        (500.0, -500.0),
        (500.0, 500.0),
        (-500.0, 500.0),
        (-500.0, -500.0),
    ]
    hole_local = [
        (-100.0, -100.0),
        (100.0, -100.0),
        (100.0, 100.0),
        (-100.0, 100.0),
        (-100.0, -100.0),
    ]
    outer_ll = _local_to_lonlat(LAT, LON, CRS, outer_local)
    hole_ll = _local_to_lonlat(LAT, LON, CRS, hole_local)
    pond = water.Feature(
        osm_id=880010,
        osm_type="way",
        name="Probe Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=outer_ll,
        closed=True,
        geom="area",
        holes=[hole_ll],
        source="probe",
    )
    water.measure_feature(
        pond, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    outside_ll = _local_to_lonlat(LAT, LON, CRS, [(5000.0, 0.0), (0.0, 5000.0)])
    outside = water.Feature(
        osm_id=880011,
        osm_type="way",
        name="Probe Outside",
        kind="river",
        tags={"waterway": "river"},
        coords=outside_ll,
        closed=False,
        geom="line",
        source="probe",
    )
    water.measure_feature(
        outside, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    line_ll = _local_to_lonlat(LAT, LON, CRS, [(-1000.0, 0.0), (1000.0, 0.0)])

    tidal_feature = water.Feature(
        osm_id=880012,
        osm_type="way",
        name="Probe Tidal River",
        kind="river",
        tags={"waterway": "river", "tidal": "yes"},
        coords=line_ll,
        closed=False,
        geom="line",
        source="probe",
    )
    water.measure_feature(
        tidal_feature, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    hidden = water.Feature(
        osm_id=880013,
        osm_type="way",
        name="Probe Hidden River",
        kind="river",
        tags={"waterway": "river"},
        coords=line_ll,
        closed=False,
        geom="line",
        source="probe",
        hidden_share=0.9,
    )
    water.measure_feature(
        hidden, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    visible = water.Feature(
        osm_id=880014,
        osm_type="way",
        name="Probe Surface River",
        kind="river",
        tags={"waterway": "river"},
        coords=line_ll,
        closed=False,
        geom="line",
        source="probe",
        hidden_share=0.3,
    )
    water.measure_feature(
        visible, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )


def _flat_grid(n: int, res: float) -> DemGrid:
    data = np.zeros((n, n), dtype="float32")
    return DemGrid(
        data,
        Affine(res, 0.0, 0.0, 0.0, -res, n * res),
        f"EPSG:{CRS}",
        float(res),
    )


def test_probe_water_mouth_full_and_grid_edge():
    res = 50.0

    n_big = 161
    center_big = n_big * res / 2.0
    big = _flat_grid(n_big, res)
    water._water_mouth(
        big,
        np.array([0.0, 0.0]),
        np.array([-100.0, 0.0]),
        np.array([center_big, center_big]),
        offset_deg=0.0,
    )

    n_small = 41
    center_small = n_small * res / 2.0
    small = _flat_grid(n_small, res)
    water._water_mouth(
        small,
        np.array([0.0, 0.0]),
        np.array([-100.0, 0.0]),
        np.array([center_small, center_small]),
        offset_deg=0.0,
    )


def test_probe_fetch_raw_keeps_remark(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "osm")
    water.CACHE_DIR.mkdir(parents=True, exist_ok=True)

    base = {
        "version": 0.6,
        "generator": "probe",
        "remark": "runtime error: query timed out",
        "elements": [
            {"type": "way", "id": 770001, "tags": {"waterway": "river"}},
        ],
    }
    cache_path = water._cache_path(LAT, LON, 8000)
    cache_path.write_text(json.dumps(base), encoding="utf-8")

    extra = {
        "type": "relation",
        "id": 770002,
        "tags": {"waterway": "river"},
        "members": [],
    }
    monkeypatch.setattr(
        water,
        "relation_ways",
        lambda *a, **k: [extra],
    )

    water.fetch_raw(LAT, LON, 8000, allow_network=False)
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "_coverage_m относит к кругу 2 км весь отрезок целиком, если его середина внутри круга, и ноль, если середина снаружи; фактическая длина части отрезка внутри круга не вычисляется. На синтетическом отрезке 20 км, проходящем на 1 км от участника, возвращается около 20 км вместо ~3.46 км.",
  "REQ-0002#C1": "clip_runs_near проверяет только вершины ломаной. Ломаная с единственной вершиной внутри окна (start..outside даёт run длиной 1) отбрасывается условием i - start >= 2, а отрезок, пересекающий окно без вершин внутри, не находится вовсе.",
  "REQ-0003#C1": "_coast_distance_m измеряет расстояние только до прореженных вершин линии (line[::...]), а не до её сегментов. Отрезок берега, проходящий в 500 м от участка при вершинах в 12 км, даёт расстояние около 12 км.",
  "REQ-0004#C1": "clip_coast отбирает линии по расстоянию до вершин; если отрезок проходит ближе max_m, но обе вершины дальше max_m, линия отбрасывается.",
  "REQ-0005#C1": "_assemble_relation имеет жёсткий limit=8 и возвращает не больше восьми полигонов отношения. Отношение из 12 замкнутых внешних колец собирается только в 8 частей, что противоречит требованию полной сборки и описанию 88 полигонов Темзы.",
  "REQ-0006#C1": "_measure_waterbody вычисляет site_inside только по внешнему кольцу (_point_in_poly(0, 0, pts)) и не проверяет holes. Участок на острове внутри озера получает site_inside=true, хотя остров — суша.",
  "REQ-0007#C1": "_query и _query_bbox запрашивают landuse=reservoir|basin только у relation, но не у way. Площадные way с landuse=reservoir или landuse=basin в выборку не попадают, хотя _kind_of и _geom_of их поддерживают.",
  "REQ-0008#C3": "При окончании сетки DEM раньше 3 км _water_mouth считает сторону упёршейся в предел (stop_reason=grid_edge => hit_limit), ставит width_capped=true и capped_sides, но ширина остаётся меньшей 3 км. Флаг width_capped означает предел 3 км, а в этом случае суммарная ширина может быть меньше 3000 м.",
  "REQ-0009#C1": "Очистка in_mountain/out_mountain при length_2km_m=0 выполняется только внутри условия in_m == out_m. Если русло вне круга 2 км, но его концы лежат в разных горах, in_mountain и out_mountain остаются заполненными, хотя по I-07b при отсутствии русла в круге они не пишутся.",
  "REQ-0016#C1": "Когда fetch_raw добавляет члены отношений к кешированному ответу, он собирает новый словарь только из version/generator/osm3s/elements и теряет remark исходного ответа. В результате fetch_payload не видит признак обрезанности и не переходит к плиточной выборке."
}
>>>
