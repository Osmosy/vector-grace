<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 48660, "completion_tokens": 13658, "total_tokens": 62318, "prompt_tokens_details": {"cached_tokens": 40320}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0092896, "allowance": 0.0092896, "tokens": {"input": 8340, "output": 13658, "reasoning": 4096, "cache_read": 40320, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Ближайшее расстояние до воды — расстояние до ломаной русла в метрах; объект дальше мезо-радиуса (8 км) не попадает в результат; результаты отсортированы по nearest_m по возрастанию.",
    "source": "README.md, таблица «Что считается по каждой воде»: «Ближайшее расстояние — до ломаной русла, метры»; measure_water сортирует по nearest_m",
    "claims": [
      {
        "id": "C1",
        "text": "Для синтетической реки в 500 м от участка nearest_m ≈ 500 (допуск 60 м).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Near", "detail.nearest_m": {"gte": 440}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Near", "detail.nearest_m": {"lte": 560}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Река, вся геометрия которой дальше 8 км от участка, в результат не попадает.",
        "expect": [
          {"none": {"event": "WATER.MEASURED", "detail.name": "River Far"}}
        ]
      },
      {
        "id": "C3",
        "text": "Записи WATER.MEASURED одного вызова measure_water идут по возрастанию nearest_m.",
        "expect": [
          {"match": {"event": "WATER.SORTED_OK", "detail.sorted": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "來水/去水 — азимуты (горы) входа и выхода русла из круга 2 км вокруг участка; при течении «к концу линии» вход — первое пересечение круга, выход — последнее.",
    "source": "README.md, таблица воды: «來水 / 去水 — азимуты входа и выхода из круга 2 км → горы»",
    "claims": [
      {
        "id": "C1",
        "text": "Река, пересекающая круг 2 км с юга на север и текущая на север (OSM-порядок точек по течению): 來水 — южная гора (午), 去水 — северная (子).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River NS", "detail.in_mountain": "午"}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River NS", "detail.out_mountain": "子"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Обнимает/отворачивается: bend = inner, если участок внутри изгиба (по ту же сторону от русла, что центр кривизны), outer — если снаружи; curvature_radius_m — радиус кривизны в метрах.",
    "source": "README.md, таблица воды: «Обнимает или отворачивается — сторона участка относительно центра кривизны: inner — участок внутри изгиба, outer — снаружи; радиус кривизны в метрах»; docstring water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Дуга окружности радиусом 1000 м с центром в точке участка: bend = inner, радиус кривизны ≈ 1000 м (допуск 15%).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Arc", "detail.bend": "inner"}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Arc", "detail.curvature_radius_m": {"gte": 850}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Arc", "detail.curvature_radius_m": {"lte": 1150}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Прямой участок у участка: straight_at_site истинен, только если радиус кривизны больше 5 км и вода подходит ближе 2 км.",
    "source": "README.md, таблица воды: «Прямой участок у участка — радиус кривизны больше 5 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Практически прямая река в 300 м от участка → straight_at_site = true.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Straight", "detail.straight_at_site": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Крутая дуга радиусом 1000 м вплотную к участку → straight_at_site = false.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Arc", "detail.straight_at_site": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Скрытая вода: теги culvert / covered / underground дают kind = culvert.",
    "source": "README.md, таблица воды: «Скрытая вода — culvert, covered, underground → kind: culvert»; docstring is_hidden",
    "claims": [
      {
        "id": "C1",
        "text": "Река с тегом tunnel=culvert → kind = culvert, а не river.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "Hidden River", "detail.kind": "culvert"}, "min": 1},
          {"none": {"event": "WATER.MEASURED", "detail.name": "Hidden River", "detail.kind": "river"}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Слияния: пересечения линий разных водотоков — для каждого пересечения расстояние от участка и гора; записи о слиянии появляются у обеих пересекающихся рек.",
    "source": "README.md, таблица воды: «Слияния — пересечения разных водотоков: расстояние и гора»; docstring find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Две реки, пересекающиеся в 1000 м от участка, получают confluences с dist_m ≈ 1000 у обеих (допуск 100 м).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River A", "detail.confluence_dist_m": {"gte": 900}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River A", "detail.confluence_dist_m": {"lte": 1100}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River B", "detail.confluence_dist_m": {"gte": 900}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River B", "detail.confluence_dist_m": {"lte": 1100}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Водные врата: точка, где вода уходит из круга 8 км; ширина долины поперёк течения, высоты бортов, closure_index в [0,1]; если обе стороны не нашли борта за 3 км — closure_index отсутствует с причиной flat_valley.",
    "source": "README.md, таблица воды «Водные врата»; docstring _water_mouth (П1, П2: «Обе стороны упёрлись → closure_index null, причина flat_valley»)",
    "claims": [
      {
        "id": "C1",
        "text": "V-образная долина (склоны 30°): width_capped = false, closure_index — число в [0,1], высоты бортов больше 20 м.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.width_capped": false}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": {"gte": 0}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": {"lte": 1}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.left_hill_m": {"gt": 20}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.right_hill_m": {"gt": 20}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Плоская равнина: closure_index отсутствует, closure_reason = flat_valley, capped_sides = 2.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": {"exists": false}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.closure_reason": "flat_valley"}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Видимость ухода воды: прямая видимость по рельефу из ТОЧКИ УЧАСТКА (глаз 2 м) до точки выхода воды из круга 8 км; результат — булево (None только если высоты недоступны).",
    "source": "README.md, таблица воды: «Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»; docstring _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "Русло проходит через участок и уходит на восток за круг 8 км; на пути между участком и точкой выхода стоит локальный хребет (узкая гора высотой 60 м в 1.5 км восточнее участка), который перекрывает луч взгляда из участка: outflow_visible = false.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Blocked", "detail.outflow_visible": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Тот же сценарий без хребта (открытая равнина): outflow_visible = true.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Open", "detail.outflow_visible": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Независимая перепроверка (в провёре, другим путём: луч строго из участка в абсолютных координатах к точке выхода): для River Blocked луч из участка перекрыт (independent_visible = false), для River Open — нет (true).",
        "expect": [
          {"match": {"event": "WATER.VIS_CHECK", "detail.name": "River Blocked", "detail.independent_visible": false}, "min": 1},
          {"match": {"event": "WATER.VIS_CHECK", "detail.name": "River Open", "detail.independent_visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Излучина: русло возвращается к себе — минимальный разрыв между частями русла, разнесёнными по длине ≥1.5 км; пишутся gap_m, ratio (длина/разрыв), site_inside (лежит ли участок внутри петли); петля засчитывается только при ratio ≥ 3.",
    "source": "README.md, таблица воды «Излучина»; docstring _detect_loop; константа LOOP_MIN_RATIO = 3.0 (W2)",
    "claims": [
      {
        "id": "C1",
        "text": "Замкнутая петля радиусом 1000 м с центром в участке: loop найден, gap_m < 1100, ratio ≥ 3, site_inside = true.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Loop", "detail.loop_gap_m": {"lt": 1100}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Loop", "detail.loop_ratio": {"gte": 3}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Loop", "detail.loop_site_inside": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямое русло без возврата к себе: полей loop нет.",
        "expect": [
          {"none": {"event": "WATER.MEASURED", "detail.name": "River Straight", "detail.loop_gap_m": {"exists": true}}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Склейка русла по имени: куски одной реки сшиваются в одну линию, если разрыв между ближайшими концами не больше 150 м; разные реки и далёкие куски не склеиваются; число сшитых ways фиксируется.",
    "source": "README.md «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени, и только потом измеряются»; docstring merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два куска реки «River A» с разрывом ~11 м → одна линия, ways = 2.",
        "expect": [
          {"match": {"event": "WATER.MERGED", "detail.name": "River A", "detail.lines": 1}, "min": 1},
          {"match": {"event": "WATER.MERGED", "detail.name": "River A", "detail.ways": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски «River Far» с разрывом ~3.5 км остаются двумя линиями.",
        "expect": [
          {"match": {"event": "WATER.MERGED", "detail.name": "River Far", "detail.lines": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Соглашение OSM ↔ рельеф: доля кусков реки, где конец куска ниже начала хотя бы на 1 м (порядок отрисовки вниз по рельефу); None, если проверять нечего (нет DEM или высот).",
    "source": "README.md, таблица воды «Соглашение OSM ↔ рельеф»; docstring flow_convention_share",
    "claims": [
      {
        "id": "C1",
        "text": "На сетке с уклоном вниз на восток: вызов только с рекой, нарисованной по течению (запад→восток), даёт долю 1.0; отдельный вызов только с рекой, нарисованной против течения, — 0.0.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share": 1.0}, "min": 1},
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share": 0.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без DEM (grid=None) доля не вычисляется: функция возвращает None — в логе есть запись вызова без DEM, и в ней значения share нет.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.has_grid": false, "detail.share": {"exists": false}}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

import math


def prove_measure_water(args, result):
    """args: (lat, lon) + kwargs measure_water; result: список WaterMetrics."""
    emit("WATER.CALL", req=["REQ-0001"],
         detail={"lat": args.get("lat"), "lon": args.get("lon"), "n": len(result)})

    nearest = [m.nearest_m for m in result]
    emit("WATER.SORTED_OK", req=["REQ-0001"],
         detail={"sorted": all(a <= b for a, b in zip(nearest, nearest[1:]))})

    for m in result:
        detail = {
            "name": m.name, "kind": m.kind, "nearest_m": m.nearest_m,
            "in_mountain": m.in_mountain, "out_mountain": m.out_mountain,
            "bend": m.bend, "curvature_radius_m": m.curvature_radius_m,
            "straight_at_site": m.straight_at_site,
            "outflow_visible": m.outflow_visible,
        }
        if m.loop is not None:
            detail["loop_gap_m"] = m.loop.get("gap_m")
            detail["loop_ratio"] = m.loop.get("ratio")
            detail["loop_site_inside"] = m.loop.get("site_inside")
        if m.confluences:
            detail["confluence_dist_m"] = m.confluences[0].get("dist_m")
        emit("WATER.MEASURED", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
                                    "REQ-0005", "REQ-0006", "REQ-0008", "REQ-0009"],
             detail=detail)


def prove_merge_by_name(args, result):
    """args: (features,); result: список MergedLine. Число ways считаем независимо."""
    by_name = {}
    for f in args["features"]:
        if f.name:
            by_name.setdefault(f.name, []).append(f)
    for name, feats in by_name.items():
        lines = [m for m in result if m.name == name]
        emit("WATER.MERGED", req=["REQ-0010"],
             detail={"name": name, "lines": len(lines), "ways": len(feats),
                     "covered_ways": sum(m.ways for m in lines)})


def prove_water_mouth(args, result):
    """args: (grid, exit_pt, flow_pt, site_xy); result: dict или None."""
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0007"], detail={"present": False})
        return
    detail = {
        "present": True,
        "width_m": result.get("width_m"),
        "left_hill_m": result.get("left_hill_m"),
        "right_hill_m": result.get("right_hill_m"),
        "width_capped": result.get("width_capped"),
        "capped_sides": result.get("capped_sides"),
        "closure_reason": result.get("closure_reason"),
    }
    ci = result.get("closure_index")
    if ci is not None:                      # REQ-0007#C2: отсутствие поля = null
        detail["closure_index"] = ci
    emit("WATER.MOUTH", req=["REQ-0007"], detail=detail)


def prove_flow_convention_share(args, result):
    """args: (features, grid, epsg); result: float | None."""
    detail = {"has_grid": args.get("grid") is not None}
    if result is not None:                  # REQ-0011#C2: None = значения нет
        detail["share"] = result
    emit("WATER.FLOW_SHARE", req=["REQ-0011"], detail=detail)


def prove_find_confluences(args, result):
    total = sum(len(v) for v in result.values())
    emit("WATER.CONFLUENCES", req=["REQ-0006"],
         detail={"entries": total, "keys": len(result)})


def _independent_los(grid, start_abs, end_abs, eye_m=2.0, step_m=50.0):
    """Независимая проверка видимости: луч строго из участка (абсолютные координаты)
    в точку выхода, глаз 2 м, глазок цели 0.5 м, порог 1 м — как обещано в README."""
    dx, dy = end_abs[0] - start_abs[0], end_abs[1] - start_abs[1]
    length = math.hypot(dx, dy)
    if length < 1.0:
        return True
    z0 = grid.point_value(start_abs[0], start_abs[1])
    z1 = grid.point_value(end_abs[0], end_abs[1])
    if math.isnan(z0) or math.isnan(z1):
        return None
    h0, h1 = z0 + eye_m, z1 + 0.5
    n = max(2, int(length / step_m))
    for k in range(1, n):
        t = k / n
        z = grid.point_value(start_abs[0] + dx * t, start_abs[1] + dy * t)
        if math.isnan(z):
            continue
        if z > h0 + (h1 - h0) * t + 1.0:
            return False
    return True


def prove_measure_feature(args, result):
    """Независимые перепроверки: (1) радиус кривизны и сторона изгиба из сырых
    координат; (2) видимость ухода воды лучом строго из участка."""
    if result is None:
        return
    feature = args.get("feature")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    grid = args.get("grid")
    if feature is None or site_xy is None or epsg is None:
        return
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in feature.coords], [c[1] for c in feature.coords])
    pts = [[x - site_xy[0], y - site_xy[1]] for x, y in zip(xs, ys)]

    # --- REQ-0003/0004: радиус кривизны и bend ---
    if len(pts) >= 3:
        best_i, best_d = 1, None
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            abx, aby = bx - ax, by - ay
            denom = abx * abx + aby * aby
            t = 0.0 if denom == 0 else max(0.0, min(1.0, (-ax * abx - ay * aby) / denom))
            d = math.hypot(ax + abx * t, ay + aby * t)
            if best_d is None or d < best_d:
                best_d, best_i = d, i
        j = min(max(best_i, 1), len(pts) - 2)
        a, b, c = pts[j - 1], pts[j], pts[j + 1]
        d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
        if abs(d) > 1e-12:
            ux = ((a[0]**2 + a[1]**2) * (b[1] - c[1]) + (b[0]**2 + b[1]**2) * (c[1] - a[1])
                  + (c[0]**2 + c[1]**2) * (a[1] - b[1])) / d
            uy = ((a[0]**2 + a[1]**2) * (c[0] - b[0]) + (b[0]**2 + b[1]**2) * (a[0] - c[0])
                  + (c[0]**2 + c[1]**2) * (b[0] - a[0])) / d
            r = math.hypot(ux - pts[j][0], uy - pts[j][1])
            to_c = (ux - pts[j][0], uy - pts[j][1])
            to_s = (-pts[j][0], -pts[j][1])
            cosang = (to_c[0] * to_s[0] + to_c[1] * to_s[1]) / (math.hypot(*to_c) * math.hypot(*to_s))
            bend = "inner" if cosang > 0 else "outer"
        else:
            r, bend = None, None
        emit("WATER.CHECK", req=["REQ-0003", "REQ-0004"],
             detail={"name": result.name,
                     "independent_radius_m": None if r is None else round(r, 1),
                     "independent_bend": bend,
                     "reported_radius_m": result.curvature_radius_m,
                     "reported_bend": result.bend,
                     "reported_straight": result.straight_at_site})

    # --- REQ-0008: видимость ухода воды, луч строго из участка ---
    if grid is not None and len(pts) >= 2:
        # точка выхода: последнее пересечение русла с окружностью 8 км
        # (направление течения — к концу линии, как в OSM-соглашении)
        R = 8000.0
        exit_rel = None
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            da, db = math.hypot(ax, ay), math.hypot(bx, by)
            if (da - R) * (db - R) > 0:
                continue
            lo, hi = 0.0, 1.0
            for _ in range(40):
                mid = (lo + hi) / 2
                m = (ax + (bx - ax) * mid, ay + (by - ay) * mid)
                if (math.hypot(*m) - R) * (da - R) > 0:
                    lo = mid
                else:
                    hi = mid
            exit_rel = (ax + (bx - ax) * (lo + hi) / 2, ay + (by - ay) * (lo + hi) / 2)
        if exit_rel is not None:
            exit_abs = (exit_rel[0] + site_xy[0], exit_rel[1] + site_xy[1])
            indep = _independent_los(grid, (site_xy[0], site_xy[1]), exit_abs)
            emit("WATER.VIS_CHECK", req=["REQ-0008"],
                 detail={"name": result.name, "independent_visible": indep,
                         "reported": result.outflow_visible,
                         "start": "site_absolute",
                         "exit_abs": [round(exit_abs[0], 1), round(exit_abs[1], 1)]})


PROVE = {
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы geosite.water на синтетических данных; только вызовы, без assert."""
import math

import numpy as np

from geosite import water
from geosite.water import Feature, MergedLine


def _feat(name, coords, kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def _site_xy(lat, lon, epsg):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def _deg(dx_m, dy_m, lat=51.5):
    return (dx_m / (111320.0 * math.cos(math.radians(lat))), dy_m / 111320.0)


def _make_payload(features):
    els = []
    for i, (name, coords, kind, tags) in enumerate(features):
        els.append({
            "type": "way", "id": 1000 + i,
            "tags": {"name": name, "waterway": kind, **(tags or {})},
            "geometry": [{"lon": c[0], "lat": c[1]} for c in coords],
        })
    return {"elements": els}


def test_scenario_near_far_straight_arc_hidden_ns_loop():
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _site_xy(lat, lon, epsg)

    dlon, _ = _deg(500.0, 0.0, lat)
    near = [(lon + dlon, lat - 0.02), (lon + dlon, lat + 0.02)]

    dlon_far, _ = _deg(9000.0, 0.0, lat)
    far = [(lon + dlon_far, lat - 0.01), (lon + dlon_far, lat + 0.01)]

    dlon_s, _ = _deg(300.0, 0.0, lat)
    straight = [(lon + dlon_s, lat - 0.015), (lon + dlon_s, lat + 0.015)]

    arc = []
    for ang in np.linspace(-80.0, 80.0, 41):
        dx_m, dy_m = 1000.0 * math.cos(math.radians(ang)), 1000.0 * math.sin(math.radians(ang))
        adlon, adlat = _deg(dx_m, dy_m, lat)
        arc.append((lon + adlon, lat + adlat))

    dlon_h, _ = _deg(400.0, 0.0, lat)
    hidden = [(lon + dlon_h, lat - 0.01), (lon + dlon_h, lat + 0.01)]

    ns = [(lon, lat - 0.03), (lon, lat + 0.03)]

    loop = []
    for ang in np.linspace(0.0, 2 * math.pi, 73):
        adlon, adlat = _deg(1000.0 * math.cos(ang), 1000.0 * math.sin(ang), lat)
        loop.append((lon + adlon, lat + adlat))
    loop.append(loop[0])

    payload = _make_payload([
        ("River Near", near, "river", None),
        ("River Far", far, "river", None),
        ("River Straight", straight, "river", None),
        ("River Arc", arc, "river", None),
        ("Hidden River", hidden, "river", {"tunnel": "culvert"}),
        ("River NS", ns, "river", None),
        ("River Loop", loop, "river", None),
    ])
    water.measure_water(lat, lon, epsg=epsg, grid=None, site_xy=site_xy,
                        payload=payload, allow_network=False)


def test_scenario_confluences():
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _site_xy(lat, lon, epsg)
    dlon, _ = _deg(1000.0, 0.0, lat)
    _, dlat = _deg(0.0, 1000.0, lat)
    a = [(lon + dlon - 0.004, lat), (lon + dlon + 0.004, lat)]
    b = [(lon + dlon, lat - dlat), (lon + dlon, lat + dlat)]
    payload = _make_payload([("River A", a, "river", None), ("River B", b, "river", None)])
    water.measure_water(lat, lon, epsg=epsg, grid=None, site_xy=site_xy,
                        payload=payload, allow_network=False)


def _valley_dem():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_water_mouth_v_valley():
    g = _valley_dem()
    center = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_water_mouth_flat():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_outflow_visibility():
    """REQ-0008: участок в центре сетки, русло проходит через участок с запада на
    восток и уходит за круг 8 км (точка выхода воды существует). Вариант «Blocked»:
    узкая гора (гауссов холм 60 м, σ=150 м) в 1.5 км ВОСТОЧНЕЕ УЧАСТКА на линии
    участок→выход — она перекрывает луч взгляда ИЗ УЧАСТКА, но не луч из угла сетки.
    Вариант «Open»: та же геометрия без холма."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    res = 50.0
    n = 361                       # 18050 м, центр сетки = участок, запас за круг 8 км
    xs = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, xs)
    site_xy = np.array([n * res / 2, n * res / 2])
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    # русло вдоль оси X через участок: от -9 км до +9 км относительно участка
    rel = [(dx, 0.0) for dx in range(-9000, 9001, 250)]
    coords = [tr.transform(*(site_xy + np.array([dx, dy]))) for dx, dy in rel]
    for ridge, name in ((True, "River Blocked"), (False, "River Open")):
        z = np.full((n, n), 10.0, dtype="float32")
        if ridge:
            # холм в 1.5 км восточнее участка, точно на линии участок→выход;
            # узкий по обеим осям, чтобы диагональный луч из угла сетки его не задевал
            hx = site_xy[0] + 1500.0
            hy = site_xy[1]
            z = (10.0 + 60.0 * np.exp(-(((xx - hx) ** 2) + ((yy - hy) ** 2)) / (2 * 150.0 ** 2))).astype("float32")
        g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
        line = MergedLine(f"osm-{name}-river", name, "river", coords, len(rel), False)
        water.measure_feature(line, site_xy=site_xy, lat=51.5, lon=-0.1,
                              epsg=32630, grid=g)


def test_scenario_merge_contiguous_and_far():
    a1 = _feat("River A", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    a2 = _feat("River A", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a1, a2])
    f1 = _feat("River Far", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=3)
    f2 = _feat("River Far", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=4)
    water.merge_by_name([f1, f2])


def _slope_dem():
    """Сетка с уклоном вниз на восток, 10 м/км."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 201
    xs = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, xs)
    z = (100.0 - (xx - n * res / 2) * 0.01).astype("float32")
    return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_flow_share_with_dem_downstream():
    """Только река, нарисованная по течению (запад→восток): все куски совпали → 1.0."""
    from pyproj import Transformer
    g = _slope_dem()
    n = g.data.shape[0]
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    down = [tr.transform(1000.0, n * 25.0), tr.transform(3000.0, n * 25.0)]
    feats = [_feat("Down River", down, "river", osm_id=1)]
    water.flow_convention_share(feats, g, 32630)


def test_scenario_flow_share_with_dem_upstream():
    """Только река, нарисованная против течения (восток→запад): ни один кусок не совпал → 0.0."""
    from pyproj import Transformer
    g = _slope_dem()
    n = g.data.shape[0]
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    up = [tr.transform(3000.0, n * 25.0 - 200.0), tr.transform(1000.0, n * 25.0 - 200.0)]
    feats = [_feat("Up River", up, "river", osm_id=2)]
    water.flow_convention_share(feats, g, 32630)


def test_scenario_flow_share_no_dem():
    feats = [_feat("Down River", [(-0.10, 51.5), (-0.09, 51.5)], "river", osm_id=1)]
    water.flow_convention_share(feats, None, 32630)
>>>

<<<FILE bugs.json
{
  "REQ-0008#C1": "measure_feature считает видимость ухода воды в смешанных системах координат: _line_of_sight вызывается как _line_of_sight(grid, np.zeros(2), [mouth['_x'], mouth['_y']]), где начало (0,0) — координаты ОТНОСИТЕЛЬНО участка, а конец mouth['_x'/'_y'] — АБСОЛЮТНЫЕ (exit_pt + site_xy, см. _water_mouth: x_abs, y_abs = exit_pt + site_xy). Внутри _line_of_sight оба конца подаются в grid.point_value как абсолютные, поэтому «глаз наблюдателя» (z0 + 2 м) берётся в углу сетки, а не в точке участка, и профиль луча строится не вдоль обещанного отрезка участок→выход, а вдоль отрезка угол-сетки→выход. Сценарий REQ-0008 это ловит: узкий холм (σ=150 м) поставлен в 1.5 км восточнее участка точно на линии участок→выход — он перекрывает луч из участка (независимая проверка WATER.VIS_CHECK даёт independent_visible=false), но диагональный луч из угла сетки его не задевает, поэтому код возвращает outflow_visible=true вместо false. Правильно: передавать оба конца в одной системе — например, _line_of_sight(grid, site_xy, [mouth['_x'], mouth['_y']]) или _line_of_sight(grid, np.zeros(2), exit_pt)."
}
>>>
