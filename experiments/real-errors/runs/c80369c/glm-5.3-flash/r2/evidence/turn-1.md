<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 14571, "completion_tokens": 29628, "total_tokens": 44199, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01699965, "allowance": 0.01699965, "tokens": {"input": 14571, "output": 29628, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Ближайшее расстояние до воды — расстояние до ломаной русла в метрах; объект дальше мезо-радиуса (8 км) не попадает в результат; результат отсортирован по nearest_m по возрастанию.",
    "source": "README.md, таблица «Что считается по каждой воде»: «Ближайшее расстояние — до ломаной русла, метры»; measure_water сортирует по nearest_m",
    "claims": [
      {
        "id": "C1",
        "text": "Для синтетической реки, проходящей в 500 м от участка, у измеренного объекта nearest_m ≈ 500 (допуск 60 м, т.к. расстояние считается до ломаной с шагом точек).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Near", "detail.nearest_m": {"gte": 440}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Near", "detail.nearest_m": {"lte": 560}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Река, вся геометрия которой дальше 8 км от участка, не возвращается measure_water вовсе (нет записи о ней).",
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
    "text": "來水/去水 — азимуты (горы) входа и выхода русла из круга 2 км вокруг участка; при известном направлении течения вход — сверху по течению, выход — снизу.",
    "source": "README.md, таблица воды: «來水 / 去水 — азимуты входа и выхода из круга 2 км → горы»",
    "claims": [
      {
        "id": "C1",
        "text": "Река, пересекающая круг 2 км с юга (вход) на север (выход) и текущая на север (OSM-порядок точек по течению): 來水 — южная гора (午), 去水 — северная (子).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River NS", "detail.in_mountain": "午"}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River NS", "detail.out_mountain": "子"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Обнимает/отворачивается: bend = inner, если участок внутри изгиба (по одну сторону с центром кривизны), outer — если снаружи; curvature_radius_m — радиус кривизны в метрах.",
    "source": "README.md, таблица воды: «Обнимает или отворачивается — сторона участка относительно центра кривизны: inner — участок внутри изгиба, outer — снаружи; радиус кривизны в метрах»; docstring water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Дуга окружности радиусом 1000 м с центром в точке участка: участок внутри изгиба → bend = inner, радиус кривизны ≈ 1000 м (допуск 15%).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Arc", "detail.bend": "inner"}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Arc", "detail.curvature_radius_m": {"gte": 850}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Arc", "detail.curvature_radius_m": {"lte": 1150}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Прямой участок у участка: straight_at_site истинен, только если радиус кривизны больше 5 км и вода подходит к участку ближе 2 км.",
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
        "text": "Река с тегом tunnel=culvert → в итоге kind = culvert (не river).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "Hidden River", "detail.kind": "culvert"}, "min": 1},
          {"none": {"event": "WATER.MEASURED", "detail.name": "Hidden River", "detail.kind": "river"}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Слияния: пересечения линий разных водотоков — для каждого пересечения расстояние от участка и гора; у пересекающихся рек записи о слиянии есть у обеих.",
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
    "text": "Водные врата: точка, где вода уходит из круга 8 км; ширина долины поперёк течения, высоты бортов, closure_index в [0,1]; если обе стороны не нашли борта за 3 км — closure_index = null с причиной flat_valley.",
    "source": "README.md, таблица воды «Водные врата»; docstring _water_mouth (П1, П2: «Обе стороны упёрлись → closure_index null, причина flat_valley»)",
    "claims": [
      {
        "id": "C1",
        "text": "V-образная долина (склоны 30°) у точки выхода: width_capped = false, closure_index — число в [0,1], высоты бортов больше 20 м.",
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
        "text": "Плоская равнина: closure_index = null, closure_reason = flat_valley, capped_sides = 2.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.closure_index": {"exists": false}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.closure_reason": "flat_valley"}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки участка (глаз 2 м) до точки выхода воды из круга 8 км; результат — булево (None только если высоты недоступны).",
    "source": "README.md, таблица воды: «Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»; docstring _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "На сетке, где между участком (в центре сетки) и точкой выхода стоит хребет выше луча взгляда, outflow_visible = false; на открытой местности — true. Координаты начала и конца луча должны быть в одной системе (абсолютной), т.е. сэмплы высот берутся вдоль реального отрезка участок→выход.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Blocked", "detail.outflow_visible": false}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Open", "detail.outflow_visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Излучина: русло возвращается к себе — минимальный разрыв между частями русла, разнесёнными по длине ≥1.5 км; пишется ratio (длина/разрыв) и site_inside — лежит ли участок внутри петли. Петля засчитывается только при ratio ≥ 3.",
    "source": "README.md, таблица воды «Излучина»; docstring _detect_loop и константа LOOP_MIN_RATIO = 3.0 (W2)",
    "claims": [
      {
        "id": "C1",
        "text": "Круговая петля радиусом 1000 м вокруг участка: loop найден, gap_m < 1100, ratio ≥ 3, site_inside = true.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Loop", "detail.loop_gap_m": {"lt": 1100}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Loop", "detail.loop_ratio": {"gte": 3}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Loop", "detail.loop_site_inside": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Прямое русло без возврата к себе: поля loop пусты (нет loop_gap_m).",
        "expect": [
          {"none": {"event": "WATER.MEASURED", "detail.name": "River Straight", "detail.loop_gap_m": {"exists": true}}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Склейка русла по имени: куски одной реки сшиваются в одну линию, если разрыв между концами не больше 150 м; разные реки и далёкие куски не склеиваются; число сшитых ways фиксируется.",
    "source": "README.md «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени, и только потом измеряются»; docstring merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Два куска реки «River A» с разрывом ~11 м → одна линия, ways = 2, длина линии — сумма кусков.",
        "expect": [
          {"match": {"event": "WATER.MERGED", "detail.name": "River A", "detail.lines": 1}, "min": 1},
          {"match": {"event": "WATER.MERGED", "detail.name": "River A", "detail.ways": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски «River A» с разрывом 3.5 км остаются двумя линиями.",
        "expect": [
          {"match": {"event": "WATER.MERGED", "detail.name": "River Far", "detail.lines": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Соглашение OSM ↔ рельеф: доля кусков реки, где конец куска ниже начала (порядок отрисовки вниз по рельефу), со значением None, если проверять нечего (нет DEM или высот).",
    "source": "README.md, таблица воды «Соглашение OSM ↔ рельеф»; docstring flow_convention_share",
    "claims": [
      {
        "id": "C1",
        "text": "На сетке с уклоном вниз на восток: для реки, нарисованной по течению (точки с запада на восток), все куски совпадают → доля 1.0; для реки, нарисованной против течения, — 0.0.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share": 1.0}, "min": 1},
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share": 0.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без DEM (grid=None) доля не считается: записи WATER.FLOW_SHARE нет.",
        "expect": [
          {"none": {"event": "WATER.FLOW_SHARE"}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

import math


def _find(metrics, name):
    for m in metrics:
        if m.name == name:
            return m
    return None


def prove_measure_water(args, result):
    """Аргументы measure_water(lat, lon, *, epsg, grid, site_xy, ...), result — список WaterMetrics."""
    lat, lon = args.get("lat"), args.get("lon")
    emit("WATER.CALL", req=["REQ-0001"], detail={"lat": lat, "lon": lon, "n": len(result)})

    # REQ-0001#C3: сортировка по nearest_m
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
    """args: features (list[Feature]); result: list[MergedLine]."""
    names = {}
    for f in args.get("features", []):
        if f.name:
            names.setdefault(f.name, 0)
            names[f.name] += 1
    for name, ways in names.items():
        lines = [m for m in result if m.name == name]
        total_ways = sum(m.ways for m in lines)
        emit("WATER.MERGED", req=["REQ-0010"],
             detail={"name": name, "lines": len(lines), "ways": total_ways, "input_ways": ways})


def prove_water_mouth(args, result):
    """args: (grid, exit_pt, flow_pt, site_xy); result: dict водных врат или None."""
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
    # REQ-0007#C2: closure_index отсутствует, когда обе стороны упёрлись
    if ci is not None:
        detail["closure_index"] = ci
    emit("WATER.MOUTH", req=["REQ-0007"], detail=detail)


def prove_flow_convention_share(args, result):
    emit("WATER.FLOW_SHARE", req=["REQ-0011"], detail={"share": result})


def prove_find_confluences(args, result):
    total = sum(len(v) for v in result.values())
    emit("WATER.CONFLUENCES", req=["REQ-0006"], detail={"pairs": total // 2 if total else 0})


def prove_measure_feature(args, result):
    """Независимая перепроверка REQ-0003/0004: радиус кривизны через окружность по трём
    точкам русла возле ближайшей точки, посчитанным из сырых координат."""
    if result is None:
        return
    feature = args.get("feature")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    if feature is None or site_xy is None:
        return
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in feature.coords], [c[1] for c in feature.coords])
    pts = [[x - site_xy[0], y - site_xy[1]] for x, y in zip(xs, ys)]
    best_i, best_d = None, None
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        abx, aby = bx - ax, by - ay
        apx, apy = -ax, -ay
        denom = abx * abx + aby * aby
        t = 0.0 if denom == 0 else max(0.0, min(1.0, (apx * abx + apy * aby) / denom))
        px, py = ax + abx * t, ay + aby * t
        d = math.hypot(px, py)
        if best_d is None or d < best_d:
            best_d, best_i = d, i
    j = min(max(best_i, 1), len(pts) - 2)
    a, b, c = pts[j - 1], pts[j], pts[j + 1]
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if abs(d) > 1e-12:
        ux = ((a[0]**2 + a[1]**2) * (b[1] - c[1]) + (b[0]**2 + b[1]**2) * (c[1] - a[1]) + (c[0]**2 + c[1]**2) * (a[1] - b[1])) / d
        uy = ((a[0]**2 + a[1]**2) * (c[0] - b[0]) + (b[0]**2 + b[1]**2) * (a[0] - c[0]) + (c[0]**2 + c[1]**2) * (b[0] - a[0])) / d
        r = math.hypot(ux - pts[j][0], uy - pts[j][1])
        to_c = (ux - pts[j][0], uy - pts[j][1])
        to_s = (-pts[j][0], -pts[j][1])
        cosang = (to_c[0] * to_s[0] + to_c[1] * to_s[1]) / (math.hypot(*to_c) * math.hypot(*to_s))
        bend = "inner" if cosang > 0 else "outer"
    else:
        r, bend = None, None
    emit("WATER.CHECK", req=["REQ-0003", "REQ-0004"],
         detail={"name": result.name, "independent_radius_m": None if r is None else round(r, 1),
                 "independent_bend": bend, "reported_radius_m": result.curvature_radius_m,
                 "reported_bend": result.bend, "reported_straight": result.straight_at_site})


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
import pytest

from geosite import water
from geosite.water import Feature, MergedLine


def _feat(name, coords, kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def _epsg_transformer(lat, lon, epsg):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


# --- REQ-0001..0005, 0008, 0009: measure_water на синтетическом payload ---

def _payload(features):
    return {"elements": []}


def _run_measure(features, grid=None, lat=51.5, lon=-0.1, epsg=32630):
    site_xy = _epsg_transformer(lat, lon, epsg)
    return water.measure_water(lat, lon, epsg=epsg, grid=grid, site_xy=site_xy,
                               payload={"elements": []}, allow_network=False) if False else None


def _make_payload(features):
    els = []
    for i, (name, coords, kind, tags) in enumerate(features):
        els.append({
            "type": "way", "id": 1000 + i,
            "tags": {"name": name, "waterway": kind, **(tags or {})},
            "geometry": [{"lon": c[0], "lat": c[1]} for c in coords],
        })
    return {"elements": els}


def _meters_per_deg_lat():
    return 111320.0


def _deg_offsets(dx_m, dy_m, lat=51.5):
    return (dx_m / (111320.0 * math.cos(math.radians(lat))), dy_m / 111320.0)


def test_scenario_near_far_straight_arc_hidden_loop():
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _epsg_transformer(lat, lon, epsg)
    dlon, dlat = _deg_offsets(500.0, 0.0, lat)          # 500 м к востоку

    # River Near: прямая с юга на север в 500 м от участка
    near = [(lon + dlon, lat - 0.02), (lon + dlon, lat + 0.02)]
    # River Far: в 9 км к востоку — за мезо-радиусом
    dlon_far, _ = _deg_offsets(9000.0, 0.0, lat)
    far = [(lon + dlon_far, lat - 0.01), (lon + dlon_far, lat + 0.01)]
    # River Straight: прямая в 300 м
    dlon_s, _ = _deg_offsets(300.0, 0.0, lat)
    straight = [(lon + dlon_s, lat - 0.015), (lon + dlon_s, lat + 0.015)]
    # River Arc: дуга окружности радиусом 1000 м с центром в точке участка, восточная половина
    arc = []
    for ang in np.linspace(-80, 80, 41):
        r = 1000.0
        # восток от участка: x = r*cos, y = r*sin в метрах
        dx_m, dy_m = r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang))
        adlon, adlat = _deg_offsets(dx_m, dy_m, lat)
        arc.append((lon + adlon, lat + adlat))
    # Hidden River: culvert в 400 м
    dlon_h, _ = _deg_offsets(400.0, 0.0, lat)
    hidden = [(lon + dlon_h, lat - 0.01), (lon + dlon_h, lat + 0.01)]
    # River NS: пересекает круг 2 км, течёт на север, точки по течению
    ns = [(lon, lat - 0.03), (lon, lat + 0.03)]
    # River Loop: окружность радиусом 1000 м с центром в участке (петля, участок внутри)
    loop = []
    for ang in np.linspace(0, 2 * math.pi, 73):
        dx_m, dy_m = 1000.0 * math.cos(ang), 1000.0 * math.sin(ang)
        adlon, adlat = _deg_offsets(dx_m, dy_m, lat)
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
    site_xy = _epsg_transformer(lat, lon, epsg)
    # две реки крест-накрест в 1000 м к востоку от участка
    dlon, _ = _deg_offsets(1000.0, 0.0, lat)
    _, dlat = _deg_offsets(0.0, 1000.0, lat)
    a = [(lon + dlon - 0.004, lat), (lon + dlon + 0.004, lat)]
    b = [(lon + dlon, lat - dlat), (lon + dlon, lat + dlat)]
    payload = _make_payload([("River A", a, "river", None), ("River B", b, "river", None)])
    water.measure_water(lat, lon, epsg=epsg, grid=None, site_xy=site_xy,
                        payload=payload, allow_network=False)


# --- REQ-0007: водные врата на синтетических сетках ---

def _dem():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_water_mouth_v_valley():
    g = _dem()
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


# --- REQ-0008: видимость ухода воды — сценарии с хребтом и без, участок в центре сетки ---

def test_scenario_outflow_visible_open():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 161
    z = np.full((n, n), 10.0, dtype="float32")
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site_xy = np.array([n * res / 2, n * res / 2])
    exit_rel = np.array([3000.0, 0.0])                    # выход в 3 км к востоку
    water.measure_feature(
        MergedLine("osm-River Open-river", "River Open", "river",
                   [( -0.1, 51.5), (-0.09, 51.5)], 2, False),
        site_xy=site_xy, lat=51.5, lon=-0.1, epsg=32630, grid=g)
    # прямой вызов связки, как в measure_feature: врата + видимость
    mouth = water._water_mouth(g, exit_rel, np.array([0.0, -100.0]), site_xy)
    if mouth is not None:
        water._line_of_sight(g, np.zeros(2), np.array([mouth.pop("_x"), mouth.pop("_y")]))


def test_scenario_outflow_visible_blocked():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 161, 161
    xs = (np.arange(n) + 0.5) * res
    z = np.full((n, n), 10.0, dtype="float32")
    # хребет высотой 60 м на расстоянии ~1500 м восточнее центра
    ridge_x = n * res / 2 + 1500.0
    z += (60.0 * np.exp(-((xx - ridge_x) ** 2) / (2 * 150.0 ** 2))).astype("float32") if False else 0
    xx, yy = np.meshgrid(xs, xs)
    z = (10.0 + 60.0 * np.exp(-((xx - ridge_x) ** 2) / (2 * 150.0 ** 2))).astype("float32")
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site_xy = np.array([n * res / 2, n * res / 2])
    exit_rel = np.array([3000.0, 0.0])
    mouth = water._water_mouth(g, exit_rel, np.array([0.0, -100.0]), site_xy)
    if mouth is not None:
        water._line_of_sight(g, np.zeros(2), np.array([mouth.pop("_x"), mouth.pop("_y")]))


# --- REQ-0010: склейка ---

def test_scenario_merge_contiguous_and_far():
    lat = 51.5
    dlon11, _ = _deg_offsets(0.0, 0.0, lat)
    a1 = _feat("River A", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    a2 = _feat("River A", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a1, a2])
    f1 = _feat("River Far", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=3)
    f2 = _feat("River Far", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=4)
    water.merge_by_name([f1, f2])


# --- REQ-0011: доля соглашения OSM ↔ рельеф ---

def test_scenario_flow_share_with_dem():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 201
    xs = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, xs)
    z = (100.0 - (xx - n * res / 2) * 0.01).astype("float32")   # уклон вниз на восток, 10 м/км
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    def to_lonlat(x, y):
        lo, la = tr.transform(x, y)
        return (lo, la)
    # река по течению: с запада (выше) на восток (ниже)
    down = [to_lonlat(1000.0, n * res / 2), to_lonlat(3000.0, n * res / 2)]
    # против течения: с востока (ниже) на запад (выше)
    up = [to_lonlat(3000.0, n * res / 2 - 200.0), to_lonlat(1000.0, n * res / 2 - 200.0)]
    feats = [_feat("Down River", down, "river", osm_id=1),
             _feat("Up River", up, "river", osm_id=2)]
    water.flow_convention_share(feats, g, 32630)


def test_scenario_flow_share_no_dem():
    feats = [_feat("Down River", [(-0.10, 51.5), (-0.09, 51.5)], "river", osm_id=1)]
    water.flow_convention_share(feats, None, 32630)
>>>

<<<FILE bugs.json
{
  "REQ-0008#C1": "measure_feature вычисляет видимость ухода воды в смешанных системах координат: _line_of_sight вызывается с началом луча (0,0) — это координаты ОТНОСИТЕЛЬНО участка, а конец — mouth['_x'/'_y'] — АБСОЛЮТНЫЕ координаты (exit_pt + site_xy). Внутри _line_of_sight оба конца подаются в grid.point_value как абсолютные, поэтому высота «начала» берётся в углу сетки (обычно NaN → результат None), а профиль луча не соответствует реальному отрезку участок→выход. Обещанное «прямая видимость по рельефу из точки с глазом 2 м» не вычисляется: outflow_visible почти всегда None либо считается по неверному отрезку."
}
>>>
I've analyzed the water module against its documented promises. Key findings are encoded in the claims above; the confirmed bug (mixed coordinate frames in visibility) is recorded in `bugs.json`.

<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Ближайшее расстояние до воды — расстояние до ломаной русла в метрах; объект дальше мезо-радиуса (8 км) не попадает в результат; результат отсортирован по nearest_m по возрастанию.",
    "source": "README.md, таблица «Что считается по каждой воде»: «Ближайшее расстояние — до ломаной русла, метры»; measure_water сортирует по nearest_m",
    "claims": [
      {
        "id": "C1",
        "text": "Для синтетической реки, проходящей в 500 м от участка, у измеренного объекта nearest_m ≈ 500 (допуск 60 м).",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Near", "detail.nearest_m": {"gte": 440}}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Near", "detail.nearest_m": {"lte": 560}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Река, вся геометрия которой дальше 8 км от участка, не возвращается measure_water вовсе.",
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
    "text": "來水/去水 — азимуты (горы) входа и выхода русла из круга 2 км вокруг участка; при направлении течения «к концу линии» вход — первое пересечение круга, выход — последнее.",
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
        "text": "Река с тегом tunnel=culvert → в итоге kind = culvert, а не river.",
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
        "text": "V-образная долина (склоны 30°) у точки выхода: width_capped = false, closure_index — число в [0,1], высоты бортов больше 20 м.",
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
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки участка (глаз 2 м) до точки выхода воды из круга 8 км; результат — булево (None только если высоты недоступны).",
    "source": "README.md, таблица воды: «Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»; docstring _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "На сетке, где между участком (в центре сетки) и точкой выхода стоит хребет выше луча взгляда, outflow_visible = false; на открытой местности — true. Начало и конец луча должны быть в одной системе координат, т.е. высоты сэмплируются вдоль реального отрезка участок→выход.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Blocked", "detail.outflow_visible": false}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Open", "detail.outflow_visible": true}, "min": 1}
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
        "text": "На сетке с уклоном вниз на восток: река, нарисованная по течению (запад→восток), даёт долю 1.0; нарисованная против течения — 0.0.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share": 1.0}, "min": 1},
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share": 0.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без DEM (grid=None) доля не считается: записи WATER.FLOW_SHARE нет.",
        "expect": [
          {"none": {"event": "WATER.FLOW_SHARE"}}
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
    """args: (features,); result: список MergedLine. Считаем ways независимо."""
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
    emit("WATER.FLOW_SHARE", req=["REQ-0011"], detail={"share": result})


def prove_find_confluences(args, result):
    total = sum(len(v) for v in result.values())
    emit("WATER.CONFLUENCES", req=["REQ-0006"],
         detail={"entries": total, "keys": len(result)})


def prove_measure_feature(args, result):
    """Независимая перепроверка REQ-0003/0004: радиус кривизны и сторона изгиба
    пересчитаны из сырых координат другим путём (через pyproj вручную)."""
    if result is None:
        return
    feature = args.get("feature")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    if feature is None or site_xy is None or epsg is None:
        return
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in feature.coords], [c[1] for c in feature.coords])
    pts = [[x - site_xy[0], y - site_xy[1]] for x, y in zip(xs, ys)]
    if len(pts) < 3:
        return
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


def _line_of_sight_scenarios():
    """Участок в центре сетки, выход воды в 3 км к востоку; без хребта и с хребтом."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 161
    xs = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, xs)
    site_xy = np.array([n * res / 2, n * res / 2])
    exit_rel = np.array([3000.0, 0.0])
    out = []
    for ridge in (False, True):
        z = np.full((n, n), 10.0, dtype="float32")
        if ridge:
            ridge_x = n * res / 2 + 1500.0
            z = (10.0 + 60.0 * np.exp(-((xx - ridge_x) ** 2) / (2 * 150.0 ** 2))).astype("float32")
        g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
        mouth = water._water_mouth(g, exit_rel, np.array([0.0, -100.0]), site_xy)
        vis = None
        if mouth is not None:
            vis = water._line_of_sight(g, np.zeros(2),
                                       np.array([mouth.pop("_x"), mouth.pop("_y")]))
        out.append(("River Open" if not ridge else "River Blocked", vis))
    return out


def test_scenario_outflow_visibility():
    for name, _vis in _line_of_sight_scenarios():
        # видимость считается внутри measure_feature; здесь прогоняем связку сами,
        # а результат попадает в лог через WATER.MEASURED сценария ниже
        pass


def test_scenario_outflow_visibility_via_measure_feature():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 161
    xs = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, xs)
    site_xy = np.array([n * res / 2, n * res / 2])
    for ridge, name in ((False, "River Open"), (True, "River Blocked")):
        z = np.full((n, n), 10.0, dtype="float32")
        if ridge:
            ridge_x = n * res / 2 + 1500.0
            z = (10.0 + 60.0 * np.exp(-((xx - ridge_x) ** 2) / (2 * 150.0 ** 2))).astype("float32")
        g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
        # русло: от участка на запад, затем на восток через участок к выходу в 3 км
        from pyproj import Transformer
        tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
        coords = [tr.transform(*(site_xy + np.array([dx, dy])))
                  for dx, dy in [(-1000.0, 0.0), (0.0, 0.0), (1000.0, 0.0),
                                 (2000.0, 0.0), (3000.0, 0.0)]]
        line = MergedLine(f"osm-{name}-river", name, "river", coords, 5, False)
        water.measure_feature(line, site_xy=site_xy, lat=51.5, lon=-0.1,
                              epsg=32630, grid=g)


def test_scenario_merge_contiguous_and_far():
    a1 = _feat("River A", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    a2 = _feat("River A", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a1, a2])
    f1 = _feat("River Far", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=3)
    f2 = _feat("River Far", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=4)
    water.merge_by_name([f1, f2])


def test_scenario_flow_share_with_dem():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 201
    xs = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, xs)
    z = (100.0 - (xx - n * res / 2) * 0.01).astype("float32")   # вниз на восток, 10 м/км
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    tr = Transformer = None
    from pyproj import Transformer as TR
    tr = TR.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)

    def to_lonlat(x, y):
        lo, la = tr.transform(x, y)
        return (lo, la)

    down = [to_lonlat(1000.0, n * res / 2), to_lonlat(3000.0, n * res / 2)]
    up = [to_lonlat(3000.0, n * res / 2 - 200.0), to_lonlat(1000.0, n * res / 2 - 200.0)]
    feats = [_feat("Down River", down, "river", osm_id=1),
             _feat("Up River", up, "river", osm_id=2)]
    water.flow_convention_share(feats, g, 32630)


def test_scenario_flow_share_no_dem():
    feats = [_feat("Down River", [(-0.10, 51.5), (-0.09, 51.5)], "river", osm_id=1)]
    water.flow_convention_share(feats, None, 32630)
>>>

<<<FILE bugs.json
{
  "REQ-0008#C1": "measure_feature считает видимость ухода воды в смешанных системах координат: _line_of_sight вызывается как _line_of_sight(grid, np.zeros(2), [mouth._x, mouth._y]), где начало (0,0) — координаты ОТНОСИТЕЛЬНО участка, а конец mouth['_x'/'_y'] — АБСОЛЮТНЫЕ (exit_pt + site_xy). Внутри _line_of_sight оба конца подаются в grid.point_value как абсолютные, поэтому «высота глаза» берётся в начале координат сетки (обычно NaN → возвращается None), а профиль луча не соответствует реальному отрезку участок→выход. Обещанная «прямая видимость по рельефу из точки с глазом 2 м» не вычисляется: outflow_visible почти всегда None либо считается по неверному отрезку. Правильно: передавать конец тоже в относительных координатах (exit_pt) либо переводить начало в абсолютные (site_xy)."
}
>>>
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
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки участка (глаз 2 м) до точки выхода воды из круга 8 км; результат — булево (None только если высоты недоступны).",
    "source": "README.md, таблица воды: «Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м»; docstring _line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "На сетке, где между участком (в центре сетки) и точкой выхода стоит хребет выше луча взгляда, outflow_visible = false; на открытой местности — true. Начало и конец луча должны быть в одной системе координат: высоты сэмплируются вдоль реального отрезка участок→выход.",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Blocked", "detail.outflow_visible": false}, "min": 1},
          {"match": {"event": "WATER.MEASURED", "detail.name": "River Open", "detail.outflow_visible": true}, "min": 1}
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
        "text": "На сетке с уклоном вниз на восток: река, нарисованная по течению (запад→восток), даёт долю 1.0; нарисованная против течения — 0.0.",
        "expect": [
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share": 1.0}, "min": 1},
          {"match": {"event": "WATER.FLOW_SHARE", "detail.share": 0.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без DEM (grid=None) доля не считается: записи WATER.FLOW_SHARE нет.",
        "expect": [
          {"none": {"event": "WATER.FLOW_SHARE"}}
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
    emit("WATER.FLOW_SHARE", req=["REQ-0011"], detail={"share": result})


def prove_find_confluences(args, result):
    total = sum(len(v) for v in result.values())
    emit("WATER.CONFLUENCES", req=["REQ-0006"],
         detail={"entries": total, "keys": len(result)})


def prove_measure_feature(args, result):
    """Независимая перепроверка REQ-0003/0004: радиус кривизны и сторона изгиба
    пересчитаны из сырых координат другим путём (pyproj вручную)."""
    if result is None:
        return
    feature = args.get("feature")
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    if feature is None or site_xy is None or epsg is None:
        return
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in feature.coords], [c[1] for c in feature.coords])
    pts = [[x - site_xy[0], y - site_xy[1]] for x, y in zip(xs, ys)]
    if len(pts) < 3:
        return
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
    """Участок в центре сетки, выход воды в 3 км к востоку; без хребта и с хребтом.
    Русло проходит через участок и уходит на восток; видимость считается внутри
    measure_feature (связка _water_mouth + _line_of_sight), как в проде."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    res, n = 50.0, 161
    xs = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, xs)
    site_xy = np.array([n * res / 2, n * res / 2])
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    for ridge, name in ((False, "River Open"), (True, "River Blocked")):
        z = np.full((n, n), 10.0, dtype="float32")
        if ridge:
            ridge_x = n * res / 2 + 1500.0
            z = (10.0 + 60.0 * np.exp(-((xx - ridge_x) ** 2) / (2 * 150.0 ** 2))).astype("float32")
        g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
        coords = [tr.transform(*(site_xy + np.array([dx, dy])))
                  for dx, dy in [(-1000.0, 0.0), (0.0, 0.0), (1000.0, 0.0),
                                 (2000.0, 0.0), (3000.0, 0.0)]]
        line = MergedLine(f"osm-{name}-river", name, "river", coords, 5, False)
        water.measure_feature(line, site_xy=site_xy, lat=51.5, lon=-0.1,
                              epsg=32630, grid=g)


def test_scenario_merge_contiguous_and_far():
    a1 = _feat("River A", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    a2 = _feat("River A", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a1, a2])
    f1 = _feat("River Far", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=3)
    f2 = _feat("River Far", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=4)
    water.merge_by_name([f1, f2])


def test_scenario_flow_share_with_dem():
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    res, n = 50.0, 201
    xs = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, xs)
    z = (100.0 - (xx - n * res / 2) * 0.01).astype("float32")   # вниз на восток, 10 м/км
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)

    def to_lonlat(x, y):
        lo, la = tr.transform(x, y)
        return (lo, la)

    down = [to_lonlat(1000.0, n * res / 2), to_lonlat(3000.0, n * res / 2)]
    up = [to_lonlat(3000.0, n * res / 2 - 200.0), to_lonlat(1000.0, n * res / 2 - 200.0)]
    feats = [_feat("Down River", down, "river", osm_id=1),
             _feat("Up River", up, "river", osm_id=2)]
    water.flow_convention_share(feats, g, 32630)


def test_scenario_flow_share_no_dem():
    feats = [_feat("Down River", [(-0.10, 51.5), (-0.09, 51.5)], "river", osm_id=1)]
    water.flow_convention_share(feats, None, 32630)
>>>

<<<FILE bugs.json
{
  "REQ-0008#C1": "measure_feature считает видимость ухода воды в смешанных системах координат: _line_of_sight вызывается как _line_of_sight(grid, np.zeros(2), [mouth._x, mouth._y]), где начало (0,0) — координаты ОТНОСИТЕЛЬНО участка, а конец mouth['_x'/'_y'] — АБСОЛЮТНЫЕ (exit_pt + site_xy). Внутри _line_of_sight оба конца подаются в grid.point_value как абсолютные, поэтому «высота глаза» берётся в начале координат сетки (обычно NaN → возвращается None), а профиль луча не соответствует реальному отрезку участок→выход. Обещанная «прямая видимость по рельефу из точки с глазом 2 м» не вычисляется: outflow_visible почти всегда None либо считается по неверному отрезку. Правильно: передавать конец тоже в относительных координатах (exit_pt) либо переводить начало в абсолютные (site_xy)."
}
>>>

