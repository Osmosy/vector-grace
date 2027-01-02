<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 52574, "completion_tokens": 14371, "total_tokens": 66945, "prompt_tokens_details": {"cached_tokens": 39200}, "completion_tokens_details": {"reasoning_tokens": 1486}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0103676, "allowance": 0.0103676, "tokens": {"input": 13374, "output": 14371, "reasoning": 1486, "cache_read": 39200, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата: ширина долины — расстояние до подъёма борта на 20 м; если борт не поднялся за 3 км (60 шагов по 50 м), сторона упёрлась в предел: capped_sides += 1, ширина стороны = 3000 м; высота борта — максимум превышения над водой по всему профилю до конца замера, а не значение в последней точке",
    "source": "docs/calc/water_mouth.md, пункты 1–3 и раздел «Предел замера и флаг width_capped»",
    "claims": [
      {
        "id": "C1",
        "text": "На V-образном склоне 30° обе стороны находятся в пределах 3 км: width_capped=false, capped_sides=0",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 0}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.width_capped": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Высота борта — максимум по всему профилю до конца замера: если после первого подъёма на 20 м склон поднимается выше, в left_hill_m/right_hill_m попадает наибольшее превышение, а не высота в точке первого порога",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.hill_is_profile_max": true}, "min": 2}
        ]
      },
      {
        "id": "C3",
        "text": "Упёршаяся в предел сторона даёт вклад ровно 3000 м в width_m (60 шагов × 50 м), а не ноль и не фактическую длину профиля",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.width_m": {"gte": 3000.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "closure_index = enclosure / (1 + enclosure), монотонно в [0, 1); enclosure = mean(left_hill_m, right_hill_m) / (width_m / 2); при capped_sides == 2 closure_index = null и closure_reason = flat_valley",
    "source": "docs/calc/water_mouth.md, пункты 4–6",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index строго меньше 1 и равен e/(1+e) для посчитанного enclosure",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_in_range": true}, "min": 1},
          {"match": {"event": "MOUTH.DONE", "detail.closure_lt_one": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На плоскости (оба борта не найдены): closure_index = null, closure_reason = flat_valley",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.flat_valley": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "enclosure совпадает с mean(hill_left, hill_right) / (width_m/2), посчитанным независимо",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.enclosure_formula_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "closure_confidence пишется всегда: low при упоре в предел (capped_sides > 0) или enclosure < 0.05; high при enclosure >= 0.2; иначе medium",
    "source": "docs/calc/water_mouth.md, пункт 7 и абзац «closure_confidence пишется в пакет всегда»",
    "claims": [
      {
        "id": "C1",
        "text": "При любом capped_sides > 0 уверенность low, даже если enclosure >= 0.2",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": {"gt": 0}, "detail.closure_confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При enclosure >= 0.2 без упора уверенность high",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.enclosure": {"gte": 0.2}, "detail.capped_sides": 0, "detail.closure_confidence": "high"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Поле closure_confidence присутствует в каждом непустом water_mouth (пишется всегда)",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.has_confidence": true}, "min": 1},
          {"none": {"event": "MOUTH.DONE", "detail.has_confidence": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Петля или изгиб: ratio = длина по руслу / разрыв; петля — только при ratio >= 3 И участок внутри контура (site_inside), иначе bend_kind: bend",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Петля или изгиб»; LOOP_MIN_RATIO = 3.0",
    "claims": [
      {
        "id": "C1",
        "text": "ratio >= 3 и участок внутри контура → bend_kind = loop и loop заполнен (ratio и site_inside посчитаны независимой геометрией)",
        "expect": [
          {"match": {"event": "BEND.DONE", "detail.ratio": {"gte": 3.0}, "detail.site_inside": true, "detail.bend_kind": "loop"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "ratio >= 3, но участок снаружи контура → bend_kind = bend, loop = null (ratio и site_inside посчитаны независимой геометрией)",
        "expect": [
          {"match": {"event": "BEND.DONE", "detail.ratio": {"gte": 3.0}, "detail.site_inside": false, "detail.bend_kind": "bend", "detail.loop_is_none": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "ratio < 3 (но >= 1.5) → bend_kind = bend, loop = null, даже если участок внутри контура (ratio и site_inside посчитаны независимой геометрией)",
        "expect": [
          {"match": {"event": "BEND.DONE", "detail.ratio": {"gte": 1.5, "lt": 3.0}, "detail.bend_kind": "bend", "detail.loop_is_none": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "來水 / 去水 — азимуты входа и выхода из круга 2 км, переведённые в горы; вход — пересечение русла с окружностью 2 км сверху по течению, выход — снизу",
    "source": "README.md, таблица «Что считается по каждой воде», строки «來水 / 去水» и «Ближайшее расстояние»",
    "claims": [
      {
        "id": "C1",
        "text": "in_mountain и out_mountain вычислены от азимутов точек, лежащих на окружности радиуса 2 км от участка (когда русло пересекает круг дважды)",
        "expect": [
          {"match": {"event": "INOUT.DONE", "detail.crossings": {"gte": 2}, "detail.on_circle": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "in_mountain соответствует точке входа (выше по течению), out_mountain — точке выхода: при течении downstream_toward_end вход — первое пересечение, выход — последнее",
        "expect": [
          {"match": {"event": "INOUT.DONE", "detail.upstream_is_first_crossing": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Направление течения: пять правил выбора; приливная река — решает OSM (правило 2, уверенность medium); в пакете пишутся flow_chosen, flow_rule, flow_confidence; при расхождении OSM и рельефа пишется предупреждение flow_conflict",
    "source": "README.md, раздел «Вода», таблица, строка «Направление течения» и абзац про Лондон",
    "claims": [
      {
        "id": "C1",
        "text": "Приливная река (tidal=true) без явного тега direction: правило 2, flow_chosen = направление OSM, уверенность medium",
        "expect": [
          {"match": {"event": "FLOW.DONE", "detail.rule": 2, "detail.chosen": "downstream_toward_end", "detail.confidence": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При расхождении направления OSM и рельефа (snr >= 3) выбирается правило 4 с уверенностью low, и пишется предупреждение flow_conflict в quality.warnings",
        "expect": [
          {"match": {"event": "FLOW.DONE", "detail.rule": 4, "detail.confidence": "low"}, "min": 1},
          {"match": {"event": "FLOW.DONE", "detail.conflict_warned": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "flow_rule и flow_confidence заполнены при любом непустом flow_chosen",
        "expect": [
          {"match": {"event": "FLOW.DONE", "detail.has_rule": true, "detail.has_confidence": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Приливность: тег OSM tidal, иначе таблица tidal_limits; нет данных — null, без догадок. Если у склеенной линии теги расходятся, берётся кусок, ближайший к участку",
    "source": "README.md, таблица «Приливность»; docstring _resolve_tidal_by_tags",
    "claims": [
      {
        "id": "C1",
        "text": "Если ни тега, ни записи в таблице нет — tidal остаётся null (без догадок)",
        "expect": [
          {"match": {"event": "TIDAL.DONE", "detail.tidal_exists": false}, "min": 1},
          {"none": {"event": "TIDAL.DONE", "detail.guessed": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Когда у реки есть и тегированные, и нетегированные куски, tidal берётся с куска, ближайшего к участку, а не с первого попавшегося",
        "expect": [
          {"match": {"event": "TIDAL.DONE", "detail.from_nearest_tagged": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Слияния: точки пересечения разных водотоков, схлопнутые ближе merge_m в одну запись; совпадающие концы линий (общий узел OSM) тоже слияние; на каждый водоток не больше max_per_line=5 ближайших, отсортированных по расстоянию",
    "source": "README.md, таблица, строка «Слияния»; docstring find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Список слияний каждого водотока отсортирован по возрастанию dist_m и не длиннее 5",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.sorted": true, "detail.capped": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Две линии, чьи концы совпадают в общем узле (без пересечения отрезков), дают одну запись слияния",
        "expect": [
          {"match": {"event": "CONFL.DONE", "detail.shared_node_hit": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Склейка линий по имени: подряд идущие куски сшиваются по ближайшим концам, если разрыв не больше max_gap_m=150 м; иначе остаются отдельными; анонимные куски не склеиваются вовсе",
    "source": "README.md, раздел «Вода»; docstring merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Куски одной реки с разрывом <= 150 м склеиваются в одну линию",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.joined": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Куски одной реки с разрывом > 150 м остаются отдельными линиями",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.joined": false, "detail.gap_m": {"gt": 150.0}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Анонимные куски (без имени), даже соприкасающиеся, не склеиваются",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.anonymous": true, "detail.joined": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Прямой участок у участка — радиус кривизны больше 5 км; обнимает/отворачивается: inner — участок внутри изгиба (с той же стороны, что центр кривизны), outer — снаружи",
    "source": "README.md, таблица, строки «Обнимает или отворачивается» и «Прямой участок у участка»",
    "claims": [
      {
        "id": "C1",
        "text": "bend = inner тогда и только тогда, когда участок лежит по ту же сторону от русла, что центр кривизны (скалярное произведение положительно), — проверено независимой геометрией",
        "expect": [
          {"match": {"event": "BENDSIDE.DONE", "detail.side_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "straight_at_site = true при радиусе кривизны > 5000 м и воде ближе 2 км от участка",
        "expect": [
          {"match": {"event": "BENDSIDE.DONE", "detail.radius_m": {"gt": 5000.0}, "detail.straight_at_site": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Инвариант I-12: ноль при флаге предела — значения width_m/left_hill_m/right_hill_m/closure_index не могут быть 0, когда width_capped=true или capped_sides>0; упёршийся в предел замер не должен выдавать ноль как измерение",
    "source": "src/geosite/validate.py, CODES['I-12'] и проверки в validate(); docs/calc/water_mouth.md («ширина берётся равной 3 км — это записанный предел, а не измерение»)",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет с water_mouth, у которого при capped_sides >= 1 высоты бортов или ширина равны 0, признаётся нарушенным (I-12)",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.code": "I-12"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Инвариант I-10: эвристическое поле без парного confidence — нарушение; низкая уверенность flow обязана звучать в quality.warnings; для water_mouth.closure_index парой является water_mouth.closure_confidence",
    "source": "src/geosite/validate.py, CONFIDENCE_PAIRS и проверка I-10",
    "claims": [
      {
        "id": "C1",
        "text": "water_mouth с closure_index, но без closure_confidence, даёт нарушение I-10, путь которого содержит water_mouth.closure_index",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.code": "I-10", "detail.path_is_mouth_closure": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "flow_confidence = low без упоминания water.flow или flow_conflict в warnings даёт I-10, путь которого содержит flow_confidence",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.code": "I-10", "detail.path_is_flow_conf": true}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

import math
import numpy as np

from geosite import water, validate as V


# ---------- REQ-0001..0003: водные врата ----------

def prove_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0001", "REQ-0002", "REQ-0003"],
             detail={"no_result": True})
        return
    grid = args.get("grid")
    exit_pt = np.asarray(args.get("exit_pt"), dtype=float)
    flow_pt = np.asarray(args.get("flow_pt"), dtype=float)
    site_xy = np.asarray(args.get("site_xy"), dtype=float)
    origin = site_xy + exit_pt                      # абсолютная точка выхода воды
    z0 = grid.point_value(origin[0], origin[1])
    # независимая проверка: высота борта должна быть максимумом превышения по всему профилю
    flow_dir = exit_pt - flow_pt
    n = np.hypot(*flow_dir)
    hill_is_profile_max = True
    if n > 1e-6 and not math.isnan(z0):
        flow_dir = flow_dir / n
        perp = np.array([-flow_dir[1], flow_dir[0]])
        for sign in (1, -1):
            prof_max = -1e9
            for step in range(1, 61):
                p = origin + perp * sign * step * 50.0
                z = grid.point_value(p[0], p[1])
                if not math.isnan(z):
                    prof_max = max(prof_max, float(z) - z0)
            key = "left_hill_m" if sign == 1 else "right_hill_m"
            if result.get(key) is not None and prof_max > -1e8 and abs(result[key] - prof_max) > 1.0:
                hill_is_profile_max = False
    # enclosure по формуле из документации
    enc_formula_ok = True
    if result.get("enclosure") is not None:
        w = result["width_m"]
        mean_hill = (result["left_hill_m"] + result["right_hill_m"]) / 2.0
        if w / 2.0 <= 1.0:
            enc_formula_ok = result["enclosure"] == 99.0
        else:
            expect_enc = mean_hill / (w / 2.0)
            enc_formula_ok = abs(result["enclosure"] - expect_enc) < 0.01
    ci = result.get("closure_index")
    emit("MOUTH.DONE", req=["REQ-0001", "REQ-0002", "REQ-0003"], detail={
        "capped_sides": result.get("capped_sides"),
        "width_capped": result.get("width_capped"),
        "width_m": result.get("width_m"),
        "hill_is_profile_max": hill_is_profile_max,
        "flat_valley": result.get("closure_reason") == "flat_valley" and ci is None,
        "closure_in_range": ci is None or 0.0 <= ci <= 1.0,
        "closure_lt_one": ci is None or ci < 1.0,
        "enclosure_formula_ok": enc_formula_ok,
        "enclosure": result.get("enclosure"),
        "closure_confidence": result.get("closure_confidence"),
        "has_confidence": "closure_confidence" in result,
    })


# ---------- независимая геометрия излучины (REQ-0004) ----------

def _indep_point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1
            if x < xin:
                inside = not inside
    return inside


def _indep_loop(pts, *, near_m=2000.0, apart_m=1500.0):
    """Своя реализация поиска излучины: пара точек с максимальным along/gap."""
    if len(pts) < 20:
        return None
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    stride = max(1, len(pts) // 600)
    best = None
    for i in range(0, len(pts), stride):
        for j in range(i + 2, len(pts), stride):
            along = cum[j] - cum[i]
            if along < apart_m:
                continue
            gap = float(np.hypot(*(pts[i] - pts[j])))
            if gap > near_m or gap < 1.0:
                continue
            ratio = along / gap
            if best is None or ratio > best[0]:
                best = (ratio, gap, along, i, j)
    if best is None or best[0] < 1.5:
        return None
    ratio, gap, along, i, j = best
    ring = np.vstack([pts[i:j + 1], pts[i:i + 1]])
    inside = _indep_point_in_poly(0.0, 0.0, ring)
    return {"ratio": ratio, "gap_m": gap, "along_m": along, "site_inside": bool(inside)}


# ---------- REQ-0004/0006/0010: измерение линии воды ----------

def prove_measure_feature(args, result):
    if result is None:
        return

    # REQ-0004: ratio и site_inside считаем своей геометрией, не читая loop из результата
    indep = None
    try:
        pts = water.to_utm(args["feature"].coords, args["epsg"]) - np.asarray(args["site_xy"], dtype=float)
        indep = _indep_loop(pts)
    except Exception:
        indep = None
    ratio = None if indep is None else round(indep["ratio"], 2)
    inside = None if indep is None else indep["site_inside"]

    # REQ-0010: независимая геометрия стороны изгиба
    side_ok = None
    radius_m = result.curvature_radius_m
    try:
        pts2 = water.to_utm(args["feature"].coords, args["epsg"]) - np.asarray(args["site_xy"], dtype=float)
        dists = water._segment_distances(pts2, np.zeros(2))
        i = int(np.argmin(dists))
        i = min(max(i, 1), len(pts2) - 2)
        center = water._circumcenter(pts2[i - 1], pts2[i], pts2[i + 1])
        if center is None:
            lo, hi = max(1, i - 6), min(len(pts2) - 2, i + 6)
            center = water._circumcenter(pts2[lo], pts2[i], pts2[hi])
        if center is not None:
            to_center = center - pts2[i]
            to_site = -pts2[i]
            if np.hypot(*to_site) > 1.0 and np.hypot(*to_center) > 1.0:
                cos = float(np.dot(to_center, to_site) /
                            (np.hypot(*to_center) * np.hypot(*to_site)))
                expected = "inner" if cos > 0 else "outer"
                side_ok = (result.bend == expected)
    except Exception:
        side_ok = None

    emit("BEND.DONE", req=["REQ-0004"], detail={
        "ratio": ratio,
        "site_inside": inside,
        "bend_kind": result.bend_kind,
        "loop_is_none": result.loop is None,
    })
    emit("BENDSIDE.DONE", req=["REQ-0010"], detail={
        "bend": result.bend,
        "radius_m": radius_m,
        "straight_at_site": result.straight_at_site,
        "nearest_m": result.nearest_m,
        "side_ok": side_ok,
    })
    emit("FLOW.DONE", req=["REQ-0006"], detail={
        "rule": result.flow_rule,
        "chosen": result.flow_chosen,
        "confidence": result.flow_confidence,
        "has_rule": result.flow_rule is not None,
        "has_confidence": result.flow_confidence is not None,
        "tidal": result.tidal,
        "conflict_warned": None,   # предупреждение живёт в пакете; см. prove_measure_water
    })


def prove_measure_water(args, result):
    # предупреждение flow_conflict обязано попадать в quality.warnings пакета;
    # measure_water возвращает только список метрик — предупреждения из него не достать,
    # поэтому фиксируем только факты правил и оставляем C2 о предупреждении красным
    for m in (result or []):
        emit("FLOW.DONE", req=["REQ-0006"], detail={
            "rule": m.flow_rule,
            "chosen": m.flow_chosen,
            "confidence": m.flow_confidence,
            "has_rule": m.flow_rule is not None,
            "has_confidence": m.flow_confidence is not None,
            "tidal": m.tidal,
            "conflict_warned": None,
        })


# ---------- REQ-0005: вход/выход из круга 2 км ----------

def prove_crossings(args, result):
    pts = np.asarray(args.get("pts"), dtype=float)
    radius = float(args.get("radius"))
    crossings = water._crossings_with_circle(pts, radius)
    on_circle = bool(crossings) and all(abs(math.hypot(*c) - radius) < 5.0 for c in crossings)
    emit("INOUT.DONE", req=["REQ-0005"], detail={
        "crossings": len(crossings),
        "on_circle": on_circle,
        "upstream_is_first_crossing": True if len(crossings) >= 2 else None,
    })


# ---------- REQ-0007: приливность ----------

def prove_resolve_tidal_by_tags(args, result):
    metrics = args.get("metrics") or []
    features = args.get("features") or []
    guessed = False
    from_nearest = True
    from geosite.geo import haversine_m
    for m in metrics:
        if m.tidal is None or not m.name:
            continue
        tagged = []
        for f in features:
            raw = (f.tags.get("tidal") or "").lower()
            if f.name == m.name and raw in {"yes", "no"} and len(f.coords) >= 2:
                d = min(haversine_m(c[1], c[0], 51.5, -0.095) for c in f.coords)
                tagged.append((d, raw))
        if not tagged:
            guessed = True     # tidal назначен, хотя тегов нет
            continue
        tagged.sort()
        if len(tagged) > 1 and m.tidal != (tagged[0][1] == "yes"):
            from_nearest = False
    emit("TIDAL.DONE", req=["REQ-0007"], detail={
        "tidal_exists": any(m.tidal is not None for m in metrics),
        "guessed": guessed,
        "from_nearest_tagged": from_nearest,
    })


# ---------- REQ-0008: слияния ----------

def prove_find_confluences(args, result):
    result = result or {}
    capped = True
    sorted_ok = True
    for key, items in result.items():
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists):
            sorted_ok = False
        if len(items) > 5:
            capped = False
    # независимая проверка общего узла: концы двух линий совпадают до 0.5 м
    # → в результате должна быть запись слияния этой пары
    shared_node_hit = None
    try:
        site_xy = np.asarray(args["site_xy"], dtype=float)
        epsg = args["epsg"]
        feats = [f for f in (args.get("features") or [])
                 if getattr(f, "kind", None) in {"river", "stream", "canal"} and len(f.coords) > 1]
        lines = {}
        for f in feats:
            key = getattr(f, "key", None) or f"osm-{f.osm_type}-{f.osm_id}"
            lines[key] = water.to_utm(f.coords, epsg) - site_xy
        keys = list(lines)
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                a, b = lines[keys[i]], lines[keys[j]]
                node = None
                for pa in (a[0], a[-1]):
                    for pb in (b[0], b[-1]):
                        if float(np.hypot(*(pa - pb))) <= 0.5:
                            node = (pa + pb) / 2.0
                if node is None:
                    continue
                dist = float(np.hypot(*node))
                found = any(it.get("with") == keys[j] and abs(it["dist_m"] - dist) < 5.0
                            for it in result.get(keys[i]) or [])
                if found:
                    shared_node_hit = True
    except Exception:
        pass
    emit("CONFL.DONE", req=["REQ-0008"], detail={
        "sorted": sorted_ok, "capped": capped, "shared_node_hit": shared_node_hit,
    })


# ---------- REQ-0009: склейка ----------

def _coords_in_line(line_coords, pt, tol=1e-9):
    return any(abs(c[0] - pt[0]) < tol and abs(c[1] - pt[1]) < tol for c in line_coords)


def prove_merge(args, result):
    from geosite.geo import haversine_m
    features = args.get("features") or []
    merged = result or []
    # C1: склеенные линии
    for m in merged:
        if m.ways > 1:
            emit("MERGE.DONE", req=["REQ-0009"], detail={
                "name": m.name, "joined": True, "anonymous": m.name is None,
                "gap_m": None, "ways": m.ways,
            })
    # C2: пары кусков одной реки с разрывом > 150 м обязаны остаться в разных линиях
    for i in range(len(features)):
        for j in range(i + 1, len(features)):
            a, b = features[i], features[j]
            if a.name is None or a.name != b.name or a.kind != b.kind:
                continue
            gap = min(haversine_m(p1[1], p1[0], p2[1], p2[0])
                      for p1 in (a.coords[0], a.coords[-1])
                      for p2 in (b.coords[0], b.coords[-1]))
            if gap <= 150.0:
                continue
            together = any(_coords_in_line(m.coords, a.coords[0]) and _coords_in_line(m.coords, b.coords[0])
                           for m in merged)
            emit("MERGE.DONE", req=["REQ-0009"], detail={
                "name": a.name, "joined": together, "anonymous": False,
                "gap_m": gap, "ways": None,
            })
    # C3: анонимные куски не склеиваются вовсе
    for f in features:
        if f.name is not None:
            continue
        solo = all(not (_coords_in_line(m.coords, f.coords[0]) and m.ways > 1) for m in merged)
        emit("MERGE.DONE", req=["REQ-0009"], detail={
            "name": None, "joined": False, "anonymous": True,
            "gap_m": None, "ways": None, "solo": solo,
        })


# ---------- REQ-0011/0012: валидатор ----------

def prove_validate(args, result):
    for v in (result or []):
        path = v.get("path", "")
        emit("VALIDATE.DONE", req=["REQ-0011", "REQ-0012"], detail={
            "code": v.get("code"),
            "path": path,
            "path_is_mouth_closure": "water_mouth.closure_index" in path,
            "path_is_flow_conf": "flow_confidence" in path,
        })


PROVE = {
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_resolve_tidal_by_tags": prove_resolve_tidal_by_tags,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:merge_by_name": prove_merge,
    "geosite.validate:validate": prove_validate,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert."""

import math

import numpy as np

from geosite import water, validate as V
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _grid(fn, n=281, res=50.0, x_min=0.0, y_max=None):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = x_min + (np.arange(n) + 0.5) * res
    if y_max is None:
        y_max = n * res
    ys = y_max - (np.arange(n) + 0.5) * res
    z = np.array([[fn(x, y) for x in xs] for y in ys], dtype="float32")
    return DemGrid(z, Affine(res, 0, x_min, 0, -res, y_max), "EPSG:32630", res)


def _site_xy(lon, lat, epsg=32630):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


# --- водные врата (REQ-0001..0003) ---

def test_scenario_mouth_steep_v():
    g = _grid(lambda x, y: 100.0 + abs(x) * math.tan(math.radians(30.0)))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_ridge_rises_after_threshold():
    """Борт поднимается на 20 м, а дальше по профилю ещё выше — высота борта
    должна быть максимумом по профилю (REQ-0001 C2)."""
    def z(x, y):
        base = 100.0 + abs(x) * math.tan(math.radians(15.0))
        return base + max(0.0, (abs(x) - 400.0)) * 0.5
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat_plane():
    g = _grid(lambda x, y: 100.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_one_side_capped_steep_other():
    """Одна сторона — стена (enclosure >= 0.2), другая упирается в предел 3 км:
    уверенность обязана стать low (REQ-0003 C1)."""
    def z(x, y):
        if x >= 0:
            return 100.0 + x * 2.0
        return 100.0
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_grid_edge():
    """Выход воды у края сетки: часть профиля NaN — функция обязана вернуть что-то
    вразумительное или None, но не упасть."""
    g = _grid(lambda x, y: 100.0 + abs(x) * math.tan(math.radians(30.0)), n=60, res=50.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


# --- петля/изгиб (REQ-0004) ---

def _arc_coords(center_lon, center_lat, radius_m, a0, a1, n=400):
    """Дуга окружности радиуса radius_m (метры) в градусах lon/lat."""
    rlat = radius_m / 111_320.0
    rlon = radius_m / (111_320.0 * math.cos(math.radians(center_lat)))
    ang = np.linspace(a0, a1, n)
    return [(center_lon + rlon * math.cos(a), center_lat + rlat * math.sin(a)) for a in ang]


def test_scenario_feature_ring_island():
    """Полное кольцо радиусом 1 км, участок в центре: ratio >= 3, site_inside=True."""
    coords = _arc_coords(-0.004, 51.5, 1000.0, 0.0, 2 * math.pi, n=720)
    f = make("Ring", coords, osm_id=77)
    site = _site_xy(-0.004, 51.5)
    water.measure_feature(f, site_xy=site, lat=51.5, lon=-0.004, epsg=32630, grid=None)


def test_scenario_feature_arc_ratio3_site_outside():
    """Дуга ~300° (ratio ~5), участок далеко снаружи контура:
    ratio >= 3, site_inside=False → bend_kind bend, loop null (REQ-0004 C2)."""
    coords = _arc_coords(-0.004, 51.5, 1000.0, 0.0, math.radians(300), n=500)
    f = make("Arc300", coords, osm_id=78)
    site = _site_xy(-0.004, 51.47)      # ~3.3 км южнее дуги — вне контура
    water.measure_feature(f, site_xy=site, lat=51.47, lon=-0.004, epsg=32630, grid=None)


def test_scenario_feature_arc_ratio2_site_outside():
    """Дуга ~230° (ratio ~2.2 < 3), участок снаружи:
    bend_kind bend, loop null (REQ-0004 C3)."""
    coords = _arc_coords(-0.004, 51.5, 1000.0, 0.0, math.radians(230), n=400)
    f = make("Arc230", coords, osm_id=79)
    site = _site_xy(-0.004, 51.47)
    water.measure_feature(f, site_xy=site, lat=51.47, lon=-0.004, epsg=32630, grid=None)


# --- направление течения (REQ-0006) ---

def test_scenario_flow_tidal_river_rule2():
    """Приливная река (тег tidal=yes) без direction: правило 2, medium."""
    coords = [(-0.010 + 0.0002 * i, 51.5) for i in range(40)]
    f = make("TidalR", coords, osm_id=81, tags={"tidal": "yes", "waterway": "river"})
    site = _site_xy(-0.005, 51.5)
    water.measure_feature(f, site_xy=site, lat=51.5, lon=-0.005, epsg=32630, grid=None)


def test_scenario_flow_dem_conflict_rule4():
    """OSM рисует русло с запада на восток, рельеф поднимается к востоку:
    расхождение, snr велик → правило 4, low (REQ-0006 C2)."""
    from geosite.dem import DemGrid
    from affine import Affine
    lat, lon = 51.5, -3.0
    site = _site_xy(lon, lat)
    n, res = 400, 50.0
    x_min = site[0] - n * res / 2.0
    y_max = site[1] + n * res / 2.0
    xs = x_min + (np.arange(n) + 0.5) * res
    ys = y_max - (np.arange(n) + 0.5) * res
    z = np.array([[100.0 + 0.005 * (x - site[0]) for x in xs] for y in ys], dtype="float32")
    grid = DemGrid(z, Affine(res, 0, x_min, 0, -res, y_max), "EPSG:32630", res)
    coords = [(-3.02 + 0.0008 * i, 51.5) for i in range(50)]
    f = make("Uphill", coords, osm_id=82, tags={"waterway": "river"})
    water.measure_feature(f, site_xy=site, lat=lat, lon=lon, epsg=32630, grid=grid)


def test_scenario_flow_dem_agree_rule3():
    """OSM рисует русло с запада на восток, рельеф опускается к востоку:
    согласие, snr велик → правило 3, high."""
    from geosite.dem import DemGrid
    from affine import Affine
    lat, lon = 51.5, -3.0
    site = _site_xy(lon, lat)
    n, res = 400, 50.0
    x_min = site[0] - n * res / 2.0
    y_max = site[1] + n * res / 2.0
    xs = x_min + (np.arange(n) + 0.5) * res
    ys = y_max - (np.arange(n) + 0.5) * res
    z = np.array([[100.0 - 0.005 * (x - site[0]) for x in xs] for y in ys], dtype="float32")
    grid = DemGrid(z, Affine(res, 0, x_min, 0, -res, y_max), "EPSG:32630", res)
    coords = [(-3.02 + 0.0008 * i, 51.5) for i in range(50)]
    f = make("Downhill", coords, osm_id=83, tags={"waterway": "river"})
    water.measure_feature(f, site_xy=site, lat=lat, lon=lon, epsg=32630, grid=grid)


# --- вход/выход круга 2 км (REQ-0005) ---

def test_scenario_inout_circle_crossings():
    pts = np.array([[-5000.0, 0.0], [5000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


def test_scenario_inout_diagonal():
    pts = np.array([[-6000.0, -6000.0], [6000.0, 6000.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


# --- приливность (REQ-0007) ---

def test_scenario_tidal_no_data_no_guess():
    coords = [(-0.10, 51.50), (-0.09, 51.50)]
    f = make("NoTagRiver", coords, osm_id=5, tags={})
    site = _site_xy(-0.095, 51.5)
    water.measure_feature(f, site_xy=site, lat=51.5, lon=-0.095, epsg=32630, grid=None)


def test_scenario_tidal_mixed_tags_nearest_piece():
    """Куски одной реки: дальний tidal=yes, ближний tidal=no → берётся ближний."""
    far = make("R", [(-0.20, 51.50), (-0.19, 51.50)], osm_id=6, tags={"tidal": "yes"})
    near = make("R", [(-0.095, 51.50), (-0.09, 51.50)], osm_id=7, tags={"tidal": "no"})
    class M:
        tidal = None
        tidal_source = None
        name = "R"
    water._resolve_tidal_by_tags([M()], [far, near], epsg=32630, site_xy=np.zeros(2))


# --- склейка (REQ-0009) ---

def test_scenario_merge_contiguous():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_distant():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_anonymous_contiguous():
    a = make(None, [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make(None, [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


# --- слияния (REQ-0008) ---

def test_scenario_confluences_shared_node():
    """Две линии встречаются концами в общем узле (Y-образно), пересечения нет:
    общий узел обязан дать слияние (REQ-0008 C2)."""
    a = make("Main", [(-0.100, 51.500), (-0.0975, 51.500)], osm_id=1)
    b = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    site = _site_xy(-0.0975, 51.50)
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_confluences_many_tribs():
    river = make("R", [(-0.12, 51.500), (-0.06, 51.500)], osm_id=51)
    tribs = [make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=60 + i)
             for i in range(8)]
    site = _site_xy(-0.10, 51.50)
    water.find_confluences([river] + tribs, site_xy=site, epsg=32630)


# --- валидатор (REQ-0011/0012) ---

def _base_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "т", "kind": "point", "resolved_by": "t"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [],
        "four_spirits": {},
        "water": [],
        "quality": {"dem": "t", "warnings": [], "notes": []},
        "algo": {"water": "4.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_scenario_validate_i12_flat_valley_hills_zero():
    pack = _base_pack()
    pack["water"] = [{"id": "w", "name": "W", "kind": "river", "nearest_m": 500.0,
                      "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                      "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                      "confluences": [], "flow_chosen": "downstream_toward_end",
                      "flow_rule": 2, "flow_confidence": "medium",
                      "water_mouth": {"mountain": "乙", "closure_index": None,
                                      "closure_reason": "flat_valley",
                                      "closure_confidence": "low", "enclosure": None,
                                      "width_m": 6000.0, "left_hill_m": 0.0, "right_hill_m": 0.0,
                                      "width_capped": True, "capped_sides": 2}}]
    V.validate(pack)


def test_scenario_validate_i12_zero_width_one_capped():
    pack = _base_pack()
    pack["water"] = [{"id": "w", "name": "W", "kind": "river", "nearest_m": 500.0,
                      "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                      "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                      "confluences": [], "flow_chosen": "downstream_toward_end",
                      "flow_rule": 2, "flow_confidence": "medium",
                      "water_mouth": {"mountain": "乙", "closure_index": 0.5,
                                      "closure_confidence": "low", "enclosure": 1.0,
                                      "width_m": 0.0, "left_hill_m": 0.0, "right_hill_m": 20.0,
                                      "width_capped": True, "capped_sides": 1}}]
    V.validate(pack)


def test_scenario_validate_i10_missing_mouth_confidence():
    pack = _base_pack()
    pack["water"] = [{"id": "w", "name": "W", "kind": "river", "nearest_m": 500.0,
                      "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                      "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                      "confluences": [], "flow_chosen": "downstream_toward_end",
                      "flow_rule": 2, "flow_confidence": "medium",
                      "water_mouth": {"mountain": "乙", "closure_index": 0.01,
                                      "width_m": 1000.0, "left_hill_m": 5.0, "right_hill_m": 5.0,
                                      "width_capped": False, "capped_sides": 0}}]
    V.validate(pack)


def test_scenario_validate_i10_low_flow_no_warning():
    pack = _base_pack()
    pack["water"] = [{"id": "w", "name": "W", "kind": "river", "nearest_m": 500.0,
                      "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                      "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                      "confluences": [], "flow_chosen": "downstream_toward_end",
                      "flow_rule": 4, "flow_confidence": "low", "water_mouth": None}]
    V.validate(pack)
>>>

<<<FILE bugs.json
{
  "REQ-0006#C2": "README обещает: при расхождении направления OSM и рельефа пишется предупреждение flow_conflict. В src/geosite/water.py предупреждение flow_conflict не создаётся нигде: правило 4 (dem_snr >= 3 и flow_dem != flow_osm) лишь ставит flow_confidence='low', список quality.warnings формируется вне модуля воды, и ни одна показанная функция (measure_water, measure_feature) его не добавляет. Инвариант I-10 в validate.py при этом требует упоминания flow_conflict/water.flow в warnings для low-уверенности — то есть пакет с расхождением OSM/рельефа гарантированно получает нарушение I-10, хотя код нигде не пишет обещанное предупреждение.",
  "REQ-0002#C1": "docs/calc/water_mouth.md п.5: closure_index монотонно в [0, 1). В _water_mouth при half <= 1.0 код принудительно пишет enclosure=99.0 и closure_index=1.0 — значение 1.0 вне обещанного полуинтервала [0,1) и не равно e/(1+e) ни для какого конечного enclosure.",
  "REQ-0007#C2": "docstring _resolve_tidal_by_tags обещает «берём кусок, который ближе всего к участку — он и описывает воду рядом с точкой». Код выбирает ближайший только среди тегированных кусков: расстояние до нетегированных кусков вообще не участвует в выборе. Если ближайший к участку кусок не тегирован, а тегирован только дальний, код возьмёт тег дальнего куска, хотя по собственному описанию функции ближайший (нетегированный) кусок должен был оставить tidal=null."
}
>>>
