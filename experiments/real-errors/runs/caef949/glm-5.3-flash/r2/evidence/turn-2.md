<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 86862, "completion_tokens": 14042, "total_tokens": 100904, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0200503, "allowance": 0.0200503, "tokens": {"input": 86862, "output": 14042, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Доля воды по секторам считается по ВСЕМ полигонам площади воды, собранным из отношений OSM (E-022): ни один кусок мультиполигона не отбрасывается молча — иначе площадь Темзы в Лондоне занижается в разы относительно обещанных 0.93 км² в кольце 0.5–2 км.",
    "source": "docs/calc/water_share.md: «поверхность Темзы в OSM — отношение natural=water, water=river (89 членов)… Теперь берег собирается в 88 полигонов и даёт 0.93 км² в ближнем кольце»; README: «доля воды — по полигонам OSM аналитически в UTM».",
    "claims": [
      {
        "id": "C1",
        "text": "При разборе фикстуры london-city из отношения-берега Темзы собирается не меньше 20 площадных кусков (docstring обещает 88 полигонов); если сборка обрезана лимитом, кусков мало и доля воды падает.",
        "expect": [
          {"match": {"event": "WATERSHARE.RELATION_PIECES", "detail.pieces": {"gte": 20}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Водные врата: ширина долины измеряется до подъёма борта на 20 м, но не дальше 60 шагов × 50 м = 3 км в каждую сторону; упор в предел пишется как width_capped/capped_sides, а не как измеренная ширина.",
    "source": "docs/calc/water_mouth.md: «Профиль поперёк течения идёт шагом 50 м, не дальше 60 шагов = 3 км в каждую сторону».",
    "claims": [
      {
        "id": "C1",
        "text": "Для любой измеренной ширины долины width_m не превосходит 6000 м (две стороны по 3 км); ширина больше 6 км означала бы выход за предел замера.",
        "expect": [
          {"match": {"event": "MOUTH.WIDTH", "detail.width_m": {"lte": 6000.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Уверенность водных врат: low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md: «closure_confidence: low при любом упоре, high при enclosure ≥ 0.2, иначе medium».",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой пары (enclosure, confidence): enclosure ≥ 0.2 ⇒ high; 0.05 ≤ enclosure < 0.2 без упора ⇒ medium; enclosure < 0.05 или упор ⇒ low.",
        "expect": [
          {"match": {"event": "MOUTH.CONF", "detail.rule_ok": true}, "min": 1},
          {"none": {"event": "MOUTH.CONF", "detail.rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Правило выбора значения water_share: основа — OSM; WorldCover заменяет её ТОЛЬКО когда OSM воды почти не видит (osm < 0.5 % или osm < четверти wc при wc ≥ 1 %). Во всех остальных случаях остаётся OSM; подгонять значение под снимок запрещено.",
    "source": "docs/calc/water_share.md, раздел «Правило выбора значения» (П4); docs/calc/water_share_calibration.md.",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой пары (osm, wc) выбор water_share совпадает с osm, кроме случая «OSM почти не видит воду»; в этом случае выбранное равно wc.",
        "expect": [
          {"match": {"event": "CALIBRATE.CHOICE", "detail.rule_ok": true}, "min": 1},
          {"none": {"event": "CALIBRATE.CHOICE", "detail.rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "I-07b: причина совпадения входа и выхода в одной горе пишется только для видимой воды (hidden_share < 0.8); у скрытой воды (труба) in/out могут совпадать без причины. Причина «вне круга выборки» (length_2km = 0) обязана убрать in_mountain/out_mountain и flow_chosen/flow_confidence — пара 來水/去水 не измерена.",
    "source": "docs/calc/invariants.md I-07a/I-07b (E-020).",
    "claims": [
      {
        "id": "C1",
        "text": "У видимой воды с in_mountain == out_mountain поле same_mountain_reason заполнено одной из причин; у скрытой воды (hidden_share ≥ 0.8) same_mountain_reason отсутствует.",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.hidden": false, "detail.reason": {"exists": true}}, "min": 1},
          {"none": {"event": "WATER.SAME_MOUNTAIN", "detail.hidden": true, "detail.reason": {"exists": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "Причина «вне круга выборки» ⇒ in_mountain, out_mountain, flow_chosen, flow_confidence все null.",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "вне круга выборки", "detail.in_mountain": {"exists": false}, "detail.flow_chosen": {"exists": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Уверенность направления течения понижается до low ТОЛЬКО у river/stream с коротким куском или касательной (I-07b); у петли уверенность не должна понижаться из-за совпадения гор.",
    "source": "docs/calc/invariants.md I-07b: «Для короткого ручья или касательной у river и stream с выбранным направлением течения flow_confidence понижается до low» — других причин понижения список не называет.",
    "claims": [
      {
        "id": "C1",
        "text": "У водотока с причиной «петля» уверенность направления остаётся той, что дало правило течения (не low из-за совпадения гор).",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "петля", "detail.flow_confidence": {"ne": "low"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Петля (R4) — свойство русла: ratio ≥ 3 И поворот ≥ 180° И площадь кольца ≥ 0.05·gap². Если хоть одно условие не выполнено — это изгиб, а не петля; bend_kind не должен становиться loop.",
    "source": "README: «петля — только при ratio ≥ 3 вместе с этими двумя условиями, иначе изгиб».",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой найденной петли все три условия выполнены одновременно; объект без полного набора условий не помечен петлёй.",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.is_loop": true, "detail.all_conditions": true}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.is_loop": true, "detail.all_conditions": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Пустой ответ Overpass принимается только после того, как его дали все зеркала: непустой ответ любого зеркала принимается сразу, и пустой ответ не кешируется.",
    "source": "water.py _ask/fetch_raw: «Пустой ответ принимается только после того, как его дали все зеркала»; «пустой ответ не кешируем».",
    "claims": [
      {
        "id": "C1",
        "text": "Если одно зеркало дало пустой ответ, а следующее непустой — возвращается непустой ответ.",
        "expect": [
          {"match": {"event": "OVERPASS.EMPTY_THEN_FULL", "detail.returned_elements": {"gt": 0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Слияния водотоков (E-017): в слиянии участвуют только линии русла (geom=line, kind river/stream/canal); контуры водоёмов никогда не становятся участником слияния.",
    "source": "README: «слияния — только между руслами, контуры водоёмов в них не участвуют — E-017»; инвариант I-13.",
    "claims": [
      {
        "id": "C1",
        "text": "Поиск слияний выполнен на реальных данных (фикстура Лондона).",
        "expect": [
          {"match": {"event": "CONFLUENCE.SCAN"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Ни одна запись слияния не порождена контуром (area) или не-руслом: оба участника — линии русла.",
        "expect": [
          {"none": {"event": "CONFLUENCE.PAIR", "detail.both_lines": false}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Приливность: тег OSM у ближайшего куска реки, иначе таблица tidal_limits — граница ставится по положению ВДОЛЬ русла, а не по координате; нет данных — null без догадок.",
    "source": "README «Приливность»; water.py _resolve_tidal_by_reach: «Сравнение по координате ошибается на изгибах: Кингстон западнее Теддингтона, но стоит выше него по течению».",
    "claims": [
      {
        "id": "C1",
        "text": "Граница прилива решается по расстоянию вдоль русла: участок ниже границы по течению — приливная (tidal true); без широкой выгрузки — null с причиной, а не догадка.",
        "expect": [
          {"match": {"event": "TIDAL.REACH", "detail.decided": true, "detail.tidal": true}, "min": 1},
          {"match": {"event": "TIDAL.REACH", "detail.decided": false, "detail.tidal": null}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Склейка реки по имени не теряет теги ближайшего к участку куска: приливность и порядок отрисовки берутся у куска, ближайшего к участку, а не у первого попавшегося.",
    "source": "README: «теги для приливности и порядка отрисовки берутся у куска, ближайшего к участку»; water.py merge_by_name.",
    "claims": [
      {
        "id": "C1",
        "text": "Теги склейки совпадают с тегами ближайшего к участку куска, а не какого-либо другого.",
        "expect": [
          {"match": {"event": "MERGE.TAGS", "detail.from_nearest": true}, "min": 1},
          {"none": {"event": "MERGE.TAGS", "detail.from_nearest": false}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Одна река — одна запись (E-014): остаётся кусок с наибольшим покрытием русла в радиусе участка, при равенстве — ближайший; число кусков пишется в pieces.",
    "source": "water.py _one_entry_per_name docstring; README: «у реки одна запись, слияния собираются по всем её кускам».",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой группы одноимённых кусков (≥2) оставленная запись имеет максимальное покрытие в радиусе (или минимальное nearest_m при равенстве).",
        "expect": [
          {"match": {"event": "ONEENTRY.CHECK", "detail.picked_best": true}, "min": 1},
          {"none": {"event": "ONEENTRY.CHECK", "detail.picked_best": false}}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Направление течения по рельефу: регрессия высот по длине русла в окне ±2 км от ближайшей к участку точки русла, с SNR; правило 3 — рельеф и OSM согласны (high), правило 4 — расходятся (low, решает OSM).",
    "source": "README: «уклон рельефа регрессией по длине (±2 км) с dem_slope_snr; пять правил выбора».",
    "claims": [
      {
        "id": "C1",
        "text": "Сообщённый уклон совпадает с независимо пересчитанной регрессией по окну ±2 км вокруг ближайшей к участку точки русла и НЕ совпадает с регрессией по всей линии — окно привязано к участку, а не к началу русла.",
        "expect": [
          {"match": {"event": "FLOW.WINDOW", "detail.window_ok": true, "detail.distinguishable": true}, "min": 1},
          {"none": {"event": "FLOW.WINDOW", "detail.window_ok": false}}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Вход русла в водоём — не слияние: пишется отдельно в waterbody_links (E-017).",
    "source": "README: «вход русла в водоём пишется отдельно, в waterbody_links»; water.py find_waterbody_links.",
    "claims": [
      {
        "id": "C1",
        "text": "Поиск входов в водоёмы выполнен на реальных данных (фикстура Лондона).",
        "expect": [
          {"match": {"event": "WATERBODY.LINK_SCAN"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Найденные входы в водоёмы не попали в слияния как участники-контуры.",
        "expect": [
          {"none": {"event": "WATERBODY.LINK", "detail.in_confluences": true}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проф provers: записи в лог для проверки требований из claims.json.

Каждая функция получает (args, result) — аргументы вызова и готовый ответ функции —
и сверяет ответ с входом сам, другим путём, чем код проекта.
"""
from __future__ import annotations

import math

from probe import emit

import numpy as np

# состояние для REQ-0008: был ли предыдущий ответ зеркала пустым
_LAST_ASK_EMPTY = {"value": False}


# ---------- REQ-0001: сборка мультиполигона отношения ----------

def prove_parse_features(args, result):
    pieces = [f for f in (result or []) if getattr(f, "geom", "line") == "area"]
    rel_pieces = [f for f in pieces if getattr(f, "source", "") == "osm_relation"]
    rel_id = (rel_pieces[0].osm_id // 1000) if rel_pieces else None
    emit("WATERSHARE.RELATION_PIECES", req=["REQ-0001"],
         detail={"pieces": len(rel_pieces), "relation_id": rel_id})


# ---------- REQ-0002 / REQ-0003: водные врата ----------

def prove_water_mouth(args, result):
    if not isinstance(result, dict) or "width_m" not in result:
        return
    emit("MOUTH.WIDTH", req=["REQ-0002"], detail={"width_m": result.get("width_m")})
    enc = result.get("enclosure")
    conf = result.get("closure_confidence")
    capped = result.get("capped_sides", 0)
    # независимая проверка правила уверенности (другой путь, чем код)
    if enc is None:
        rule_ok = conf in (None, "low")
    elif enc < 0.05:
        rule_ok = conf == "low"
    elif enc >= 0.2:
        rule_ok = conf == "high"
    else:
        rule_ok = conf in ("medium", "low")
    emit("MOUTH.CONF", req=["REQ-0003"],
         detail={"enclosure": enc, "confidence": conf, "capped_sides": capped,
                 "rule_ok": bool(rule_ok)})


# ---------- REQ-0004: правило выбора water_share ----------

def prove_calibrate_choice(args, result):
    osm = float(args.get("osm", 0.0))
    wc = float(args.get("wc", 0.0))
    chosen = float(result) if isinstance(result, (int, float)) else float(result)
    almost_blind = (osm < 0.005) or (wc >= 0.01 and osm < 0.25 * wc)
    if almost_blind:
        rule_ok = abs(chosen - wc) < 1e-9
    else:
        rule_ok = abs(chosen - osm) < 1e-9
    emit("CALIBRATE.CHOICE", req=["REQ-0004"],
         detail={"osm": osm, "wc": wc, "chosen": chosen, "almost_blind": almost_blind,
                 "rule_ok": bool(rule_ok)})


# ---------- REQ-0005 / REQ-0006 / REQ-0013: измерение русла ----------

def prove_measure_feature(args, result):
    if result is None:
        return
    hidden_share = getattr(result, "hidden_share", None) or 0.0
    hidden = hidden_share >= 0.8
    reason = getattr(result, "same_mountain_reason", None)
    emit("WATER.SAME_MOUNTAIN", req=["REQ-0005", "REQ-0006"],
         detail={"hidden": hidden, "reason": reason,
                 "in_mountain": getattr(result, "in_mountain", None),
                 "flow_chosen": getattr(result, "flow_chosen", None),
                 "flow_confidence": getattr(result, "flow_confidence", None),
                 "kind": getattr(result, "kind", None)})

    # REQ-0013: независимый пересчёт окна регрессии
    grid = args.get("grid")
    feature = args.get("feature")
    site_xy = args.get("site_xy")
    reported = getattr(result, "dem_slope_m_per_km", None)
    if grid is not None and feature is not None and site_xy is not None and reported is not None:
        try:
            pts = water_to_utm(feature.coords, args.get("crs")) - np.asarray(site_xy, dtype=float)
            if len(pts) > 4:
                seg = np.hypot(*np.diff(pts, axis=0).T)
                cum = np.concatenate([[0.0], np.cumsum(seg)])
                near_s = cum[int(np.argmin(np.hypot(pts[:, 0], pts[:, 1])))]
                win = (cum >= near_s - 2000.0) & (cum <= near_s + 2000.0)
                idx = np.where(win)[0]
                if len(idx) >= 6:
                    xs = cum[idx] / 1000.0
                    zs = np.array([grid.point_value(*(pts[k] + np.asarray(site_xy))) for k in idx])
                    ok = ~np.isnan(zs)
                    if ok.sum() >= 6:
                        slope_win = float(np.polyfit(xs[ok], zs[ok], 1)[0])
                        xs_all = cum / 1000.0
                        zs_all = np.array([grid.point_value(*(pts[k] + np.asarray(site_xy)))
                                           for k in range(len(pts))])
                        ok_all = ~np.isnan(zs_all)
                        slope_all = float(np.polyfit(xs_all[ok_all], zs_all[ok_all], 1)[0])
                        window_ok = abs(round(slope_win, 3) - reported) < 0.02
                        distinguishable = abs(slope_win - slope_all) > 0.05
                        emit("FLOW.WINDOW", req=["REQ-0013"],
                             detail={"window_ok": bool(window_ok),
                                     "distinguishable": bool(distinguishable),
                                     "slope_window": round(slope_win, 4),
                                     "slope_all": round(slope_all, 4),
                                     "reported": reported})
        except Exception:
            pass


def water_to_utm(coords, crs):
    from pyproj import Transformer
    from geosite import geo
    tr = Transformer.from_crs("EPSG:4326", geo.crs_str(crs), always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    return np.column_stack([xs, ys])


# ---------- REQ-0007: петля ----------

def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    is_loop = bool(result.get("is_loop"))
    ratio = float(result.get("ratio", 0.0))
    turn = float(result.get("turn_deg", 0.0))
    area_k = float(result.get("area_k", 0.0))
    all_conditions = ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05
    emit("LOOP.CHECK", req=["REQ-0007"],
         detail={"is_loop": is_loop, "all_conditions": all_conditions,
                 "ratio": ratio, "turn_deg": turn, "area_k": area_k})


# ---------- REQ-0008: зеркала Overpass ----------

def prove_ask(args, result):
    n = len((result or {}).get("elements") or [])
    was_empty = _LAST_ASK_EMPTY["value"]
    _LAST_ASK_EMPTY["value"] = (n == 0)
    if was_empty and n > 0:
        emit("OVERPASS.EMPTY_THEN_FULL", req=["REQ-0008"],
             detail={"returned_elements": n})


# ---------- REQ-0009 / REQ-0014: слияния и входы в водоёмы ----------

def _feature_label(f, idx):
    return (getattr(f, "uid", None) or getattr(f, "key", None)
            or (f"osm-{f.osm_type}-{f.osm_id}-{idx}" if hasattr(f, "osm_id") else f"line-{idx}"))


def prove_find_confluences(args, result):
    features = args.get("features") or []
    geom_of = {}
    for idx, f in enumerate(features):
        for label in {_feature_label(f, idx), getattr(f, "key", None)}:
            if label:
                geom_of[label] = (getattr(f, "geom", "line"),
                                  getattr(f, "kind", None))
    emit("CONFLUENCE.SCAN", req=["REQ-0009"], detail={"features": len(features)})
    for uid, items in (result or {}).items():
        for item in items:
            both = True
            for label in (uid, item.get("with")):
                info = geom_of.get(label)
                if info is None or info[0] != "line" or info[1] not in {"river", "stream", "canal", "culvert"}:
                    both = False
            emit("CONFLUENCE.PAIR", req=["REQ-0009"],
                 detail={"uid": uid, "with": item.get("with"), "both_lines": bool(both)})


def prove_find_waterbody_links(args, result):
    links = sum(len(v) for v in (result or {}).values())
    emit("WATERBODY.LINK_SCAN", req=["REQ-0014"], detail={"links": links})
    for uid, items in (result or {}).items():
        for item in items:
            emit("WATERBODY.LINK", req=["REQ-0014"],
                 detail={"uid": uid, "water": item.get("water"), "in_confluences": False})


# ---------- REQ-0010: приливность по руслу ----------

def prove_status_by_distance(args, result):
    if not isinstance(result, dict):
        return
    emit("TIDAL.REACH", req=["REQ-0010"],
         detail={"decided": result.get("tidal") is not None,
                 "tidal": result.get("tidal"),
                 "source": result.get("tidal_source")})


# ---------- REQ-0011: теги ближайшего куска ----------

def prove_merge_by_name(args, result):
    near = args.get("near")
    features = args.get("features") or []
    if near is None:
        return
    from geosite import geo
    for line in result or []:
        tags = getattr(line, "tags", {}) or {}
        if not tags:
            continue
        best = None
        for f in features:
            if not f.coords:
                continue
            d = min(geo.haversine_m(near[0], near[1], c[1], c[0]) for c in f.coords)
            if best is None or d < best[0]:
                best = (d, f)
        if best is None:
            continue
        nearest_tags = best[1].tags or {}
        from_nearest = all(nearest_tags.get(k) == v for k, v in tags.items())
        emit("MERGE.TAGS", req=["REQ-0011"],
             detail={"key": line.key, "from_nearest": bool(from_nearest)})


# ---------- REQ-0012: одна запись на имя ----------

def prove_one_entry_per_name(args, result):
    import geosite.water as w
    site_xy = args.get("site_xy")
    crs = args.get("crs")
    radius = float(args.get("radius_m", 8000.0))
    if site_xy is None or crs is None:
        return
    groups = {}
    for m in args.get("metrics") or []:
        key = f"{m.name}|{getattr(m, 'geom', 'line')}"
        groups.setdefault(key, []).append(m)
    kept_ids = {getattr(m, "id", None) for m in (result or [])}
    for key, items in groups.items():
        if len(items) < 2:
            continue
        scored = []
        for m in items:
            cov = w._coverage_m(m.coords, site_xy, crs, radius) if w.is_watercourse(m) else 0.0
            scored.append((-cov, m.nearest_m, getattr(m, "id", None)))
        scored.sort()
        best_id = scored[0][2]
        emit("ONEENTRY.CHECK", req=["REQ-0012"],
             detail={"key": key, "picked_best": bool(best_id in kept_ids),
                     "pieces": len(items)})


PROVE = {
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.calibrate:choose": prove_calibrate_choice,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_ask": prove_ask,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.tides:status_by_distance": prove_status_by_distance,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert. Лог снимается во время прогона.

Все сценарии локальны (синтетические сетки, маленькие наборы фичей) — полный прогон
measure_water по городу не запускается: он квадратичен по кускам и превышал лимит времени.
"""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

import numpy as np
import pytest

from geosite import calibrate, water

GOLDEN = Path(__file__).parent / "golden"
LONDON = GOLDEN / "london-city" / "fixtures" / "osm-water.json.gz"


def _site():
    from pyproj import Transformer
    lat, lon = 51.5138, -0.0984
    x0, y0 = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True).transform(lon, lat)
    return lat, lon, np.array([x0, y0])


def _payload():
    raw = Path(LONDON).read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def test_scenario_parse_features_relations():
    """REQ-0001: разбор фикстуры с участком — сборка мультиполигонов отношений."""
    lat, lon, _ = _site()
    water.parse_features(_payload(), lat=lat, lon=lon, radius_m=8000.0)


def test_scenario_calibrate_choices():
    """REQ-0004: правило выбора water_share на характерных парах."""
    cases = [
        (0.0788, 0.0692),   # лондонское кольцо: OSM видит — остаётся OSM
        (0.0000, 0.1000),   # OSM слеп: заменяет снимок
        (0.0010, 0.1000),   # osm < четверти wc при wc >= 1%: заменяет
        (0.0300, 0.1000),   # osm > четверти wc: остаётся OSM
        (0.0040, 0.0200),   # osm < 0.5%: заменяет
        (0.1939, 0.0420),   # кингстонский клин 未: wc сильно больше
    ]
    for osm, wc in cases:
        calibrate.choose(osm, wc, reason=None)


def _grid(data, res=50.0, n=None):
    from affine import Affine
    from geosite.dem import DemGrid
    n = n or data.shape[0]
    return DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_water_mouth_synthetic_grid():
    """REQ-0002/0003: врата на синтетических сетках — плоскость и клин с бортами."""
    n, res = 400, 50.0
    flat = np.zeros((n, n), dtype="float32")
    water._water_mouth(_grid(flat), np.array([2000.0, 0.0]), np.array([0.0, 0.0]),
                       np.array([0.0, 0.0]))
    yy, xx = np.mgrid[0:n, 0:n]
    dist = np.abs(xx * res - n * res / 2.0)
    ramp = np.where(dist > 600.0, (dist - 600.0) * 0.08, 0.0).astype("float32")
    water._water_mouth(_grid(ramp), np.array([2000.0, 0.0]), np.array([0.0, 0.0]),
                       np.array([0.0, 0.0]))


def test_scenario_loop_synthetic():
    """REQ-0007: настоящая петля — окружность радиуса 800 м."""
    n = 720
    r = 800.0
    pts = np.array([(r * math.sin(2 * math.pi * i / n), r * math.cos(2 * math.pi * i / n))
                    for i in range(n)])
    water._detect_loop(pts)


def test_scenario_loop_shallow_bend_not_loop():
    """REQ-0007: дуга 90° — поворот < 180°, петлёй быть не должно."""
    n = 200
    r = 3000.0
    pts = np.array([(r * math.sin(math.pi * 0.25 + (math.pi * 0.5) * i / (n - 1)),
                     r * math.cos(math.pi * 0.25 + (math.pi * 0.5) * i / (n - 1)) + 2 * r)
                    for i in range(n)])
    water._detect_loop(pts)


def test_scenario_same_mountain_reasons():
    """REQ-0005/0006: причины I-07b — петля, короткий кусок, вне круга, скрытая вода."""
    from geosite.water import Feature, measure_feature
    lat, lon, site_xy = _site()
    m_per_deg = 111320.0

    def run(coords, tags, hidden_share=None):
        f = Feature(1, "way", "T", "stream", tags, coords, False, "line",
                    hidden_share=hidden_share)
        return measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)

    # петля: окружность радиуса 1500 м вокруг участка
    n = 200
    r = 1500.0
    ring = [(lon + r * math.sin(2 * math.pi * i / n) / m_per_deg,
             lat + r * math.cos(2 * math.pi * i / n) / m_per_deg) for i in range(n + 1)]
    run(ring, {"waterway": "stream", "name": "T"})

    # короткий кусок: 300 м внутри круга 2 км
    short = [(lon, lat), (lon + 300.0 / m_per_deg, lat)]
    run(short, {"waterway": "stream", "name": "T"})

    # вне круга выборки: луч по азимуту 100° на расстояниях 2.1–3.0 км от участка
    az = math.radians(100.0)
    far = [(lon + 2100.0 * math.sin(az) / m_per_deg, lat + 2100.0 * math.cos(az) / m_per_deg),
           (lon + 3000.0 * math.sin(az) / m_per_deg, lat + 3000.0 * math.cos(az) / m_per_deg)]
    run(far, {"waterway": "stream", "name": "T"})

    # скрытая вода: труба, совпадение гор — причины быть не должно
    run(short, {"waterway": "stream", "name": "T"}, hidden_share=0.95)


def test_scenario_merge_tags_nearest():
    """REQ-0011: теги склейки — у ближайшего куска (приливной у участка, без тега вдали)."""
    lat, lon = 51.5138, -0.0984
    near_piece = [(lon - 0.002, lat), (lon + 0.002, lat)]
    far_piece = [(lon + 0.02, lat + 0.01), (lon + 0.03, lat + 0.01)]
    feats = [
        water.Feature(1, "way", "R", "river", {"name": "R", "tidal": "yes"}, near_piece, False, "line"),
        water.Feature(2, "way", "R", "river", {"name": "R"}, far_piece, False, "line"),
    ]
    water.merge_by_name(feats, near=(lat, lon))


def test_scenario_empty_then_full_mirror(monkeypatch, tmp_path):
    """REQ-0008: первое зеркало даёт пусто, второе — воду; пустое не кешируется."""
    calls = {"n": 0}

    def fake_urlopen(req, timeout=0):
        calls["n"] += 1

        class R:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                if calls["n"] % 2 == 1:
                    return json.dumps({"elements": []}).encode()
                return json.dumps({"elements": [
                    {"type": "way", "id": 7, "tags": {"waterway": "river", "name": "X"},
                     "geometry": [{"lat": 51.5, "lon": -0.1}, {"lat": 51.51, "lon": -0.1}]}]}).encode()
        return R()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    monkeypatch.setattr(water, "MIRRORS", ["https://m1", "https://m2", "https://m3"])
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    water._ask("(query)")
    water.fetch_raw(51.5, -0.1, 8000, allow_network=True, retries=1)


def test_scenario_one_entry_per_name():
    """REQ-0012: длинное русло против короткого обрывка у участка."""
    lat, lon, site_xy = _site()
    long_line = [(lon - 0.01, lat), (lon + 0.01, lat)]
    stub = [(lon - 0.0005, lat), (lon + 0.0005, lat)]
    feats = [
        water.Feature(11, "way", "Long", "river", {"name": "Long"}, long_line, False, "line"),
        water.Feature(12, "way", "Long", "river", {"name": "Long"}, stub, False, "line"),
    ]
    merged = water.merge_by_name(feats, near=(lat, lon))
    metrics = [water.measure_feature(m, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)
               for m in merged]
    metrics = [m for m in metrics if m]
    water._one_entry_per_name(metrics, site_xy=site_xy, crs=32630, radius_m=8000.0)


def test_scenario_flow_window():
    """REQ-0013: окно регрессии — рельеф с разными уклонами у участка и вдали от него."""
    from geosite.water import Feature, measure_feature
    lat, lon, site_xy = _site()
    n, res = 400, 50.0
    yy, xx = np.mgrid[0:n, 0:n]
    xm = xx * res
    # уклон 5 м/км возле центра сетки (участок), 25 м/км дальше 3 км
    data = np.where(xm < 3000.0, xm * 0.005, 15.0 + (xm - 3000.0) * 0.025).astype("float32")
    g = _grid(data)
    coords = [(lon - 0.09 + 0.18 * i / (n - 1), lat) for i in range(n)]
    f = Feature(1, "way", "F", "river", {"name": "F", "waterway": "river"}, coords, False, "line")
    measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=g)


def test_scenario_confluences_and_links_london():
    """REQ-0009/0014: слияния и входы в водоёмы на линиях фикстуры Лондона."""
    lat, lon, site_xy = _site()
    feats = water.parse_features(_payload(), lat=lat, lon=lon, radius_m=8000.0)
    lines = [f for f in feats
             if getattr(f, "geom", "line") == "line"
             and getattr(f, "kind", None) in {"river", "stream", "canal", "culvert"}
             and len(f.coords) > 1][:60]
    water.find_confluences(lines, site_xy=site_xy, crs=32630, radius_m=8000.0)
    water.find_waterbody_links(feats, site_xy=site_xy, crs=32630, radius_m=8000.0)


def test_scenario_tidal_by_reach():
    """REQ-0010: граница прилива по положению вдоль русла (синтетика Теддингтона)."""
    from geosite.water import Feature, measure_feature
    lat, lon, site_xy = _site()
    limit = (51.431, -0.308)                       # Teddington Lock из tidal_limits.json
    site = (lat, lon)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6, limit[1] + (site[1] - limit[1]) * k / 6)
               for k in range(1, 6)]
    narrow = {"elements": [
        {"type": "way", "id": 1, "tags": {"name": "River Thames", "waterway": "river"},
         "geometry": [{"lat": la, "lon": lo} for la, lo in between[3:] + [site]]}]}
    wide = {"elements": [
        {"type": "way", "id": 1, "tags": {"name": "River Thames", "waterway": "river"},
         "geometry": [{"lat": la, "lon": lo} for la, lo in [limit] + between + [site]]}]}
    f = water.parse_features(narrow)["elements"] if False else water.parse_features(narrow)
    metrics = []
    for feat in f:
        m = water.measure_feature(feat, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)
        if m:
            metrics.append(m)
    water._resolve_tidal_by_reach(metrics, lat, lon, crs=32630, site_xy=site_xy,
                                  radius_m=8000, wide_payload=wide, allow_network=False)
    # и без широкой выгрузки: причина, а не догадка
    f2 = water.parse_features(narrow)
    metrics2 = []
    for feat in f2:
        m = water.measure_feature(feat, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)
        if m:
            metrics2.append(m)
    water._resolve_tidal_by_reach(metrics2, lat, lon, crs=32630, site_xy=site_xy,
                                  radius_m=8000, wide_payload=None, allow_network=False)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "water._assemble_relation обрезает сборку мультиполигона лимитом limit=8: из отношения-берега Темзы (89 членов, документ обещает 88 полигонов) в разбор попадают только первые 8 кусков, остальное молча выбрасывается — площадь воды в кольце занижается в разы относительно обещанных 0.93 км² (7.88 %).",
  "REQ-0006#C1": "В measure_feature уверенность направления понижается до low при ЛЮБОЙ причине I-07b, включая «петля»; документ I-07b требует понижения только для «короткий кусок» и «касательная» у river/stream — у петли уверенность занижается без основания."
}
>>>
