<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 61445, "completion_tokens": 15665, "total_tokens": 77110, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01704925, "allowance": 0.01704925, "tokens": {"input": 61445, "output": 15665, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля русла признаётся петлёй только при выполнении всех трёх условий: ratio = длина по руслу / разрыв ≥ 3, накопленный поворот русла ≥ 180°, площадь кольца ≥ 0.05·gap². Иначе это изгиб (bend_kind: bend при ratio ≥ 1.5), а не петля.",
    "source": "README.md «Петля или изгиб», константы water.LOOP_MIN_RATIO / LOOP_MIN_TURN_DEG / LOOP_MIN_AREA_K (W2/R4)",
    "claims": [
      {"id": "C1", "text": "На кольце с перешейком (полный оборот, короткий разрыв ~перешеек) детектор возвращает петлю: is_loop истинно, ratio ≥ 3, поворот ≥ 180°, площадь кольца в долях gap² ≥ 0.05.",
       "expect": [{"match": {"event": "LOOP.CIRCLE", "detail.is_loop": {"eq": true}, "detail.ratio_gte3": {"eq": true}, "detail.turn_gte180": {"eq": true}, "detail.area_gte005": {"eq": true}}, "min": 1}]},
      {"id": "C2", "text": "На прямой линии (все точки коллинеарны) петли нет: детектор возвращает None.",
       "expect": [{"match": {"event": "LOOP.STRAIGHT", "detail.is_none": {"eq": true}}, "min": 1}]},
      {"id": "C3", "text": "На пологой синусоиде (разрывы велики, поворот и площадь малы) детектор не выдаёт is_loop=true.",
       "expect": [{"match": {"event": "LOOP.GENTLE", "detail.no_loop": {"eq": true}}, "min": 1}]},
      {"id": "C4", "text": "Пороги петли зафиксированы константами и равны 3.0 / 180.0 / 0.05.",
       "expect": [{"match": {"event": "LOOP.THRESHOLD", "detail.min_ratio": {"eq": 3.0}, "detail.min_turn": {"eq": 180.0}, "detail.min_area_k": {"eq": 0.05}}, "min": 1}]}
    ]
  },
  "REQ-0002": {
    "text": "Уверенность петли (E-021) берётся по худшему из трёх превышений порогов (ratio, turn, area): меньше 10% — low, до 30% — medium, дальше — high; margin — превышение в долях собственного порога.",
    "source": "water.loop_confidence docstring (E-021)",
    "claims": [
      {"id": "C1", "text": "Для любых входных значений уверенность совпадает с правилом худшего margin, а margins содержат ровно ключи ratio/turn/area.",
       "expect": [{"match": {"event": "LOOPCONF.RULE", "detail.ok": {"eq": true}}, "min": 3}]}
    ]
  },
  "REQ-0003": {
    "text": "Склейка линий по имени: «River X» и «The X» — один водоток (нормализованное имя); разные реки не склеиваются даже при касании; куски одной реки с разрывом больше max_gap_m остаются отдельными линиями; у каждого куска свой uid при общем key.",
    "source": "README.md «линии сначала склеиваются по имени», water.merge_by_name docstring, тесты test_alias_names_merge / test_merge_does_not_join_different_rivers / test_merge_gives_unique_uid_per_chunk",
    "claims": [
      {"id": "C1", "text": "«River Zed» и «The Zed», стыкующиеся концами, дают одну линию не меньше чем из двух кусков.",
       "expect": [{"match": {"event": "MERGE.ALIAS", "detail.one_line": {"eq": true}, "detail.ways_gte2": {"eq": true}}, "min": 1}]},
      {"id": "C2", "text": "Две разные реки, стыкующиеся концами, остаются двумя линиями.",
       "expect": [{"match": {"event": "MERGE.DIFF", "detail.two_lines": {"eq": true}}, "min": 1}]},
      {"id": "C3", "text": "Одноимённые куски с разрывом больше порога дают не меньше двух линий, и uid у всех линий различны.",
       "expect": [{"match": {"event": "MERGE.UIDS", "detail.at_least_two": {"eq": true}, "detail.uids_unique": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0004": {
    "text": "Теги склейки берутся у куска, ближайшего к участку (приливность и порядок — свойство места); без участка остаются только теги, совпадающие у всех кусков.",
    "source": "README.md «теги для приливности и порядка отрисовки берутся у куска, ближайшего к участку», water.merge_by_name",
    "claims": [
      {"id": "C1", "text": "При заданном участке склейка несёт tidal-тег ближайшего куска, а не любого другого.",
       "expect": [{"match": {"event": "MERGE.TAGS_NEAR", "detail.tidal_of_nearest": {"eq": true}}, "min": 1}]},
      {"id": "C2", "text": "Без участка тег, есть только у одного куска (tunnel), в склейку не попадает.",
       "expect": [{"match": {"event": "MERGE.TAGS_COMMON", "detail.tunnel_dropped": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0005": {
    "text": "Скрытая вода: труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска; у такой линии kind: culvert и visible: false; hidden_share — доля подземной длины по всем кускам.",
    "source": "README.md «Скрытая вода», water.measure_feature (E-012)",
    "claims": [
      {"id": "C1", "text": "Линия, идущая в трубе на 90% длины, получает kind culvert и visible false, хотя ближайший к участку кусок поверхностный.",
       "expect": [{"match": {"event": "WATER.CULVERT", "detail.kind_culvert": {"eq": true}, "detail.visible_false": {"eq": true}}, "min": 1}]},
      {"id": "C2", "text": "У видимой линии (hidden_share < 0.8) kind не culvert и visible истинно.",
       "expect": [{"match": {"event": "WATER.VISIBLE", "detail.ok": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0006": {
    "text": "Водные врата: ширина долины — до подъёма борта на 20 м, шаг 50 м, предел 3 км в каждую сторону; не найденный борт — capped_sides += 1 и ширина стороны 3 км; при capped_sides == 2 closure_index равен null с причиной flat_valley; enclosure = mean(hills)/(width/2); closure_index = enclosure/(1+enclosure); уверенность low при любом упоре или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md (пункты 1–7, «Предел замера и флаг width_capped»)",
    "claims": [
      {"id": "C1", "text": "V-образная долина со склонами 30°: closure_index не меньше 0.7, борта найдены (capped_sides 0, width_capped false).",
       "expect": [{"match": {"event": "MOUTH.V", "detail.closure_gte07": {"eq": true}, "detail.not_capped": {"eq": true}}, "min": 1}]},
      {"id": "C2", "text": "Плоскость: closure_index null, причина flat_valley, capped_sides 2.",
       "expect": [{"match": {"event": "MOUTH.FLAT", "detail.null_closure": {"eq": true}, "detail.reason_flat": {"eq": true}, "detail.capped2": {"eq": true}}, "min": 1}]},
      {"id": "C3", "text": "Формула closure_index = enclosure/(1+enclosure) соблюдается во всех замерах, где оба числа посчитаны.",
       "expect": [{"match": {"event": "MOUTH.FORMULA", "detail.ok": {"eq": true}}, "min": 1}]},
      {"id": "C4", "text": "Правило уверенности (low при упоре или enclosure<0.05, high при ≥0.2, иначе medium) соблюдается во всех замерах с числом.",
       "expect": [{"match": {"event": "MOUTH.CONF", "detail.ok": {"eq": true}}, "min": 2}]}
    ]
  },
  "REQ-0007": {
    "text": "Окно склейки/обрезки режет линию по границе круга точкой пересечения, а не по последнему узлу внутри: край куска лежит на радиусе окна.",
    "source": "water.clip_near docstring, тест test_clip_near_keeps_boundary_points",
    "claims": [
      {"id": "C1", "text": "У каждого куска, вырезанного из линии, выходящей за предел окна, оба конца лежат на радиусе окна (допуск 1 м).",
       "expect": [{"match": {"event": "CLIP.BOUNDARY", "detail.ok": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0008": {
    "text": "Слияния — только между линиями русла: контуры водоёмов (geom area) в них не участвуют; куски одной реки не «впадают» друг в друга; близкие точки одной пары схлопываются (50 м); на линию не больше max_per_line записей, отсортированных по расстоянию.",
    "source": "README.md «Слияния … только между руслами, контуры водоёмов не участвуют — E-017», water.find_confluences docstring",
    "claims": [
      {"id": "C1", "text": "Замкнутый контур водоёма, пересекающий линию русла, не порождает слияний.",
       "expect": [{"match": {"event": "CONF.AREA", "detail.no_area_partner": {"eq": true}}, "min": 1}]},
      {"id": "C2", "text": "Две почти совпадающие точки пересечения (зигзаг ~20 м) дают одно слияние, а записи каждой линии отсортированы по расстоянию и не превышают лимита.",
       "expect": [{"match": {"event": "CONF.DEDUPE", "detail.single": {"eq": true}, "detail.sorted": {"eq": true}, "detail.within_cap": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0009": {
    "text": "I-07b: совпадение гор входа и выхода у видимого русла объясняется причиной в самом объекте (петля / короткий кусок / касательная / вне круга выборки); при «вне круга выборки» горы, направление течения и уверенность не пишутся вовсе; любая другая причина понижает flow_confidence до low.",
    "source": "docs/calc/invariants.md I-07, water.measure_feature (E-020)",
    "claims": [
      {"id": "C1", "text": "Короткий кусок (0 < length_2km < 500 м) с одинаковыми горами получает причину «короткий кусок» и flow_confidence low.",
       "expect": [{"match": {"event": "WATER.I07B", "detail.reason": {"eq": "короткий кусок"}, "detail.conf_low": {"eq": true}}, "min": 1}]},
      {"id": "C2", "text": "Причина «вне круга выборки»: in_mountain, out_mountain, flow_chosen и flow_confidence равны null.",
       "expect": [{"match": {"event": "WATER.I07B", "detail.reason": {"eq": "вне круга выборки"}, "detail.mountains_null": {"eq": true}, "detail.flow_null": {"eq": true}}, "min": 1}]},
      {"id": "C3", "text": "У длинного куска (length_2km ≥ 500) с пологим входом (угол ≥ 30°) и одинаковыми горами причина не пишется — это нарушение I-07a, а не объяснённое совпадение.",
       "expect": [{"match": {"event": "WATER.I07B", "detail.reason": {"eq": null}, "detail.same_mountains": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0010": {
    "text": "Контур водоёма (geom area) не получает речных полей: ни входа/выхода, ни изгиба, ни петли, ни направления течения, ни врат — только поля водоёма (площадь, сторона).",
    "source": "water._measure_waterbody docstring (E-018), README «у них нет входа и выхода по смыслу»",
    "claims": [
      {"id": "C1", "text": "У замкнутого контура natural=water речные поля равны null, а площадь и сторона участка посчитаны.",
       "expect": [{"match": {"event": "WATER.AREA", "detail.no_river_fields": {"eq": true}, "detail.has_area": {"eq": true}, "detail.has_side": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0011": {
    "text": "Приливность: тег OSM tidal, иначе таблица известных границ, иначе null — без догадок; при наличии тега у кусков источник osm_tag, по таблице — known_limit.",
    "source": "README.md «Приливность», water.measure_feature / _resolve_tidal_by_tags",
    "claims": [
      {"id": "C1", "text": "Река без тега tidal и без записи в таблице остаётся tidal: null, источник не выдумывается.",
       "expect": [{"match": {"event": "WATER.TIDAL_NONE", "detail.tidal_null": {"eq": true}, "detail.no_source": {"eq": true}}, "min": 1}]},
      {"id": "C2", "text": "Река с тегом tidal=yes у кусков получает tidal: true и источник osm_tag.",
       "expect": [{"match": {"event": "WATER.TIDAL_TAG", "detail.tidal_true": {"eq": true}, "detail.source_osm": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0012": {
    "text": "Одна река — одна запись: записи группируются по имени и типу геометрии, остаётся кусок с наибольшим покрытием русла в радиусе участка (при равенстве — ближайший), число кусков пишется в pieces, hidden_share берётся максимальным по кускам.",
    "source": "water._one_entry_per_name docstring (E-014)",
    "claims": [
      {"id": "C1", "text": "Для каждой группы (имя|геометрия) в результате ровно одна запись, у неё pieces равен размеру группы, а hidden_share — максимум по группе.",
       "expect": [{"match": {"event": "ONEENTRY.RULE", "detail.ok": {"eq": true}}, "min": 1}]}
    ]
  },
  "REQ-0013": {
    "text": "I-07a: видимое русло ближе 3 км, не петля, length_2km_m ≥ 500, угол вход/выход ≥ 30° и одинаковые горы — нарушение I-07 в пакете; скрытая вода и контуры водоёмов из проверки исключены.",
    "source": "docs/calc/invariants.md I-07a",
    "claims": [
      {"id": "C1", "text": "Один и тот же испорченный пакет: при visible=true даёт нарушение I-07, при visible=false (подземная вода) — не даёт; оба факта в одной записи.",
       "expect": [{"match": {"event": "VALID.I07A", "detail.violation_when_visible": {"eq": true}, "detail.no_violation_hidden": {"eq": true}}, "min": 1}]}
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи в лог после вызовов функций geosite.water / geosite.validate."""

from __future__ import annotations

import math

from probe import emit


def _norm_name(name):
    """Нормализация имени водотока своим путём: без модулей проекта."""
    if not name:
        return None
    n = str(name).strip().lower()
    for prefix in ("river ", "река ", "the "):
        if n.startswith(prefix):
            n = n[len(prefix):]
    return n.split(";")[0].strip() or None


def _hav_m(a, b):
    """Расстояние между точками (lon, lat) в метрах, своя реализация."""
    lon1, lat1 = a
    lon2, lat2 = b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000.0 * math.asin(math.sqrt(h))


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    names = [_norm_name(f.name) for f in features]
    raw_names = [f.name for f in features]
    if len(features) == 2 and names[0] == names[1] and raw_names[0] != raw_names[1]:
        one = len(result) == 1
        ways = result[0].ways if result else 0
        emit("MERGE.ALIAS", req=["REQ-0003"],
             detail={"one_line": bool(one), "ways_gte2": bool(ways >= 2),
                     "names": sorted(raw_names)})
    if len(features) == 2 and names[0] != names[1]:
        emit("MERGE.DIFF", req=["REQ-0003"],
             detail={"two_lines": bool(len(result) == 2), "names": sorted(raw_names)})
    if names and len(set(n for n in names if n)) == 1 and len(features) >= 2:
        pieces = [f.coords for f in features]
        gaps = []
        for i in range(len(pieces)):
            for j in range(i + 1, len(pieces)):
                d = min(_hav_m(a, b) for a in (pieces[i][0], pieces[i][-1])
                        for b in (pieces[j][0], pieces[j][-1]))
                gaps.append(d)
        if gaps and max(gaps) > 150.0:
            uids = [m.uid for m in result]
            emit("MERGE.UIDS", req=["REQ-0003"],
                 detail={"at_least_two": bool(len(result) >= 2),
                         "uids_unique": bool(len(set(uids)) == len(uids) and uids),
                         "max_gap_m": round(max(gaps), 1)})
    near = args.get("near")
    if near is not None and len(features) == 2:
        lat0, lon0 = near
        dists = []
        for f in features:
            dists.append(min(_hav_m((c[0], c[1]), (lon0, lat0)) for c in f.coords))
        nearest = features[dists.index(min(dists))]
        want = (nearest.tags or {}).get("tidal")
        got = result[0].tags.get("tidal") if result else None
        emit("MERGE.TAGS_NEAR", req=["REQ-0004"],
             detail={"tidal_of_nearest": bool(got == want and want is not None),
                     "want": want})
    if near is None and len(features) == 2:
        only = features[0].tags.get("tunnel") is not None and features[1].tags.get("tunnel") is None
        got = result[0].tags.get("tunnel") if result else "x"
        emit("MERGE.TAGS_COMMON", req=["REQ-0004"],
             detail={"tunnel_dropped": bool(only and got is None)})


def prove_loop_confidence(args, result):
    margins, confidence = result
    if not isinstance(margins, dict) or set(margins) != {"ratio", "turn", "area"}:
        emit("LOOPCONF.RULE", req=["REQ-0002"], detail={"ok": False, "src": "shape"})
        return
    # правило сверяется с аргументами, если они дошли; иначе — с собственными margins,
    # которые сами определены как превышения над порогами 3 / 180 / 0.05
    ratio = args.get("ratio")
    turn = args.get("turn_deg")
    area_k = args.get("area_k")
    if ratio is not None and turn is not None and area_k is not None:
        want_margins = {"ratio": ratio / 3.0 - 1.0, "turn": turn / 180.0 - 1.0,
                        "area": area_k / 0.05 - 1.0}
        worst = min(want_margins.values())
        ok = all(abs(margins[k] - round(v, 3)) < 2e-3 for k, v in want_margins.items())
    else:
        worst = min(margins.values())
        ok = True
    want = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    ok = bool(ok and confidence == want)
    emit("LOOPCONF.RULE", req=["REQ-0002"],
         detail={"ok": ok, "confidence": confidence, "worst": round(worst, 4)})


def prove__detect_loop(args, result):
    # пороги петли — константы модуля; снимаем их значения рядом с каждым замером
    from geosite import water as _w
    emit("LOOP.THRESHOLD", req=["REQ-0001"],
         detail={"min_ratio": float(_w.LOOP_MIN_RATIO),
                 "min_turn": float(_w.LOOP_MIN_TURN_DEG),
                 "min_area_k": float(_w.LOOP_MIN_AREA_K)})
    pts = args.get("pts")
    if pts is None or len(pts) < 3:
        return
    pts = [[float(x), float(y)] for x, y in pts]
    ax, ay = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
    collinear = all(abs((p[0] - pts[0][0]) * ay - (p[1] - pts[0][1]) * ax) < 1e-6 for p in pts)
    if collinear:
        emit("LOOP.STRAIGHT", req=["REQ-0001"], detail={"is_none": bool(result is None)})
        return
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    ds = [math.hypot(p[0] - cx, p[1] - cy) for p in pts]
    mean_d = sum(ds) / len(ds)
    # кольцо: не меньше 90% точек лежат на одной окружности (перешеек выпадает)
    on_circle = sum(1 for d in ds if abs(d - mean_d) <= 0.05 * mean_d) / len(ds) >= 0.9
    if on_circle:
        is_loop = bool(result and result.get("is_loop") is True)
        emit("LOOP.CIRCLE", req=["REQ-0001"],
             detail={"is_loop": is_loop,
                     "ratio_gte3": bool(result and result.get("ratio", 0) >= 3.0),
                     "turn_gte180": bool(result and result.get("turn_deg", 0) >= 180.0),
                     "area_gte005": bool(result and result.get("area_k", 0) >= 0.05),
                     "ratio": (result or {}).get("ratio")})
        return
    span_x = max(p[0] for p in pts) - min(p[0] for p in pts)
    span_y = max(p[1] for p in pts) - min(p[1] for p in pts)
    if span_x > 5 * span_y:
        no_loop = bool(result is None or result.get("is_loop") is not True)
        emit("LOOP.GENTLE", req=["REQ-0001"],
             detail={"no_loop": no_loop, "ratio": (result or {}).get("ratio")})


def prove__water_mouth(args, result):
    if not result:
        return
    grid = args.get("grid")
    data = getattr(grid, "data", None)
    flat = data is not None and float(data.max()) == float(data.min())
    if flat:
        emit("MOUTH.FLAT", req=["REQ-0006"],
             detail={"null_closure": bool(result.get("closure_index") is None),
                     "reason_flat": bool(result.get("closure_reason") == "flat_valley"),
                     "capped2": bool(result.get("capped_sides") == 2)})
    elif result.get("capped_sides") == 0 and result.get("closure_index") is not None:
        emit("MOUTH.V", req=["REQ-0006"],
             detail={"closure_gte07": bool(result["closure_index"] >= 0.7),
                     "not_capped": bool(result.get("width_capped") is False),
                     "closure": result["closure_index"]})
    enc, ci = result.get("enclosure"), result.get("closure_index")
    if enc is not None and ci is not None:
        emit("MOUTH.FORMULA", req=["REQ-0006"],
             detail={"ok": bool(abs(ci - round(enc / (1.0 + enc), 3)) < 1e-9),
                     "enclosure": enc})
    capped = result.get("capped_sides") or 0
    if enc is not None or capped > 0:
        want = "low" if (capped > 0 or (enc is not None and enc < 0.05)) else \
               ("high" if (enc or 0.0) >= 0.2 else "medium")
        emit("MOUTH.CONF", req=["REQ-0006"],
             detail={"ok": bool(result.get("closure_confidence") == want),
                     "want": want})


def prove_clip_near(args, result):
    pts = args.get("pts")
    limit = args.get("limit_m")
    if pts is None or not result:
        return
    dmax = max(math.hypot(float(p[0]), float(p[1])) for p in pts)
    if dmax <= limit:
        return
    ok = all(abs(math.hypot(float(p[0][0]), float(p[0][1])) - limit) < 1.0
             and abs(math.hypot(float(p[-1][0]), float(p[-1][1])) - limit) < 1.0
             for p in result)
    emit("CLIP.BOUNDARY", req=["REQ-0007"],
         detail={"ok": bool(ok), "limit_m": float(limit)})


def prove_find_confluences(args, result):
    features = args.get("features") or []
    area_labels = set()
    for f in features:
        if getattr(f, "geom", "line") == "area":
            area_labels.add(f.name or f"osm-{f.osm_type}-{f.osm_id}")
    if area_labels:
        bad = any(item.get("with") in area_labels
                  for items in result.values() for item in items)
        emit("CONF.AREA", req=["REQ-0008"], detail={"no_area_partner": bool(not bad)})
    cap = args.get("max_per_line", 5)
    ok = True
    counts = []
    for items in result.values():
        counts.append(len(items))
        if items != sorted(items, key=lambda it: it["dist_m"]) or len(items) > cap:
            ok = False
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                if a["with"] == b["with"] and abs(a["dist_m"] - b["dist_m"]) <= 50.0:
                    ok = False
    if result:
        emit("CONF.DEDUPE", req=["REQ-0008"],
             detail={"single": bool(min(counts) == 1), "sorted": bool(ok),
                     "within_cap": bool(ok), "counts": sorted(counts)})


def prove_measure_feature(args, result):
    if result is None:
        return
    share = result.hidden_share
    if result.geom == "area":
        no_river = all(getattr(result, k) is None for k in
                       ("in_mountain", "out_mountain", "bend", "bend_kind", "loop",
                        "water_mouth", "flow_chosen", "flow_rule", "tidal"))
        emit("WATER.AREA", req=["REQ-0010"],
             detail={"no_river_fields": bool(no_river),
                     "has_area": bool(result.area_m2 is not None),
                     "has_side": bool(result.nearest_azimuth_deg is not None
                                      and result.nearest_mountain is not None)})
        return
    if share is not None and share >= 0.8:
        emit("WATER.CULVERT", req=["REQ-0005"],
             detail={"kind_culvert": bool(result.kind == "culvert"),
                     "visible_false": bool(result.visible is False),
                     "share": share})
    if share is not None and share < 0.8:
        emit("WATER.VISIBLE", req=["REQ-0005"],
             detail={"ok": bool(result.kind != "culvert" and result.visible is True),
                     "share": share})
    if result.tidal is None and result.tidal_source is None:
        emit("WATER.TIDAL_NONE", req=["REQ-0011"],
             detail={"tidal_null": True, "no_source": True, "name": result.name})
    if result.tidal is True and result.tidal_source == "osm_tag":
        emit("WATER.TIDAL_TAG", req=["REQ-0011"],
             detail={"tidal_true": True, "source_osm": True, "name": result.name})
    # I-07b: причина пишется в самом объекте; после «вне круга выборки» горы и flow
    # обнулены, поэтому различаем случаи по same_mountain_reason, а не по горам
    reason = result.same_mountain_reason
    if reason == "вне круга выборки":
        emit("WATER.I07B", req=["REQ-0009"],
             detail={"reason": reason,
                     "mountains_null": bool(result.in_mountain is None
                                            and result.out_mountain is None),
                     "flow_null": bool(result.flow_chosen is None
                                       and result.flow_confidence is None),
                     "conf_low": False, "name": result.name})
    elif reason:
        emit("WATER.I07B", req=["REQ-0009"],
             detail={"reason": reason,
                     "mountains_null": bool(result.in_mountain is None),
                     "flow_null": False,
                     "conf_low": bool(result.flow_confidence == "low"),
                     "name": result.name})
    elif result.in_mountain and result.in_mountain == result.out_mountain:
        # совпадение без причины: по I-07a это нарушение, а не объяснённое совпадение
        emit("WATER.I07B", req=["REQ-0009"],
             detail={"reason": None, "same_mountains": True,
                     "length_2km_m": result.length_2km_m,
                     "crossing_angle_deg": result.crossing_angle_deg,
                     "name": result.name})


def prove__one_entry_per_name(args, result):
    metrics = args.get("metrics") or []
    groups = {}
    for m in metrics:
        key = f"{_norm_name(m.name) or m.id}|{m.geom}"
        groups.setdefault(key, []).append(m)
    got = {}
    for m in result:
        key = f"{_norm_name(m.name) or m.id}|{m.geom}"
        got.setdefault(key, []).append(m)
    ok = set(got) == set(groups) and all(len(v) == 1 for v in got.values())
    if ok:
        for key, items in got.items():
            m = items[0]
            src = groups[key]
            if m.pieces != len(src):
                ok = False
            shares = [x.hidden_share for x in src if x.hidden_share is not None]
            if shares and m.hidden_share != max(shares):
                ok = False
    emit("ONEENTRY.RULE", req=["REQ-0012"],
         detail={"ok": bool(ok), "groups": len(groups)})


def prove_validate(args, result):
    pack = args.get("pack") or {}
    water = (pack.get("water") or [None])[0]
    if not water:
        return
    codes = {v["code"] for v in result}
    visible = water.get("visible")
    same = bool(water.get("in_mountain") and water.get("in_mountain") == water.get("out_mountain"))
    length = water.get("length_2km_m")
    angle = water.get("crossing_angle_deg")
    long_course = (isinstance(length, (int, float)) and length >= 500
                   and isinstance(angle, (int, float)) and angle >= 30
                   and water.get("geom", "line") == "line")
    if same and long_course and visible is True:
        # оба факта в одной записи: тот же пакет с visible=false не должен давать нарушение
        pack2 = {**pack, "water": [{**water, "visible": False}]}
        codes2 = {v["code"] for v in V_validate(pack2)}
        emit("VALID.I07A", req=["REQ-0013"],
             detail={"violation_when_visible": bool("I-07" in codes),
                     "no_violation_hidden": bool("I-07" not in codes2),
                     "length_2km_m": length})
    elif same and long_course and visible is False:
        emit("VALID.I07A", req=["REQ-0013"],
             detail={"violation_when_visible": None,
                     "no_violation_hidden": bool("I-07" not in codes),
                     "length_2km_m": length})


def V_validate(pack):
    """Повторный вызов валидатора своим путём — через публичную функцию модуля."""
    from geosite.validate import validate as _v
    return _v(pack)


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove__detect_loop,
    "geosite.water:_water_mouth": prove__water_mouth,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_one_entry_per_name": prove__one_entry_per_name,
    "geosite.validate:validate": prove_validate,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для проферов: функции только вызывают код, без assert."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import validate as V
from geosite.water import (Feature, _detect_loop, _one_entry_per_name, _water_mouth,
                           clip_near, find_confluences, loop_confidence,
                           measure_feature, merge_by_name)


def _feat(name, coords, kind="river", tags=None, osm_id=1, geom="line"):
    closed = len(coords) > 3 and coords[0] == coords[-1]
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, closed, geom)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _metrics(name, n, *, nearest=100.0, hidden=None, geom="line"):
    from geosite.water import WaterMetrics
    out = []
    for i in range(n):
        out.append(WaterMetrics(
            id=f"osm-{name}-{i}", name=name, kind="river", order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=None, confluences=[],
            water_mouth=None, outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
            flow_agree=None, flow_chosen=None, flow_rule=None, flow_confidence=None,
            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
            tidal=None, tidal_source=None, source="osm", hidden_share=hidden, geom=geom,
            coords=[(0.0, 51.5), (0.001, 51.5)]))
    return out


def test_scenario_merge_alias():
    a = _feat("River Zed", [(0.00, 51.50), (0.001, 51.50)], osm_id=1)
    b = _feat("The Zed", [(0.0011, 51.50), (0.002, 51.50)], osm_id=2)
    merge_by_name([a, b])


def test_scenario_merge_diff_names():
    a = _feat("AlphaQ", [(0.00, 51.50), (0.001, 51.50)], osm_id=1)
    b = _feat("BetaQ", [(0.0011, 51.50), (0.002, 51.50)], osm_id=2)
    merge_by_name([a, b])


def test_scenario_merge_uids():
    a = _feat("FarQ", [(0.00, 51.50), (0.001, 51.50)], osm_id=1)
    b = _feat("FarQ", [(0.05, 51.50), (0.051, 51.50)], osm_id=2)
    merge_by_name([a, b])


def test_scenario_merge_tags():
    near_tidal = _feat("TagQ", [(0.00, 51.50), (0.001, 51.50)],
                       tags={"waterway": "river", "tidal": "yes"}, osm_id=1)
    far_dry = _feat("TagQ", [(0.0011, 51.50), (0.002, 51.50)],
                    tags={"waterway": "river", "tidal": "no"}, osm_id=2)
    merge_by_name([near_tidal, far_dry], near=(51.50, 0.00))
    open_part = _feat("ComQ", [(0.00, 51.50), (0.001, 51.50)],
                      tags={"waterway": "river", "tidal": "yes"}, osm_id=3)
    culvert = _feat("ComQ", [(0.0011, 51.50), (0.002, 51.50)],
                    tags={"waterway": "river", "tidal": "yes", "tunnel": "culvert"}, osm_id=4)
    merge_by_name([open_part, culvert])


def test_scenario_loop_confidence():
    # по границам всех трёх зон уверенности: low / medium / high
    loop_confidence(3.05, 185.0, 0.06)      # worst ~1.7% -> low
    loop_confidence(3.6, 200.0, 0.07)       # worst ~13% -> medium
    loop_confidence(6.0, 270.0, 0.20)       # worst 50% -> high
    loop_confidence(4.0, 190.0, 0.06)       # worst ~5.6% -> low
    loop_confidence(9.0, 350.0, 0.40)       # worst ~94% -> high


def test_scenario_loop_shapes():
    # кольцо с перешейком: полный оборот, короткий разрыв — это петля по правилу
    # (замкнутая окружность без перешейка петлёй не считается: ratio = дуга/хорда < 3)
    radius, neck, step = 1200.0, 250.0, 6.0
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius * math.sin(a), radius * (1 - math.cos(a))))
        angle += step
    pts.append((neck / 2, -neck / 2))
    _detect_loop(np.array(pts))
    # прямая
    _detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)], dtype=float))
    # пологая волна
    x = np.linspace(0, 20000, 400)
    _detect_loop(np.column_stack([x - 10000, 300 * np.sin(x / 2000)]))


def test_scenario_mouth():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    v = (100.0 + np.abs(xx) * math.tan(math.radians(30.0))).astype("float32")
    g = DemGrid(v, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    center = np.array([n * res / 2, n * res / 2])
    _water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    _water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_clip():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    clip_near(pts, 12000.0)


def test_scenario_confluences():
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))
    a = _feat("ConfA", [(-0.005, 51.50), (0.005, 51.50)], osm_id=11)
    b = _feat("ConfB", [(0.0, 51.495), (0.0, 51.505)], osm_id=22)
    find_confluences([a, b], site_xy=site, epsg=epsg)
    # контур водоёма поверх линии: слияния быть не должно
    ring = [(0.0, 51.499), (0.004, 51.499), (0.004, 51.501), (0.0, 51.501), (0.0, 51.499)]
    area = _feat("PondQ", ring, kind="lake", tags={"natural": "water"}, osm_id=33, geom="area")
    c = _feat("ConfC", [(-0.005, 51.50), (0.005, 51.50)], osm_id=44)
    find_confluences([area, c], site_xy=site, epsg=epsg)


def test_scenario_measure_culvert():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))
    covered = _feat("CulvQ", [(0.0, 51.50), (0.001, 51.50)],
                    tags={"tunnel": "culvert"}, osm_id=1)
    open_part = _feat("CulvQ", [(0.0011, 51.50), (0.002, 51.50)], osm_id=2)
    merged = merge_by_name([covered, open_part])
    measure_feature(merged[0], site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=None)
    visible = _feat("VisQ", [(0.0, 51.50), (0.002, 51.50)], osm_id=3)
    m = merge_by_name([visible])
    measure_feature(m[0], site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=None)


def test_scenario_measure_area():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))
    ring = [(0.0, 51.499), (0.004, 51.499), (0.004, 51.501), (0.0, 51.501), (0.0, 51.499)]
    area = _feat("PondQ", ring, kind="lake", tags={"natural": "water"}, osm_id=9, geom="area")
    merged = merge_by_name([area])
    measure_feature(merged[0], site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=None)


def test_scenario_measure_off_circle():
    """Русло проходит в ~3 км от участка: в круге 2 км его нет вовсе (вне круга выборки).

    Линия короткая и касательная, поэтому концы падают в одну гору, но длины русла
    внутри круга 2 км — ноль метров.
    """
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 51.50))
    lat_n = 51.50 + 3000.0 / 111320.0          # ~3 км к северу
    far = _feat("FarLineQ", [(-0.005, lat_n), (0.005, lat_n)], osm_id=7)
    merged = merge_by_name([far])
    measure_feature(merged[0], site_xy=site, lat=51.50, lon=0.0, epsg=32630, grid=None)


def test_scenario_one_entry():
    _one_entry_per_name(_metrics("GrpQ", 3, hidden=0.1) + _metrics("GrpQ", 2, hidden=0.9))


def test_scenario_validate_i07a():
    def base():
        return {
            "schema": "site_pack/1",
            "query": {"input": "t", "kind": "point", "resolved_by": "test"},
            "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point",
                     "utm_epsg": 32630},
            "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                            "sitting_mountain": "子", "source": "model",
                            "confidence": "low", "near_boundary": False},
            "chart_year": {"value": 2026, "source": "current_year"},
            "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                         "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0,
                                    "mean_rel_elev_m": 2.0, "horizon_deg": 0.5,
                                    "hill_share": 0.2, "water_share": None, "peaks": []}]}],
            "four_spirits": {"back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                             "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                             "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                             "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                             "left_vs_right": 1.0},
            "water": [{"id": "osm-A-river", "name": "A", "kind": "river",
                       "nearest_m": 500.0, "in_mountain": "坤", "out_mountain": "坤",
                       "bend": "outer", "crossings_2km": 2, "crossing_angle_deg": 90.0,
                       "length_2km_m": 800.0, "visible": True, "geom": "line",
                       "loop": None, "confluences": [],
                       "flow_chosen": "downstream_toward_end", "flow_rule": 1,
                       "flow_confidence": "high", "water_mouth": None}],
            "quality": {"dem": "test", "warnings": [], "notes": []},
            "algo": dict(V.CODE_VERSIONS),
            "attribution": [],
        }

    pack = base()
    V.validate(pack)
    pack["water"][0]["visible"] = False
    V.validate(pack)
>>>

<<<FILE bugs.json
{}
>>>

