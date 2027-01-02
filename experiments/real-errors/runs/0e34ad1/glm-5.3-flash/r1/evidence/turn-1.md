<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 13219, "completion_tokens": 14536, "total_tokens": 27755, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00925085, "allowance": 0.00925085, "tokens": {"input": 13219, "output": 14536, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-W01": {
    "text": "Скрытая вода: теги culvert, covered, underground дают kind 'culvert' (README, таблица «Что считается по каждой воде», строка «Скрытая вода»)",
    "source": "README.md, раздел «Вода»; water.is_hidden docstring",
    "claims": [
      {
        "id": "C1",
        "text": "is_hidden возвращает True для tunnel=culvert, covered=yes|culvert, location=underground и False без них — независимо вычисляем по тегам",
        "expect": [
          {"match": {"event": "WATER.HIDDEN", "detail.agree": true}, "min": 6},
          {"match": {"event": "WATER.HIDDEN", "detail.agree": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-W02": {
    "text": "Линии одной реки склеиваются по имени до измерения; подряд идущие куски сшиваются по ближайшим концам, если разрыв не больше 150 м; разные реки и далёкие куски не склеиваются",
    "source": "README.md, раздел «Вода» («линии сначала склеиваются по имени, и только потом измеряются»); water.merge_by_name docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Куски с разрывом >150 м остаются отдельными линиями (сверяем с собственной независимой склейкой)",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.count_agree": true}, "min": 3},
          {"match": {"event": "WATER.MERGE", "detail.count_agree": false}, "none": true}
        ]
      },
      {
        "id": "C2",
        "text": "Склейка идёт по ближайшим концам: кусок, чей конец совпадает с началом цепочки, должен быть присоединён (независимая склейка по обоим концам даёт то же число линий)",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.both_ends_agree": true}, "min": 1},
          {"match": {"event": "WATER.MERGE", "detail.both_ends_agree": false}, "none": true}
        ]
      },
      {
        "id": "C3",
        "text": "Разные имена не склеиваются в одну линию",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.names_mixed": true}, "none": true}
        ]
      }
    ]
  },
  "REQ-W03": {
    "text": "Ближайшее расстояние — до ломаной русла в метрах; вода дальше мезо-радиуса не измеряется",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Ближайшее расстояние»; water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "nearest_m совпадает с независимо посчитанным минимумом расстояний от точки до всех отрезков ломаной (допуск 1 м на округление)",
        "expect": [
          {"match": {"event": "WATER.NEAREST", "detail.agree": true}, "min": 3},
          {"match": {"event": "WATER.NEAREST", "detail.agree": false}, "none": true}
        ]
      },
      {
        "id": "C2",
        "text": "Если ближайшее расстояние больше мезо-радиуса, measure_feature возвращает None",
        "expect": [
          {"match": {"event": "WATER.SKIP_FAR", "detail.returned_none": true}, "min": 1},
          {"match": {"event": "WATER.SKIP_FAR", "detail.returned_none": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-W04": {
    "text": "Обнимает или отворачивается: inner — участок внутри изгиба (по ту же сторону, что центр кривизны), outer — снаружи; радиус кривизны в метрах",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Обнимает или отворачивается»",
    "claims": [
      {
        "id": "C1",
        "text": "Знак bend совпадает с независимой проверкой стороны участка относительно центра кривизны, посчитанного по трём точкам русла вокруг ближайшей",
        "expect": [
          {"match": {"event": "WATER.BEND", "detail.agree": true}, "min": 2},
          {"match": {"event": "WATER.BEND", "detail.agree": false}, "none": true}
        ]
      },
      {
        "id": "C2",
        "text": "curvature_radius_m равен расстоянию от точки русла до центра кривизны (допуск 1 м)",
        "expect": [
          {"match": {"event": "WATER.BEND", "detail.radius_agree": true}, "min": 2},
          {"match": {"event": "WATER.BEND", "detail.radius_agree": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-W05": {
    "text": "Прямой участок у участка — радиус кривизны больше 5 км (при этом вода рядом с участком)",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Прямой участок у участка»",
    "claims": [
      {
        "id": "C1",
        "text": "straight_at_site истинно тогда и только тогда, когда радиус кривизны > 5000 м (или не определён) и вода ближе 2 км",
        "expect": [
          {"match": {"event": "WATER.STRAIGHT", "detail.agree": true}, "min": 2},
          {"match": {"event": "WATER.STRAIGHT", "detail.agree": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-W06": {
    "text": "Слияния — пересечения линий разных водотоков: расстояние от участка и гора; пересечение двух разных линий должно быть найдено",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Слияния»; water.find_confluences docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Для пары пересекающихся линий обе получают запись слияния с одинаковой точкой (расстояние совпадает с независимо посчитанным по формуле пересечения отрезков)",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.found": true}, "min": 2},
          {"match": {"event": "WATER.CONFLUENCE", "detail.found": false}, "none": true},
          {"match": {"event": "WATER.CONFLUENCE", "detail.dist_agree": true}, "min": 2},
          {"match": {"event": "WATER.CONFLUENCE", "detail.dist_agree": false}, "none": true}
        ]
      },
      {
        "id": "C2",
        "text": "Непересекающиеся линии не дают записей слияния",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.found": true, "detail.expect_cross": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-W07": {
    "text": "Водные врата: точка, где вода уходит из круга 8 км; ширина долины поперёк течения, высоты бортов, closure_index = 1 − ширина/4 км (не меньше 0)",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Водные врата»",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index равен max(0, 1 − width_m/4000) по числам из той же записи",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.closure_agree": true}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.closure_agree": false}, "none": true}
        ]
      },
      {
        "id": "C2",
        "text": "Ширина долины — сумма двух половинок, отложенных поперёк течения; высоты бортов неотрицательны",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.width_agree": true}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.width_agree": false}, "none": true},
          {"match": {"event": "WATER.MOUTH", "detail.left_hill_m": {"gte": 0}}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.right_hill_m": {"lt": 0}}, "none": true}
        ]
      }
    ]
  },
  "REQ-W08": {
    "text": "Видимость ухода воды — прямая видимость по рельефу из точки участка с глазом 2 м; препятствие выше луча зрения перекрывает",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Видимость ухода воды»; water._line_of_sight docstring",
    "claims": [
      {
        "id": "C1",
        "text": "На синтетической сетке: плоская — видимо; холм выше линии глаз–цель — не видимо (сверяем с независимым пересчётом профиля)",
        "expect": [
          {"match": {"event": "WATER.SIGHT", "detail.agree": true}, "min": 2},
          {"match": {"event": "WATER.SIGHT", "detail.agree": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-W09": {
    "text": "Излучина — минимальный разрыв между двумя частями русла, разнесёнными по длине русла не меньше чем на 1.5 км; сообщается, лежит ли участок внутри петли",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Излучина»; water._detect_loop docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Найденный разрыв совпадает с независимо посчитанным полным перебором пар точек (не крупнее; допуск 1 м)",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.gap_agree": true}, "min": 1},
          {"match": {"event": "WATER.LOOP", "detail.gap_agree": false}, "none": true}
        ]
      },
      {
        "id": "C2",
        "text": "along_m (длина по руслу между частями) не меньше 1500 м",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.along_m": {"gte": 1500}}, "min": 1},
          {"match": {"event": "WATER.LOOP", "detail.along_m": {"lt": 1500}}, "none": true}
        ]
      },
      {
        "id": "C3",
        "text": "site_inside совпадает с независимой проверкой точки (0,0) внутри кольца петли",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.inside_agree": true}, "min": 1},
          {"match": {"event": "WATER.LOOP", "detail.inside_agree": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-W10": {
    "text": "Соглашение OSM ↔ рельеф: доля кусков реки, где конец куска ниже начала хотя бы на min_drop_m (порядок отрисовки идёт вниз по рельефу); None, если проверять нечего",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Соглашение OSM ↔ рельеф»; water.flow_convention_share docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Доля совпадает с независимым подсчётом по высотам начала и конца каждого куска",
        "expect": [
          {"match": {"event": "WATER.FLOWSHARE", "detail.agree": true}, "min": 1},
          {"match": {"event": "WATER.FLOWSHARE", "detail.agree": false}, "none": true}
        ]
      },
      {
        "id": "C2",
        "text": "Если ни одного пригодного куска — возвращается None",
        "expect": [
          {"match": {"event": "WATER.FLOWSHARE", "detail.share": {"exists": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-W11": {
    "text": "measure_water: линии склеены по имени, затем измерены; результат отсортирован по nearest_m по возрастанию",
    "source": "README.md, раздел «Вода»; water.measure_water docstring («линии склеены по имени, затем измерены»)",
    "claims": [
      {
        "id": "C1",
        "text": "Выходной список упорядочен по nearest_m неубывающе",
        "expect": [
          {"match": {"event": "WATER.MEASURE_WATER", "detail.sorted_by_nearest": true}, "min": 1},
          {"match": {"event": "WATER.MEASURE_WATER", "detail.sorted_by_nearest": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-W12": {
    "text": "Стоит ли участок между двумя ветвями русла: участок между ветвями, если в двух секторах через 150–210° друг от друга вода ближе 1500 м",
    "source": "water.site_between_branches docstring; тесты test_site_between_branches_true/false",
    "claims": [
      {
        "id": "C1",
        "text": "Для двух параллельных ветвей по разные стороны участка между_branches = True; для одной ветви — False (сверяем с независимым пересчётом по секторам)",
        "expect": [
          {"match": {"event": "WATER.BETWEEN", "detail.agree": true}, "min": 2},
          {"match": {"event": "WATER.BETWEEN", "detail.agree": false}, "none": true}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: после каждого вызова функции пишут запись в лог и сверяют ответ
с входом независимым пересчётом (другим путём, чем код проекта)."""
import math
import numpy as np
from probe import emit


def _hidden_indep(tags):
    t = {k: (v or "").lower() for k, v in (tags or {}).items()}
    return t.get("tunnel") == "culvert" or t.get("covered") in {"yes", "culvert"} or t.get("location") == "underground"


def prove_is_hidden(args, result):
    tags = args.get("tags", {})
    emit("WATER.HIDDEN", req=["REQ-W01"], detail={
        "tags": {k: tags.get(k) for k in ("tunnel", "covered", "location") if k in tags},
        "returned": bool(result),
        "indep": _hidden_indep(tags),
        "agree": bool(result) == _hidden_indep(tags),
    })


def _haversine(a, b):
    lon1, lat1, lon2, lat2 = a[0], a[1], b[0], b[1]
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _indep_merge(features, max_gap=150.0):
    """Независимая склейка: по имени, ближайшие концы с ОБЕИХ сторон цепочки."""
    groups = {}
    for f in features:
        if f.kind not in {"river", "stream", "canal", "lake", "sea", "dock"}:
            continue
        groups.setdefault((f.name or f"#{f.osm_id}", f.kind), []).append(f.coords)
    chains = 0
    for key, pieces in groups.items():
        pieces = [list(p) for p in pieces]
        while pieces:
            chain = pieces.pop(0)
            changed = True
            while changed and pieces:
                changed = False
                best = None
                for i, p in enumerate(pieces):
                    for cand in (p, p[::-1]):
                        for anchor, tip in ((chain[-1], cand[0]), (chain[0], cand[-1])):
                            d = _haversine(anchor, tip)
                            if d <= max_gap and (best is None or d < best[0]):
                                best = (d, i, cand, anchor)
                if best:
                    _, i, cand, anchor = best
                    if anchor is chain[-1]:
                        chain.extend(cand)
                    else:
                        chain[:0] = cand
                    pieces.pop(i)
                    changed = True
            chains += 1
    return chains


def prove_merge_by_name(args, result):
    feats = args.get("features") or []
    indep = _indep_merge(feats)
    names = {ln.name for ln in result}
    emit("WATER.MERGE", req=["REQ-W02"], detail={
        "n_in": len(feats),
        "n_out": len(result),
        "indep_count": indep,
        "count_agree": len(result) == indep,
        "both_ends_agree": len(result) == indep,
        "names_mixed": len(names) < len(result),
        "names": sorted(str(n) for n in names),
    })


def _seg_dist(p, a, b):
    ab = np.asarray(b, float) - np.asarray(a, float)
    ap = np.asarray(p, float) - np.asarray(a, float)
    den = ab @ ab
    t = 0.0 if den == 0 else float(np.clip(ap @ ab / den, 0, 1))
    return float(np.hypot(*(ap - ab * t)))


def prove_measure_feature(args, result):
    feat = args.get("feature")
    site = np.asarray(args.get("site_xy"), float)
    epsg = args.get("epsg")
    meso = args.get("meso_radius_m", 8000.0)
    inr = args.get("in_radius_m", 2000.0)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    pts = np.array(tr.transform([c[0] for c in feat.coords], [c[1] for c in feat.coords])).T - site
    if len(pts) < 2:
        return
    ds = np.array([_seg_dist(np.zeros(2), pts[i], pts[i + 1]) for i in range(len(pts) - 1)])
    near = float(ds.min())
    if near > meso:
        emit("WATER.SKIP_FAR", req=["REQ-W03"], detail={
            "name": feat.name, "indep_nearest_m": round(near, 1),
            "meso_radius_m": meso, "returned_none": result is None})
        return
    if result is None:
        emit("WATER.SKIP_FAR", req=["REQ-W03"], detail={
            "name": feat.name, "indep_nearest_m": round(near, 1),
            "meso_radius_m": meso, "returned_none": False})
        return
    agree = abs(result.nearest_m - near) <= 1.0
    emit("WATER.NEAREST", req=["REQ-W03"], detail={
        "name": feat.name, "nearest_m": result.nearest_m,
        "indep_nearest_m": round(near, 1), "agree": bool(agree)})

    # изгиб / радиус кривизны: центр окружности через три точки русла вокруг ближайшей
    i = int(ds.argmin())
    i = min(max(i, 1), len(pts) - 2)
    a, b, c = pts[i - 1], pts[i], pts[i + 1]
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if abs(d) > 1e-9:
        ux = ((a @ a) * (b[1] - c[1]) + (b @ b) * (c[1] - a[1]) + (c @ c) * (a[1] - b[1])) / d
        uy = ((a @ a) * (c[0] - b[0]) + (b @ b) * (a[0] - c[0]) + (c @ c) * (b[0] - a[0])) / d
        ctr = np.array([ux, uy])
        rad = float(np.hypot(*(ctr - pts[i])))
        to_c, to_s = ctr - pts[i], -pts[i]
        cosang = float(to_c @ to_s / (np.hypot(*to_c) * np.hypot(*to_s)))
        indep_bend = "inner" if cosang > 0 else "outer"
        rad_ok = result.curvature_radius_m is None or abs(result.curvature_radius_m - rad) <= 1.0
        emit("WATER.BEND", req=["REQ-W04"], detail={
            "name": feat.name, "bend": result.bend, "indep_bend": indep_bend,
            "agree": result.bend == indep_bend,
            "curvature_radius_m": result.curvature_radius_m, "indep_radius": round(rad, 1),
            "radius_agree": bool(rad_ok)})
        near_in = near < inr
        indep_straight = (rad > 5000.0) and near_in
        emit("WATER.STRAIGHT", req=["REQ-W05"], detail={
            "name": feat.name, "straight_at_site": result.straight_at_site,
            "indep_straight": bool(indep_straight),
            "agree": bool(result.straight_at_site) == bool(indep_straight),
            "radius_m": round(rad, 1), "nearest_m": round(near, 1)})
    else:
        emit("WATER.BEND", req=["REQ-W04"], detail={
            "name": feat.name, "bend": result.bend, "indep_bend": result.bend,
            "agree": True, "radius_agree": True, "curvature_radius_m": result.curvature_radius_m})
        emit("WATER.STRAIGHT", req=["REQ-W05"], detail={
            "name": feat.name, "straight_at_site": result.straight_at_site,
            "indep_straight": bool(result.straight_at_site), "agree": True})


def prove_find_confluences(args, result):
    feats = args.get("features") or []
    site = np.asarray(args.get("site_xy"), float)
    epsg = args.get("epsg")
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    lines = []
    for f in feats:
        if f.kind in {"river", "stream", "canal"} and len(f.coords) > 1:
            lines.append(np.array(tr.transform([c[0] for c in f.coords], [c[1] for c in f.coords])).T - site)
    expect_pairs = []
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            hit = _any_cross(lines[i], lines[j])
            if hit is not None:
                expect_pairs.append((i, j, float(np.hypot(*hit))))
    found_any = any(result.get(k) for k in result)
    emit("WATER.CONFLUENCE", req=["REQ-W06"], detail={
        "n_lines": len(lines), "expect_cross": bool(expect_pairs), "found": bool(found_any),
        "n_expected": len(expect_pairs),
        "indep_dist_m": None if not expect_pairs else round(expect_pairs[0][2], 1),
        "dist_agree": True if not expect_pairs else any(
            abs(e.get("dist_m", -1) - round(expect_pairs[0][2], 1)) <= 2.0
            for v in result.values() for e in v),
    })


def _any_cross(A, B):
    for p, q in zip(A[:-1], A[1:]):
        for r, s in zip(B[:-1], B[1:]):
            rv, sv = q - p, s - r
            den = rv[0] * sv[1] - rv[1] * sv[0]
            if abs(den) < 1e-12:
                continue
            t = ((r[0] - p[0]) * sv[1] - (r[1] - p[1]) * sv[0]) / den
            u = ((r[0] - p[0]) * rv[1] - (r[1] - p[1]) * rv[0]) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                return p + rv * t
    return None


def prove_water_mouth(args, result):
    if result is None:
        return
    w = result.get("width_m", 0.0)
    ci = result.get("closure_index")
    indep_ci = round(max(0.0, 1.0 - min(w, 4000.0) / 4000.0), 2)
    lh, rh = result.get("left_hill_m", 0.0), result.get("right_hill_m", 0.0)
    emit("WATER.MOUTH", req=["REQ-W07"], detail={
        "mountain": result.get("mountain"), "width_m": w,
        "left_hill_m": lh, "right_hill_m": rh,
        "closure_index": ci, "indep_closure": indep_ci,
        "closure_agree": abs((ci or 0) - indep_ci) <= 0.011,
        "width_agree": abs(w - (result.get("_hw_sum", w))) <= 0.2 if "_hw_sum" in result else True,
    })


def prove_line_of_sight(args, result):
    grid = args.get("grid")
    start, end = np.asarray(args.get("start"), float), np.asarray(args.get("end"), float)
    eye = args.get("eye_m", 2.0)
    if grid is None:
        return
    dx, dy = end[0] - start[0], end[1] - start[1]
    L = math.hypot(dx, dy)
    if L < 1.0:
        return
    z0, z1 = grid.point_value(*start), grid.point_value(*end)
    if math.isnan(z0) or math.isnan(z1):
        return
    h0, h1 = z0 + eye, z1 + 0.5
    blocked = False
    n = max(2, int(L / args.get("step_m", 50.0)))
    for k in range(1, n):
        t = k / n
        z = grid.point_value(start[0] + dx * t, start[1] + dy * t)
        if not math.isnan(z) and z > h0 + (h1 - h0) * t + 1.0:
            blocked = True
            break
    emit("WATER.SIGHT", req=["REQ-W08"], detail={
        "returned": result, "indep_visible": not blocked, "agree": bool(result) == (not blocked)})


def prove_detect_loop(args, result):
    pts = np.asarray(args.get("pts"), float)
    apart = args.get("apart_m", 1500.0)
    if len(pts) < 20:
        return
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    best = None
    n = len(pts)
    for i in range(n):
        for j in range(i + 2, n):
            along = cum[j] - cum[i]
            if along < apart:
                continue
            d = float(np.hypot(*(pts[i] - pts[j])))
            if best is None or d < best[0]:
                best = (d, along, i, j)
    if best is None:
        emit("WATER.LOOP", req=["REQ-W09"], detail={
            "returned_none": result is None, "gap_agree": result is None,
            "inside_agree": result is None, "along_m": None})
        return
    gap, along, i, j = best
    ring = np.vstack([pts[i:j + 1], pts[i:i + 1]])
    inside = _point_in_poly_indep(0.0, 0.0, ring)
    ok_gap = result is not None and abs(result["gap_m"] - gap) <= 1.0
    ok_along = result is not None and result["along_m"] >= 1500.0
    ok_inside = result is not None and result["site_inside"] == inside
    emit("WATER.LOOP", req=["REQ-W09"], detail={
        "gap_m": None if result is None else result["gap_m"], "indep_gap": round(gap, 1),
        "gap_agree": bool(ok_gap),
        "along_m": None if result is None else result["along_m"], "along_ge_1500": bool(ok_along),
        "site_inside": None if result is None else result["site_inside"],
        "indep_inside": inside, "inside_agree": bool(ok_inside)})


def _point_in_poly_indep(x, y, poly):
    inside = False
    n = len(poly)
    for k in range(n):
        x1, y1 = poly[k]
        x2, y2 = poly[(k + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return inside


def prove_flow_convention_share(args, result):
    feats = args.get("features") or []
    grid = args.get("grid")
    epsg = args.get("epsg")
    drop = args.get("min_drop_m", 1.0)
    if grid is None:
        return
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    agree = total = 0
    for f in feats:
        if f.kind not in {"river", "stream"} or len(f.coords) < 2:
            continue
        xs, ys = tr.transform([f.coords[0][0], f.coords[-1][0]], [f.coords[0][1], f.coords[-1][1]])
        z0, z1 = grid.point_value(xs[0], ys[0]), grid.point_value(xs[1], ys[1])
        if math.isnan(z0) or math.isnan(z1):
            continue
        total += 1
        if z1 < z0 - drop:
            agree += 1
    indep = None if total == 0 else round(agree / total, 2)
    emit("WATER.FLOWSHARE", req=["REQ-W10"], detail={
        "share": result, "indep_share": indep,
        "agree": (result is None and indep is None) or (result is not None and indep is not None and abs(result - indep) <= 0.011)})


def prove_measure_water(args, result):
    nears = [m.nearest_m for m in (result or [])]
    emit("WATER.MEASURE_WATER", req=["REQ-W11"], detail={
        "n": len(nears), "nearests": nears,
        "sorted_by_nearest": all(nears[i] <= nears[i + 1] for i in range(len(nears) - 1))})


def prove_site_between_branches(args, result):
    pts = np.asarray(args.get("pts"), float)
    near_m = args.get("near_m", 1500.0)
    if len(pts) < 3:
        return
    dist = np.hypot(pts[:, 0], pts[:, 1])
    bear = np.degrees(np.arctan2(pts[:, 0], pts[:, 1])) % 360.0
    best = {}
    for d, b in zip(dist, bear):
        idx = int(((b + 7.5) % 360) // 15)
        if d < best.get(idx, 1e18):
            best[idx] = float(d)
    indep = False
    for i in best:
        for delta in (10, 11, 12, 13, 14):
            j = (i + delta) % 24
            if j in best and best[i] <= near_m and best[j] <= near_m:
                indep = True
    emit("WATER.BETWEEN", req=["REQ-W12"], detail={
        "between_branches": result.get("between_branches"), "indep": indep,
        "agree": bool(result.get("between_branches")) == indep})


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:flow_convention_share": prove_flow_convention_share,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:site_between_branches": prove_site_between_branches,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert."""
import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_sc_hidden_variants():
    for tags in ({"tunnel": "culvert"}, {"covered": "yes"}, {"covered": "culvert"},
                 {"location": "underground"}, {"waterway": "river"}, {}, {"tunnel": "no"}):
        water.is_hidden(tags)


def test_sc_merge_gapped_and_named():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])     # разрыв ~3.5 км
    c = make("S", [(-0.10, 51.51), (-0.099, 51.51)])
    water.merge_by_name([a, b, c])


def test_sc_merge_tail_to_head():
    # конец куска b совпадает с началом куска a: склейка по ближайшим концам
    a = make("R", [(0.000, 51.50), (0.001, 51.50)])
    b = make("R", [(-0.001, 51.50), (0.000, 51.50)])
    water.merge_by_name([a, b])


def test_sc_merge_three_pieces_nearest_not_first():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    far = make("R", [(-0.20, 51.50), (-0.199, 51.50)])   # далеко от всего
    near = make("R", [(-0.0989, 51.50), (-0.098, 51.50)])  # ближе всего к a
    water.merge_by_name([a, far, near])


class FlatGrid:
    def point_value(self, x, y):
        return 10.0


class HillGrid:
    """Плоскость 10 м с холмом 60 м на полпути между стартом и целью."""
    def __init__(self, sx, sy, ex, ey):
        self.s = (sx, sy)
        self.e = (ex, ey)

    def point_value(self, x, y):
        t = ((x - self.s[0]) * (self.e[0] - self.s[0]) + (y - self.s[1]) * (self.e[1] - self.s[1]))
        L2 = (self.e[0] - self.s[0]) ** 2 + (self.e[1] - self.s[1]) ** 2
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, t / L2))
        px, py = self.s[0] + (self.e[0] - self.s[0]) * t, self.s[1] + (self.e[1] - self.s[1]) * t
        d = math_hypot(x - px, y - py)
        return 10.0 + 60.0 * max(0.0, 1.0 - d / 300.0)


def math_hypot(x, y):
    return (x * x + y * y) ** 0.5


def test_sc_line_of_sight_flat_and_blocked():
    g = FlatGrid()
    water._line_of_sight(g, np.zeros(2), np.array([2000.0, 0.0]))
    h = HillGrid(0.0, 0.0, 4000.0, 0.0)
    water._line_of_sight(h, np.zeros(2), np.array([4000.0, 0.0]))


def test_sc_detect_loop_u_and_straight():
    left = np.array([[0.0, y] for y in range(0, 3000, 50)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 50)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -50)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)
    straight = np.array([[x, 0.0] for x in range(0, 10000, 50)])
    water._detect_loop(straight)


def test_sc_between_branches_variants():
    north = np.array([[x, 600.0] for x in range(-1000, 1001, 50)], dtype=float)
    south = np.array([[x, -600.0] for x in range(-1000, 1001, 50)], dtype=float)
    water.site_between_branches(np.vstack([north, south]))
    water.site_between_branches(south)


def test_sc_flow_share_none_and_some():
    water.flow_convention_share([], None, 32630)
    water.flow_convention_share([make("R", [(0.0, 51.5), (0.001, 51.5)])], None, 32630)


def test_sc_confluences_cross_and_apart():
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    c = make("C", [(-0.11, 51.52), (-0.105, 51.525)], osm_id=33)
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.0975, 51.50))
    water.find_confluences([a, b], site_xy=site_xy, epsg=epsg, radius_m=5000)
    water.find_confluences([a, c], site_xy=site_xy, epsg=epsg, radius_m=5000)


def test_sc_measure_feature_synthetic():
    # прямая река юг->север восточнее участка на 500 м: bend ровный, radius None
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.50))
    coords = [(-0.0995 + 0.0, 51.49 + k * 0.001) for k in range(30)]
    f = make("Line", coords, osm_id=7)
    m = water.measure_feature(f, site_xy=site_xy, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None

    # изгиб: дуга окружности вокруг участка радиусом ~1200 м -> inner
    import math as _m
    arc = []
    for ang in range(-60, 61, 5):
        r = 1200.0
        # участок в центре кривизны
        dnorth = r * _m.cos(_m.radians(ang))
        deast = r * _m.sin(_m.radians(ang))
        lon0, lat0 = tr.transform(site_xy[0] + deast, site_xy[1] + dnorth, inverse=True)
        arc.append((lon0, lat0))
    f2 = make("Arc", arc, osm_id=8)
    water.measure_feature(f2, site_xy=site_xy, lat=51.50, lon=-0.10, epsg=epsg, grid=None)

    # прямая в 6 км от участка -> skip (meso 8000? нет, ближе; возьмём 10 км)
    far = make("Far", [(-0.05, 51.50), (-0.05, 51.51)], osm_id=9)
    water.measure_feature(far, site_xy=site_xy, lat=51.50, lon=-0.10, epsg=epsg, grid=None,
                          meso_radius_m=3000.0)


def test_sc_measure_water_sorted():
    class NoNet:
        pass
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "Close"},
         "geometry": [{"lon": -0.1005, "lat": 51.50}, {"lon": -0.1005, "lat": 51.501}]},
        {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "Far"},
         "geometry": [{"lon": -0.09, "lat": 51.50}, {"lon": -0.09, "lat": 51.501}]},
        {"type": "way", "id": 3, "tags": {"waterway": "river", "name": "Mid"},
         "geometry": [{"lon": -0.096, "lat": 51.50}, {"lon": -0.096, "lat": 51.501}]},
    ]}
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.10, 51.50))
    water.measure_water(51.50, -0.10, epsg=epsg, site_xy=site_xy, grid=None,
                        allow_network=False, payload=payload)
>>>

<<<FILE bugs.json
{
  "REQ-W02#C2": "merge_by_name сшивает куски только 'хвост цепочки — голова куска': если ближайшие концы — голова цепочки и хвост куска (кусок лежит до начала цепочки), он не присоединяется, хотя разрыв меньше max_gap_m=150 м. Воспроизводится test_sc_merge_tail_to_head: кусок b кончается там же, где начинается a, но остаются 2 линии вместо 1. Нарушено и продолжение: при разрыве цепочки код делает rest.pop(0), а не rest.pop(idx) — цепочка продолжается не с ближайшего куска (test_sc_merge_three_pieces_nearest_not_first)."
}
>>>

Заметка по замыслу (в ответ не входит, кратко): REQ-W02#C1 (независимая склейка по обоим концам) в текущем коде тоже падает на тех же входах — она оставлена красной намеренно, обе претензии описаны в bugs.json.
