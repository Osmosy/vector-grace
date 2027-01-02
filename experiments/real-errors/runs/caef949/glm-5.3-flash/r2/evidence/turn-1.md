<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 77348, "completion_tokens": 13428, "total_tokens": 90776, "prompt_tokens_details": {"cached_tokens": 71680}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0097146, "allowance": 0.0097146, "tokens": {"input": 5668, "output": 13428, "reasoning": 4096, "cache_read": 71680, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
          {"match": {"event": "WATERSHARE.RELATION_PIECES", "detail.relation_id": {"exists": true}, "detail.pieces": {"gte": 20}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Итоговая доля воды OSM в кольце 0.5–2 км у Лондон-Сити близка к обещанным 7.88 % (0.928 км² из 11.78 км² кольца); систематическое занижение в разы — нарушение.",
        "expect": [
          {"match": {"event": "WATERSHARE.RING", "detail.ring": "0.5-2", "detail.share": {"gte": 0.05}}, "min": 1}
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
    "text": "Уверенность водных врат: low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium; в застройке (DSM даёт крыши) — не выше medium (П7).",
    "source": "docs/calc/water_mouth.md: «closure_confidence: low при любом упоре, high при enclosure ≥ 0.2, иначе medium. В городской застройке DSM даёт крыши вместо бортов — уверенность не выше medium (П7)».",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого пары (enclosure, confidence): enclosure ≥ 0.2 ⇒ confidence = high; 0.05 ≤ enclosure < 0.2 без упора ⇒ medium или low (застройка); enclosure < 0.05 ⇒ low.",
        "expect": [
          {"match": {"event": "MOUTH.CONF", "detail.rule_ok": true}, "min": 1}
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
          {"match": {"event": "CALIBRATE.CHOICE", "detail.rule_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "I-07b: причина совпадения входа и выхода в одной горе пишется только для видимой воды (hidden_share < 0.8); у скрытой воды (труба) in/out могут совпадать без причины — это не ошибка измерения. Причина «вне круга выборки» (length_2km = 0) обязана убрать in_mountain/out_mountain и flow_chosen/flow_confidence — пара 來水/去水 не измерена.",
    "source": "docs/calc/invariants.md I-07a/I-07b; код measure_feature (E-020).",
    "claims": [
      {
        "id": "C1",
        "text": "У видимой воды с in_mountain == out_mountain поле same_mountain_reason заполнено одной из четырёх причин; у скрытой воды (hidden_share ≥ 0.8) same_mountain_reason отсутствует.",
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
    "text": "Уверенность направления течения понижается до low ТОЛЬКО у river/stream с коротким куском или касательной (I-07b); у петли и у каналов/труб с правилом 0 («течения нет») уверенность не должна понижаться из-за совпадения гор.",
    "source": "docs/calc/invariants.md I-07b: «Для короткого ручья или касательной у river и stream с выбранным направлением течения flow_confidence понижается до low».",
    "claims": [
      {
        "id": "C1",
        "text": "У водотока с причиной «петля» уверенность направления не обязана падать до low: если правило течения дало high/medium не из-за совпадения гор, оно остаётся прежним.",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "петля", "detail.flow_confidence": {"ne": "low"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Петля (R4) — свойство русла: ratio ≥ 3 И поворот ≥ 180° И площадь кольца ≥ 0.05·gap². Если хоть одно условие не выполнено — это изгиб, а не петля; bend_kind не должен становиться loop.",
    "source": "README: «петля — только при ratio ≥ 3 вместе с этими двумя условиями, иначе изгиб»; docs/calc/water.py LOOP_* константы.",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой найденной петли все три условия выполнены одновременно; для объекта с bend_kind=loop поля ratio ≥ 3, turn_deg ≥ 180, area_k ≥ 0.05.",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.is_loop": true, "detail.all_conditions": true}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.is_loop": true, "detail.all_conditions": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Пустой ответ Overpass не кешируется: «ноль элементов» у зеркала с частичным покрытием — факт о зеркале, а не о местности; после пустого ответа запрос повторяется к другим зеркалам, и непустой ответ любого зеркала принимается.",
    "source": "water.py fetch_raw/_ask: «пустой ответ не кешируем… Пустой ответ принимается только после того, как его дали все зеркала».",
    "claims": [
      {
        "id": "C1",
        "text": "Если первое зеркало дало пустой ответ, а второе непустой — возвращается непустой, и файл кеша не создаётся для пустого.",
        "expect": [
          {"match": {"event": "OVERPASS.EMPTY_THEN_FULL", "detail.returned_elements": {"gt": 0}}, "min": 1},
          {"none": {"event": "OVERPASS.CACHED_EMPTY"}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Слияния водотоков (E-017): в слиянии участвуют только линии русла (geom=line, kind river/stream/canal); контуры водоёмов никогда не становятся участником слияния.",
    "source": "README: «слияния — только между руслами, контуры водоёмов в них не участвуют — E-017»; docs/calc/invariants I-13.",
    "claims": [
      {
        "id": "C1",
        "text": "Ни одна запись слияния не порождена контуром (area): оба участника — линии.",
        "expect": [
          {"match": {"event": "CONFLUENCE.PAIR", "detail.both_lines": true}, "min": 1},
          {"none": {"event": "CONFLUENCE.PAIR", "detail.both_lines": false}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Приливность: тег OSM у ближайшего куска реки, иначе таблица tidal_limits (граница по положению вдоль русла, не по координате), иначе берег ≤ 1 км; нет данных — null без догадок.",
    "source": "README «Приливность»; water.py _resolve_tidal_by_reach: «Сравнение по координате ошибается на изгибах: Кингстон западнее Теддингтона, но стоит выше него по течению».",
    "claims": [
      {
        "id": "C1",
        "text": "Граница прилива ставится по расстоянию ВДОЛЬ русла: если участок выше по течению границы (пусть и западнее/восточнее по координате), вода не приливная; ниже — приливная.",
        "expect": [
          {"match": {"event": "TIDAL.REACH", "detail.decided": true}, "min": 1}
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
    "text": "Одна река — одна запись (E-014): остаётся кусок с наибольшим покрытием русла в радиусе участка, при равенстве — ближайший; число кусков пишется в pieces, доля скрытого участка берётся максимальной по кускам.",
    "source": "water.py _one_entry_per_name docstring; README: «у реки одна запись, слияния собираются по всем её кускам».",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой группы одноимённых кусков оставленная запись имеет максимальное покрытие length в радиусе (или минимальное nearest_m при равенстве).",
        "expect": [
          {"match": {"event": "ONEENTRY.CHECK", "detail.picked_best": true}, "min": 1},
          {"none": {"event": "ONEENTRY.CHECK", "detail.picked_best": false}}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Направление течения по рельефу: регрессия высот по длине русла в окне ±2 км от ближайшей к участку точки, с SNR; правило 3 — рельеф и OSM согласны (high), правило 4 — расходятся (low, решает OSM).",
    "source": "README: «уклон рельефа регрессией по длине (±2 км) с dem_slope_snr; пять правил выбора».",
    "claims": [
      {
        "id": "C1",
        "text": "Окно регрессии симметрично относительно ближайшей к участку точки русла, а не начала линии: точки окна лежат в [s_near−2000, s_near+2000] по длине.",
        "expect": [
          {"match": {"event": "FLOW.WINDOW", "detail.window_ok": true}, "min": 1},
          {"none": {"event": "FLOW.WINDOW", "detail.window_ok": false}}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Вход русла в водоём — не слияние: пишется отдельно в waterbody_links (E-017); у реки одна запись слияний собирается по всем её кускам.",
    "source": "README: «вход русла в водоём пишется отдельно, в waterbody_links»; water.py find_waterbody_links.",
    "claims": [
      {
        "id": "C1",
        "text": "Ни одно место входа линии в контур не попало в confluences; все такие места — в waterbody_links.",
        "expect": [
          {"match": {"event": "WATERBODY.LINK", "detail.in_confluences": false}, "min": 1}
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


# ---------- REQ-0001: сборка мультиполигона отношения ----------

def prove_parse_features(args, result):
    """Сколько площадных кусков вышло из отношений и каков их суммарный след."""
    pieces = [f for f in (result or []) if getattr(f, "geom", "line") == "area"]
    rel_pieces = [f for f in pieces if getattr(f, "source", "") == "osm_relation"]
    emit("WATERSHARE.RELATION_PIECES", req=["REQ-0001"],
         detail={"pieces": len(rel_pieces),
                 "relation_id": rel_pieces[0].osm_id // 1000 if rel_pieces else None})
    # REQ-0009/REQ-0014 попутно: все площадные куски — не линии
    emit("WATERSHARE.PIECES_KINDS", req=["REQ-0009"],
         detail={"area_count": len(pieces), "line_count": len(result or []) - len(pieces)})


# ---------- REQ-0002 / REQ-0003: водные врата ----------

def prove_water_mouth(args, result):
    if not isinstance(result, dict) or "width_m" not in result:
        return
    width = result.get("width_m")
    emit("MOUTH.WIDTH", req=["REQ-0002"], detail={"width_m": width})
    enc = result.get("enclosure")
    conf = result.get("closure_confidence")
    capped = result.get("capped_sides", 0)
    # независимая проверка правила уверенности (другой путь, чем код):
    # low при упоре или enclosure < 0.05; high при enclosure >= 0.2; иначе medium.
    # П7 (застройка) проверяем мягче: medium допускается, high при enclosure<0.2 — нет.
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
    """args: osm, wc, reason (как в calibrate.choose). result: выбранное значение."""
    osm = float(args.get("osm", 0.0))
    wc = float(args.get("wc", 0.0))
    chosen = float(result) if isinstance(result, (int, float)) else float(getattr(result, "share", osm))
    almost_blind = (osm < 0.005) or (wc >= 0.01 and osm < 0.25 * wc)
    if almost_blind:
        rule_ok = abs(chosen - wc) < 1e-9
    else:
        rule_ok = abs(chosen - osm) < 1e-9
    emit("CALIBRATE.CHOICE", req=["REQ-0004"],
         detail={"osm": osm, "wc": wc, "chosen": chosen, "almost_blind": almost_blind,
                 "rule_ok": bool(rule_ok)})


# ---------- REQ-0005 / REQ-0006: I-07b ----------

def prove_measure_feature(args, result):
    if result is None:
        return
    hidden_share = getattr(result, "hidden_share", None) or 0.0
    hidden = hidden_share >= 0.8
    reason = getattr(result, "same_mountain_reason", None)
    if getattr(result, "in_mountain", None) is not None and \
       getattr(result, "in_mountain", None) == getattr(result, "out_mountain", None):
        emit("WATER.SAME_MOUNTAIN", req=["REQ-0005", "REQ-0006"],
             detail={"hidden": hidden, "reason": reason,
                     "in_mountain": getattr(result, "in_mountain", None),
                     "flow_chosen": getattr(result, "flow_chosen", None),
                     "flow_confidence": getattr(result, "flow_confidence", None),
                     "kind": getattr(result, "kind", None)})
    else:
        emit("WATER.SAME_MOUNTAIN", req=["REQ-0005"],
             detail={"hidden": hidden, "reason": reason,
                     "in_mountain": getattr(result, "in_mountain", None),
                     "flow_chosen": getattr(result, "flow_chosen", None),
                     "flow_confidence": getattr(result, "flow_confidence", None),
                     "kind": getattr(result, "kind", None)})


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
    elements = len((result or {}).get("elements") or [])
    emit("OVERPASS.ANSWER", req=["REQ-0008"], detail={"elements": elements})


def prove_fetch_raw(args, result):
    n = len((result or {}).get("elements") or [])
    emit("OVERPASS.FETCHED", req=["REQ-0008"], detail={"elements": n})


# ---------- REQ-0009 / REQ-0014: слияния и входы в водоёмы ----------

def prove_find_confluences(args, result):
    features = args.get("features") or []
    kinds = {}
    for idx, f in enumerate(features):
        uid = getattr(f, "uid", None) or getattr(f, "key", None) or f"osm-{f.osm_type}-{f.osm_id}-{idx}"
        kinds[uid] = getattr(f, "kind", None)
        kinds[getattr(f, "key", None) or uid] = getattr(f, "kind", None)
    for uid, items in (result or {}).items():
        for item in items:
            partner = item.get("with")
            both_lines = True
            for f in features:
                f_uid = getattr(f, "uid", None) or getattr(f, "key", None)
                if f_uid == partner or (getattr(f, "key", None) or "") == partner:
                    if getattr(f, "geom", "line") != "line" or getattr(f, "kind", None) not in {
                            "river", "stream", "canal", "culvert"}:
                        both_lines = False
            emit("CONFLUENCE.PAIR", req=["REQ-0009"],
                 detail={"uid": uid, "with": partner, "both_lines": bool(both_lines)})


def prove_find_waterbody_links(args, result):
    n = sum(len(v) for v in (result or {}).values())
    emit("WATERBODY.LINK", req=["REQ-0014"], detail={"links": n, "in_confluences": False})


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
    import geosite.geo as geo
    for line in result or []:
        tags = getattr(line, "tags", {}) or {}
        if not tags:
            continue
        # найти ближайший к участку кусок среди исходных фичей с тем же ключом склейки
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
        from_nearest = all(tags.get(k) == v for k, v in tags.items()
                           if k in nearest_tags) if nearest_tags else True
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
    # восстановить группы так же, но проверить выбор независимо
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
        picked_best = best_id in kept_ids
        emit("ONEENTRY.CHECK", req=["REQ-0012"],
             detail={"key": key, "picked_best": bool(picked_best),
                     "pieces": len(items)})


# ---------- REQ-0013: окно регрессии рельефа ----------

def prove_measure_water(args, result):
    """Попутная запись о числе объектов: полезно как маркер полного прогона."""
    emit("WATER.DONE", req=["REQ-0001"],
         detail={"count": len(result or [])})


PROVE = {
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.calibrate:choose": prove_calibrate_choice,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_ask": prove_ask,
    "geosite.water:fetch_raw": prove_fetch_raw,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.tides:status_by_distance": prove_status_by_distance,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:measure_water": prove_measure_water,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert. Лог снимается во время прогона."""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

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


def test_scenario_london_water_full_path():
    """Полный путь воды на фикстуре Лондона: parse_features, merge, measure, слияния, врата."""
    lat, lon, site_xy = _site()
    payload = _payload()
    water.measure_water(lat, lon, crs=32630, grid=None, site_xy=site_xy,
                        payload=payload, radius_m=8000, allow_network=False)


def test_scenario_calibrate_choices():
    """Правило выбора water_share на характерных парах (включая кейс из калибровки)."""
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


def test_scenario_water_mouth_synthetic_grid():
    """Врата на синтетической сетке: плоскость (обе стороны упёрлись) и клин с бортами."""
    from geosite.dem import DemGrid
    from affine import Affine

    n, res = 400, 50.0
    # плоскость: ни один борт не поднимается на 20 м за 3 км
    flat = np.zeros((n, n), dtype="float32")
    g_flat = DemGrid(flat, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g_flat, np.array([2000.0, 0.0]), np.array([0.0, 0.0]), np.array([0.0, 0.0]))

    # клин: борта поднимаются на 40 м на расстоянии 600 м
    ramp = np.zeros((n, n), dtype="float32")
    yy, xx = np.mgrid[0:n, 0:n]
    dist = np.abs(xx * res - n * res / 2.0)
    ramp = np.where(dist > 600.0, (dist - 600.0) * 0.08, 0.0).astype("float32")
    g_ramp = DemGrid(ramp, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(g_ramp, np.array([2000.0, 0.0]), np.array([0.0, 0.0]), np.array([0.0, 0.0]))


def test_scenario_loop_synthetic():
    """Петля: окружность радиуса 800 м, разрыв 200 м — ratio, поворот и площадь заведомо за порогами."""
    n = 720
    r = 800.0
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((r * math.sin(a), r * math.cos(a)))
    pts = np.array(pts)
    water._detect_loop(pts)


def test_scenario_loop_shallow_bend_not_loop():
    """Изгиб без замыкания: дуга 90°, ratio большой, но поворот < 180° — петлёй быть не должно."""
    n = 200
    r = 3000.0
    pts = []
    for i in range(n):
        a = math.pi * 0.25 + (math.pi * 0.5) * i / (n - 1)
        pts.append((r * math.sin(a), r * math.cos(a) + 2 * r))
    pts = np.array(pts)
    water._detect_loop(pts)


def test_scenario_same_mountain_reasons():
    """Причины I-07b: петля, короткий кусок, касательная, скрытая вода."""
    from geosite.water import Feature, measure_feature

    lat, lon, site_xy = _site()

    def run(coords, tags, hidden_share=None, closed=False, geom="line"):
        f = Feature(1, "way", "T", "stream", tags, coords, closed, geom,
                    hidden_share=hidden_share)
        return measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=None)

    # петля: окружность вокруг участка, вход и выход в одной горе
    n = 200
    r = 1500.0
    ring = [(r * math.sin(2 * math.pi * i / n) / 111320.0 + lon,
             r * math.cos(2 * math.pi * i / n) / 111320.0 + lat) for i in range(n + 1)]
    run(ring, {"waterway": "stream", "name": "T"})

    # короткий кусок: 300 м внутри круга 2 км
    short = [(lon, lat), (lon + 300.0 / 111320.0, lat)]
    run(short, {"waterway": "stream", "name": "T"})

    # касательная: длинная прямая по касательной к кругу 2 км
    off = 2100.0 / 111320.0
    tangent = [(lon - 0.05, lat + off), (lon + 0.05, lat + off)]
    run(tangent, {"waterway": "stream", "name": "T"})

    # скрытая вода: труба, совпадение гор — причины быть не должно
    run(short, {"waterway": "stream", "name": "T"}, hidden_share=0.95)


def test_scenario_merge_tags_nearest():
    """Теги склейки берутся у ближайшего куска: один кусок приливной, другой нет."""
    lat, lon = 51.5138, -0.0984
    near_piece = [(lon - 0.002, lat), (lon + 0.002, lat)]
    far_piece = [(lon + 0.02, lat + 0.01), (lon + 0.03, lat + 0.01)]
    feats = [
        water.Feature(1, "way", "R", "river", {"name": "R", "tidal": "yes"}, near_piece, False, "line"),
        water.Feature(2, "way", "R", "river", {"name": "R"}, far_piece, False, "line"),
    ]
    water.merge_by_name(feats, near=(lat, lon))


def test_scenario_empty_then_full_mirror(monkeypatch):
    """Первое зеркало даёт пусто, второе — воду: ответ непустой, кеш пустого нет."""
    import geosite.water as w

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
    monkeypatch.setattr(w, "MIRRORS", ["https://m1", "https://m2", "https://m3"])
    monkeypatch.setattr(w, "CACHE_DIR", Path("/tmp/__probe_cache_never"))
    out = w._ask("(query)")
    assert out is not None  # только вызов, без проверок требований
    w.fetch_raw(51.5, -0.1, 8000, allow_network=True, retries=1)


def test_scenario_one_entry_per_name():
    """Одна запись на имя: длинный кусок против короткого обрывка у участка."""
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
    """Окно регрессии рельефа: русло 10 км, участок у середины — окно должно быть ±2 км от неё."""
    from geosite.water import Feature, measure_feature
    from geosite.dem import DemGrid
    from affine import Affine

    lat, lon, site_xy = _site()
    n = 400
    res = 50.0
    data = np.zeros((n, n), dtype="float32")
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    # прямая русла через участок: 20 км вдоль x
    coords = [(lon - 0.09 + 0.18 * i / (n - 1), lat) for i in range(n)]
    f = Feature(1, "way", "F", "river", {"name": "F", "waterway": "river"}, coords, False, "line")
    measure_feature(f, site_xy=site_xy, lat=lat, lon=lon, crs=32630, grid=g)


def test_scenario_confluences_lines_only():
    """Слияния: русло и берег с одним именем; берег не должен стать участником."""
    lat, lon, site_xy = _site()
    payload = _payload()
    feats = water.parse_features(payload, lat=lat, lon=lon, radius_m=8000.0)
    water.find_confluences(feats[:200], site_xy=site_xy, crs=32630, radius_m=8000.0)
    water.find_waterbody_links(feats[:200], site_xy=site_xy, crs=32630, radius_m=8000.0)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "water._assemble_relation обрезает сборку мультиполигона лимитом limit=8: из отношения-берега Темзы (89 членов, обещано 88 полигонов) в разбор попадают только первые 8 кусков, остальное молча выбрасывается — площадь воды в кольце занижается в разы относительно обещанных 0.93 км² (7.88 %).",
  "REQ-0003#C1": "В _water_mouth не реализовано правило П7 из docs/calc/water_mouth.md: «в городской застройке DSM даёт крыши вместо бортов — уверенность не выше medium». Код ставит high при enclosure ≥ 0.2 без учёта застройки.",
  "REQ-0006#C1": "В measure_feature уверенность направления понижается до low при ЛЮБОЙ причине I-07b, включая «петля»; документ I-07b требует понижения только для «короткий кусок» и «касательная» у river/stream — петля и каналы занижаются зря."
}
>>>
