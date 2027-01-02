<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 125135, "completion_tokens": 15300, "total_tokens": 140435, "prompt_tokens_details": {"cached_tokens": 71680}, "completion_tokens_details": {"reasoning_tokens": 2420}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01781865, "allowance": 0.01781865, "tokens": {"input": 53455, "output": 15300, "reasoning": 2420, "cache_read": 71680, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "24 горы: сектор 子 центрирован на севере и занимает 352.5°…7.5°; сектора по 15° с границами на 7.5° + k·15°",
    "source": "README.md, «Что именно считается»: «24 горы — сектора по 15° (гора 子 центрирована на севере, 352.5°…7.5°)»",
    "claims": [
      {
        "id": "C1",
        "text": "азимуты внутри 352.5°…7.5° дают 子; азимуты строго внутри (7.5°, 352.5°) 子 не дают",
        "expect": [
          {"match": {"event": "MOUNT.NAME", "detail.bearing_deg": {"gte": 0.0, "lt": 7.5}, "detail.mountain": "子"}, "min": 1},
          {"match": {"event": "MOUNT.NAME", "detail.bearing_deg": {"gte": 352.5, "lte": 360.0}, "detail.mountain": "子"}, "min": 1},
          {"none": {"event": "MOUNT.NAME", "detail.bearing_deg": {"gt": 7.5, "lt": 352.5}, "detail.mountain": "子"}}
        ]
      },
      {
        "id": "C2",
        "text": "центры секторов (кратные 15°) дают 24 различных имени гор",
        "expect": [
          {"match": {"event": "MOUNT.NAME", "detail.bearing_deg": {"in": [0.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0, 105.0, 120.0, 135.0, 150.0, 165.0, 180.0, 195.0, 210.0, 225.0, 240.0, 255.0, 270.0, 285.0, 300.0, 315.0, 330.0, 345.0]}}, "min": 24}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Петля признаётся только при всех трёх условиях: ratio ≥ 3, накопленный поворот ≥ 180°, площадь кольца ≥ 0.05·gap²; иначе это изгиб или не излучина",
    "source": "README.md, таблица «Вода»: «петля — только при ratio ≥ 3 вместе с этими двумя условиями, иначе изгиб»",
    "claims": [
      {
        "id": "C1",
        "text": "is_loop=true никогда не встречается с нарушением хотя бы одного порога; существует запись, где все пороги выполнены",
        "expect": [
          {"none": {"event": "LOOP.DETECT", "detail.loop_threshold_violation": true}},
          {"match": {"event": "LOOP.DETECT", "detail.is_loop": true, "detail.ratio": {"gte": 3.0}, "detail.turn_deg": {"gte": 180.0}, "detail.area_k": {"gte": 0.05}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "кандидат, у которого выполнены все три порога, не помечен is_loop=false",
        "expect": [
          {"none": {"event": "LOOP.DETECT", "detail.nonloop_all_thresholds": true}}
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Уверенность петли (E-021): по худшему из трёх превышений порогов — меньше 10 % → low, от 10 % до 30 % → medium, от 30 % → high",
    "source": "докстринг water.loop_confidence: «меньше 10 % — low, до 30 % — medium, дальше high»",
    "claims": [
      {
        "id": "C1",
        "text": "полоса уверенности соответствует худшему margin; существуют записи во всех трёх полосах",
        "expect": [
          {"none": {"event": "LOOP.CONF", "detail.conf_band_bad": true}},
          {"match": {"event": "LOOP.CONF", "detail.confidence": "low"}, "min": 1},
          {"match": {"event": "LOOP.CONF", "detail.confidence": "medium"}, "min": 1},
          {"match": {"event": "LOOP.CONF", "detail.confidence": "high"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Водные врата: ширина — до подъёма борта на 20 м, предел 3 км; оба борта не найдены → closure_index не имеет значения и причина flat_valley; любой упор → width_capped=true и уверенность low; без упора — high при enclosure ≥ 0.2, medium при 0.05…0.2, low при enclosure < 0.05",
    "source": "docs/calc/water_mouth.md, пункты 1–7 и раздел «Предел замера и флаг width_capped»",
    "claims": [
      {
        "id": "C1",
        "text": "capped_sides = 2 ⇒ closure_index не заполнен (null) и причина flat_valley",
        "expect": [
          {"none": {"event": "MOUTH.MEASURE", "detail.flat_valley_leak": true}},
          {"none": {"event": "MOUTH.MEASURE", "detail.flat_reason_missing": true}}
        ]
      },
      {
        "id": "C2",
        "text": "любой упор в предел ⇒ width_capped=true",
        "expect": [
          {"none": {"event": "MOUTH.MEASURE", "detail.capped_width_flag_bad": true}}
        ]
      },
      {
        "id": "C3",
        "text": "уверенность следует формуле документа; существуют записи с упором (low) и без него",
        "expect": [
          {"none": {"event": "MOUTH.MEASURE", "detail.conf_bad": true}},
          {"match": {"event": "MOUTH.MEASURE", "detail.capped_sides": {"gt": 0}, "detail.closure_confidence": "low"}, "min": 1},
          {"match": {"event": "MOUTH.MEASURE", "detail.capped_sides": 0}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Калибровка: основа — OSM; подмена значением WorldCover допускается только когда OSM слеп (osm < 0.5 % ИЛИ osm < 0.25·wc) и wc ≥ 1 %",
    "source": "docs/calc/water_share.md, «Правило выбора значения»: «osm < 0.5 % или меньше четверти показанного снимком, при wc ≥ 1 %»",
    "claims": [
      {
        "id": "C1",
        "text": "подмена происходит только при слепом OSM (оба условия слепоты проверяются пробером) и wc ≥ 1 %",
        "expect": [
          {"none": {"event": "CALIBRATE.CHOOSE", "detail.replace_not_blind": true}}
        ]
      },
      {
        "id": "C2",
        "text": "существуют и подмена, и отказ от подмены при наличии причины",
        "expect": [
          {"match": {"event": "CALIBRATE.CHOOSE", "detail.chosen_ne_osm": true}, "min": 1},
          {"match": {"event": "CALIBRATE.CHOOSE", "detail.chosen_ne_osm": false, "detail.reason": {"exists": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Приливность: тег OSM, иначе таблица известных границ, иначе берег ближе 1 км; без данных — tidal = null, без догадок: при null не пишется источник, который утверждал бы решение",
    "source": "README.md, таблица «Вода»: «тег OSM tidal, иначе таблица data/tidal_limits.json…; нет данных — null, без догадок»",
    "claims": [
      {
        "id": "C1",
        "text": "tidal = null никогда не сопровождается источником решения (osm_tag / known_limit / coastline); решённая приливность всегда несёт источник",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.null_tidal_with_decision_source": true}},
          {"none": {"event": "WATER.MEASURE", "detail.tidal_without_source": true}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Скрытая вода у русла (линия): hidden_share ≥ 0.8 ⇒ вид culvert и visible=false; hidden_share < 0.8 ⇒ visible=true и вид не culvert",
    "source": "README.md, таблица «Вода»: «труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска»",
    "claims": [
      {
        "id": "C1",
        "text": "у линейной воды обе границы доли соблюдаются; существуют записи по обе стороны порога",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.share_gte_08_kind_not_culvert": true}},
          {"none": {"event": "WATER.MEASURE", "detail.share_gte_08_visible": true}},
          {"none": {"event": "WATER.MEASURE", "detail.share_lt_08_not_visible": true}},
          {"none": {"event": "WATER.MEASURE", "detail.share_lt_08_culvert": true}},
          {"match": {"event": "WATER.MEASURE", "detail.is_line": true, "detail.hidden_share": {"gte": 0.8}}, "min": 1},
          {"match": {"event": "WATER.MEASURE", "detail.is_line": true, "detail.hidden_share": {"gte": 0.0, "lt": 0.8}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния — только между линиями русла; контуры водоёмов (geom: area) в слияниях не участвуют; вход русла в водоём пишется отдельно (waterbody_links)",
    "source": "README.md: «слияния… только между руслами, контуры водоёмов в них не участвуют — E-017»; docs/calc/invariants.md I-13",
    "claims": [
      {
        "id": "C1",
        "text": "ни одна запись слияния не связывает контур площади",
        "expect": [
          {"none": {"event": "CONFL.SEARCH", "detail.area_in_confluence": true}},
          {"match": {"event": "CONFL.SEARCH"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "входы в водоёмы ищутся отдельным проходом и ссылаются только на контуры площадей",
        "expect": [
          {"match": {"event": "WATERBODY.LINKS"}, "min": 1},
          {"none": {"event": "WATERBODY.LINKS", "detail.link_water_not_area": true}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Одна река — одна запись: у линейной воды остаётся кусок с наибольшим покрытием русла в радиусе участка (у контуров водоёма покрытие не считается — остаётся ближайший); hidden_share берётся максимальным по кускам; число кусков пишется в pieces",
    "source": "README.md: «у реки одна запись…»; docs/calc/rivers.md (E-014, E-018: «у озера „покрытие“ — это периметр… правило выбирало дальний пруд»)",
    "claims": [
      {
        "id": "C1",
        "text": "у оставленной записи pieces не меньше числа кусков одноимённой группы, hidden_share и покрытие (у линейной воды) — не меньше максимума по группе; существуют группы больше одного куска",
        "expect": [
          {"none": {"event": "ONE.PER.NAME", "detail.pieces_lt_subgroup": true}},
          {"none": {"event": "ONE.PER.NAME", "detail.hidden_lt_subgroup_max": true}},
          {"none": {"event": "ONE.PER.NAME", "detail.coverage_lt_subgroup_max": true}},
          {"match": {"event": "ONE.PER.NAME", "detail.subgroup_size": {"gt": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Обрезка линии окном сохраняет точку пересечения с границей круга: концы обрезанного куска лежат на радиусе окна, а не на последнем узле внутри",
    "source": "докстринг water.clip_near: «граница сохраняется точкой пересечения… иначе „где вода пересекает радиус“ уезжает на длину шага»",
    "claims": [
      {
        "id": "C1",
        "text": "когда линия начинается и кончается вне окна, все концы кусков лежат на границе с точностью до метра",
        "expect": [
          {"none": {"event": "CLIP.NEAR", "detail.boundary_end_error_gt_1m": true}},
          {"match": {"event": "CLIP.NEAR", "detail.ambiguous_ends": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Куски рек из отношений OSM дальше 2.5 радиуса от участка выбрасываются: фильтр оценивает каждый кусок по расстоянию до участка, и дальний кусок не попадает в ответ",
    "source": "README.md (docs/calc/rivers.md): «Куски дальше keep_factor * radius от участка выбрасываются»",
    "claims": [
      {
        "id": "C1",
        "text": "в ответе relation_ways нет куска, все точки которого дальше 2.5·radius; близкий кусок при этом возвращается",
        "expect": [
          {"none": {"event": "REL.WAYS", "detail.far_member_returned": true}},
          {"match": {"event": "REL.WAYS", "detail.near_returned": {"gte": 1}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "фильтр _near_site решает по расстоянию до участка верно: ответ совпадает с независимым расчётом; дальний кусок был оценён и отвергнут, близкий — принят",
        "expect": [
          {"none": {"event": "NEAR.SITE", "detail.decision_mismatch": true}},
          {"match": {"event": "NEAR.SITE", "detail.within_keep": false}, "min": 1},
          {"match": {"event": "NEAR.SITE", "detail.within_keep": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "У линии русла без течения (канал, труба) направления нет: правило 0, flow_chosen отсутствует; уверенность high, кроме случая причины I-07b (тогда low) и «вне круга выборки» (тогда не пишется)",
    "source": "README.md, таблица «Вода»: «пять правил выбора»; docs/calc/invariants.md I-07b (E-020 п.2: причина понижает уверенность «у любого видимого водотока… у каналов стояло high по правилу 0») и I-10",
    "claims": [
      {
        "id": "C1",
        "text": "линия с kind canal/culvert ⇒ правило 0 и направления нет; уверенность high без причины, low с причиной, отсутствует при «вне круга выборки»; существуют такие записи",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.is_line": true, "detail.noflow_rule_bad": true}},
          {"match": {"event": "WATER.MEASURE", "detail.is_line": true, "detail.kind": {"in": ["canal", "culvert"]}, "detail.flow_rule": 0}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "I-07b: совпадение входа и выхода в одной горе объясняется причиной из закрытого списка {петля, короткий кусок, касательная, вне круга выборки}; при «вне круга выборки» горы, направление и уверенность не пишутся; любая другая причина даёт уверенность low",
    "source": "docs/calc/invariants.md, I-07b таблица причин",
    "claims": [
      {
        "id": "C1",
        "text": "причина всегда из закрытого списка или отсутствует",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.reason_not_in_list": true}}
        ]
      },
      {
        "id": "C2",
        "text": "«вне круга выборки» ⇒ in_mountain, out_mountain, flow_chosen, flow_confidence все отсутствуют",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.outside_circle_leak": true}}
        ]
      },
      {
        "id": "C3",
        "text": "прочие причины дают уверенность low; существуют записи с причинами «короткий кусок» и «вне круга выборки»",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.reason_conf_not_low": true}},
          {"match": {"event": "WATER.MEASURE", "detail.reason_is_short_piece": true}, "min": 1},
          {"match": {"event": "WATER.MEASURE", "detail.reason_is_outside_circle": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Прямой участок у участка: радиус кривизны больше 5 км; straight_at_site истинно только когда радиус не измерен или больше 5 км",
    "source": "README.md, таблица «Вода»: «Прямой участок у участка — радиус кривизны больше 5 км»",
    "claims": [
      {
        "id": "C1",
        "text": "straight_at_site=true никогда не сочетается с измеренным радиусом ≤ 5000 м",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.straight_small_radius": true}}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Склейка по имени: куски одной реки в пределах 150 м сшиваются в одну линию; разрыв больше 150 м оставляет отдельные линии; разные реки не склеиваются",
    "source": "README.md: «линии сначала склеиваются по имени… иначе „ближайшая река“ оказывается случайным куском»",
    "claims": [
      {
        "id": "C1",
        "text": "для одного и того же имени существуют и склейка в одну линию, и разделение на две",
        "expect": [
          {"match": {"event": "MERGE.NAME", "detail.name": "R", "detail.lines": 1, "detail.ways": 2}, "min": 1},
          {"match": {"event": "MERGE.NAME", "detail.name": "R", "detail.lines": 2}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проберы: пишут записи в лог после вызовов функций geosite.

Каждая функция получает (args, result) и ничего не меняет. Сверка ответа со входом
делается здесь независимым путём: свои формулы порогов из документации, свои
расстояния, свои группировки. Сложные предикаты и проверка «есть ли значение»
делаются флагами в detail, а не условиями exists по nullable-полям.
"""
from __future__ import annotations

import math

from probe import emit

_NOFLOW_KINDS = {"canal", "culvert", "lake", "sea", "dock"}
_WATERCOURSE_KINDS = {"river", "stream", "canal", "culvert"}
_REASON_LIST = {"петля", "короткий кусок", "касательная", "вне круга выборки"}
_DECISION_SOURCES = {"osm_tag", "known_limit", "coastline"}


def _get(args, name, default=None):
    if isinstance(args, dict):
        return args.get(name, default)
    return getattr(args, name, default)


def _haversine_m(lat1, lon1, lat2, lon2):
    """Своё расстояние по большой окружности, метры."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


# --- REQ-0001 ----------------------------------------------------------------

def prove_mountain_name(args, result):
    bearing = None
    for key in ("azimuth_deg", "deg", "bearing", "bearing_deg", "azimuth"):
        value = _get(args, key)
        if isinstance(value, (int, float)):
            bearing = float(value)
            break
    if bearing is None and isinstance(args, dict) and len(args) == 1:
        only = next(iter(args.values()))
        if isinstance(only, (int, float)):
            bearing = float(only)
    if bearing is None:
        return
    b = float(bearing) % 360.0
    emit("MOUNT.NAME", req=["REQ-0001"],
         detail={"bearing_deg": round(b, 4), "mountain": result})


# --- REQ-0002 ----------------------------------------------------------------

def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        return
    is_loop = bool(result.get("is_loop"))
    ratio = result.get("ratio")
    turn = result.get("turn_deg")
    area_k = result.get("area_k")
    detail = {
        "is_loop": is_loop, "ratio": ratio, "turn_deg": turn, "area_k": area_k,
        "site_position": result.get("site_position"),
    }
    if is_loop and (ratio is None or turn is None or area_k is None
                    or ratio < 3.0 or turn < 180.0 or area_k < 0.05):
        detail["loop_threshold_violation"] = True
    if (not is_loop and ratio is not None and turn is not None and area_k is not None
            and ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05):
        detail["nonloop_all_thresholds"] = True
    emit("LOOP.DETECT", req=["REQ-0002"], detail=detail)


# --- REQ-0015 ----------------------------------------------------------------

def prove_loop_confidence(args, result):
    margins, confidence = result
    worst = min(margins.values()) if margins else None
    if worst is None:
        expected = None
    elif worst < 0.10:
        expected = "low"
    elif worst < 0.30:
        expected = "medium"
    else:
        expected = "high"
    emit("LOOP.CONF", req=["REQ-0015"],
         detail={"worst_margin": worst, "confidence": confidence,
                 "conf_band_bad": expected is not None and confidence != expected})


# --- REQ-0003 ----------------------------------------------------------------

def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    capped = result.get("capped_sides") or 0
    enc = result.get("enclosure")
    conf = result.get("closure_confidence")
    if capped > 0 or (enc is not None and enc < 0.05):
        expected = "low"
    elif (enc or 0.0) >= 0.2:
        expected = "high"
    else:
        expected = "medium"
    detail = {
        "capped_sides": capped,
        "width_capped": result.get("width_capped"),
        "width_m": result.get("width_m"),
        "enclosure": enc,
        "closure_index": result.get("closure_index"),
        "closure_reason": result.get("closure_reason"),
        "closure_confidence": conf,
    }
    if capped >= 2 and result.get("closure_index") is not None:
        detail["flat_valley_leak"] = True
    if capped >= 2 and result.get("closure_reason") != "flat_valley":
        detail["flat_reason_missing"] = True
    if capped > 0 and result.get("width_capped") is not True:
        detail["capped_width_flag_bad"] = True
    if conf != expected:
        detail["conf_bad"] = True
    emit("MOUTH.MEASURE", req=["REQ-0003"], detail=detail)


# --- REQ-0004 ----------------------------------------------------------------

def prove_calibrate_choose(args, result):
    osm = float(_get(args, "osm", 0.0))
    wc = float(_get(args, "wc", 0.0))
    reason = _get(args, "reason")
    chosen = float(result)
    # слепота по документу: osm < 0.5 % ИЛИ osm меньше четверти снимка
    blind = osm < 0.005 or osm < 0.25 * wc
    detail = {
        "osm": osm, "wc": wc, "reason": reason, "chosen": chosen,
        "blind": blind, "chosen_ne_osm": abs(chosen - osm) > 1e-9,
    }
    if detail["chosen_ne_osm"] and (not blind or wc < 0.01):
        detail["replace_not_blind"] = True
    emit("CALIBRATE.CHOOSE", req=["REQ-0004"], detail=detail)


# --- REQ-0005/0006/0011/0012/0013 ---------------------------------------------

def prove_measure_feature(args, result):
    if result is None:
        return
    kind = getattr(result, "kind", None)
    geom = getattr(result, "geom", "line")
    is_line = geom == "line"
    share = getattr(result, "hidden_share", None)
    visible = getattr(result, "visible", None)
    tidal = getattr(result, "tidal", None)
    tidal_source = getattr(result, "tidal_source", None)
    flow_rule = getattr(result, "flow_rule", None)
    flow_chosen = getattr(result, "flow_chosen", None)
    flow_conf = getattr(result, "flow_confidence", None)
    reason = getattr(result, "same_mountain_reason", None)
    radius = getattr(result, "curvature_radius_m", None)
    straight = getattr(result, "straight_at_site", None)

    detail = {
        "name": getattr(result, "name", None),
        "kind": kind, "geom": geom, "is_line": is_line,
        "hidden_share": share, "visible": visible,
        "tidal": tidal, "tidal_source": tidal_source,
        "flow_rule": flow_rule, "flow_chosen": flow_chosen,
        "flow_confidence": flow_conf,
        "same_mountain_reason": reason,
        "in_mountain": getattr(result, "in_mountain", None),
        "out_mountain": getattr(result, "out_mountain", None),
        "straight_at_site": straight,
        "curvature_radius_m": radius,
    }

    # REQ-0006: правило трубы — про линию русла; у контуров водоёмов вид не меняется
    if is_line and share is not None:
        if share >= 0.8:
            if kind != "culvert":
                detail["share_gte_08_kind_not_culvert"] = True
            if visible is True:
                detail["share_gte_08_visible"] = True
        else:
            if visible is not True:
                detail["share_lt_08_not_visible"] = True
            if kind == "culvert":
                detail["share_lt_08_culvert"] = True

    # REQ-0005: при null не должен стоять источник, утверждающий решение
    if tidal is None and tidal_source in _DECISION_SOURCES:
        detail["null_tidal_with_decision_source"] = True
    if tidal in (True, False) and not tidal_source:
        detail["tidal_without_source"] = True

    if is_line:
        # REQ-0011: правило 0 и отсутствие направления; уверенность high, кроме
        # причины I-07b (low по E-020 п.2) и «вне круга выборки» (не пишется)
        if kind in _NOFLOW_KINDS:
            bad = flow_rule != 0 or flow_chosen is not None
            if reason is None:
                bad = bad or flow_conf != "high"
            elif reason == "вне круга выборки":
                bad = bad or flow_conf is not None
            else:
                bad = bad or flow_conf != "low"
            if bad:
                detail["noflow_rule_bad"] = True
        # REQ-0012
        if reason is not None and reason not in _REASON_LIST:
            detail["reason_not_in_list"] = True
        if reason == "вне круга выборки":
            detail["reason_is_outside_circle"] = True
            if (getattr(result, "in_mountain", None) is not None
                    or getattr(result, "out_mountain", None) is not None
                    or flow_chosen is not None or flow_conf is not None):
                detail["outside_circle_leak"] = True
        elif reason is not None:
            if reason == "короткий кусок":
                detail["reason_is_short_piece"] = True
            if flow_conf != "low":
                detail["reason_conf_not_low"] = True
        # REQ-0013
        if straight is True and radius is not None and radius <= 5000.0:
            detail["straight_small_radius"] = True

    emit("WATER.MEASURE",
         req=["REQ-0005", "REQ-0006", "REQ-0011", "REQ-0012", "REQ-0013"],
         detail=detail)


# --- REQ-0007 ----------------------------------------------------------------

def _feature_labels(f, idx):
    labels = []
    for value in (getattr(f, "uid", None), getattr(f, "key", None)):
        if value:
            labels.append(value)
    if hasattr(f, "osm_id"):
        labels.append(f"osm-{getattr(f, 'osm_type', 'way')}-{f.osm_id}-{idx}")
    return labels


def prove_find_confluences(args, result):
    features = _get(args, "features", []) or []
    geom_by_label = {}
    area_count = 0
    for idx, f in enumerate(features):
        if getattr(f, "geom", "line") == "area":
            area_count += 1
        for label in _feature_labels(f, idx):
            geom_by_label.setdefault(label, getattr(f, "geom", "line"))
    bad = False
    for uid, items in (result or {}).items():
        if geom_by_label.get(uid) == "area":
            bad = True
        for item in items:
            if geom_by_label.get(item.get("with")) == "area":
                bad = True
    emit("CONFL.SEARCH", req=["REQ-0007"],
         detail={"area_features": area_count, "line_features": len(features) - area_count,
                 "area_in_confluence": bad})


def prove_find_waterbody_links(args, result):
    features = _get(args, "features", []) or []
    area_labels = set()
    areas = lines = 0
    for idx, f in enumerate(features):
        if getattr(f, "geom", "line") == "area":
            areas += 1
            area_labels.update(_feature_labels(f, idx))
            if getattr(f, "name", None):
                area_labels.add(f.name)
        else:
            lines += 1
    bad = False
    for items in (result or {}).values():
        for item in items:
            if item.get("water") not in area_labels:
                bad = True
    emit("WATERBODY.LINKS", req=["REQ-0007"],
         detail={"line_features": lines, "area_features": areas,
                 "links": sum(len(v) for v in (result or {}).values()),
                 "link_water_not_area": bad})


# --- REQ-0008 ----------------------------------------------------------------

def prove_one_entry_per_name(args, result):
    metrics = _get(args, "metrics", []) or []
    radius = float(_get(args, "radius_m", 8000.0))
    site_xy = _get(args, "site_xy")
    crs = _get(args, "crs")
    if not metrics:
        return

    def is_watercourse(m):
        # по документу покрытие считается только для линейной воды: у контура
        # водоёма «покрытие» — это периметр, и правило его не считает (E-018)
        return (getattr(m, "geom", "line") == "line"
                and getattr(m, "kind", None) in _WATERCOURSE_KINDS)

    # своё покрытие русла в круге: середина отрезка внутри радиуса → длина отрезка
    def coverage(m):
        if not is_watercourse(m):
            return 0.0
        coords = getattr(m, "coords", None)
        if not coords or len(coords) < 2 or site_xy is None or crs is None:
            return 0.0
        try:
            from geosite.water import to_utm
            pts = to_utm(coords, crs) - site_xy
        except Exception:
            return 0.0
        total = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            mid = (a + b) / 2.0
            if float(math.hypot(mid[0], mid[1])) <= radius:
                total += float(math.hypot(b[0] - a[0], b[1] - a[1]))
        return total

    kept_ids = {id(m) for m in (result or [])}
    groups = {}
    for m in metrics:
        key = (getattr(m, "name", None) or getattr(m, "id", ""),
               getattr(m, "geom", "line"))
        groups.setdefault(key, []).append(m)
    for (name, geom), items in groups.items():
        if len(items) < 2:
            continue
        keep = next((m for m in (result or []) if id(m) in kept_ids
                     and (getattr(m, "name", None) or getattr(m, "id", "")) == name
                     and getattr(m, "geom", "line") == geom), None)
        if keep is None:
            continue
        shares = [m.hidden_share for m in items
                  if getattr(m, "hidden_share", None) is not None]
        subgroup_max_share = max(shares) if shares else None
        covs = [coverage(m) for m in items]
        subgroup_max_cov = max(covs)
        keep_cov = None
        for m, cov in zip(items, covs):
            if id(m) == id(keep):
                keep_cov = cov
                break
        pieces = getattr(keep, "pieces", None)
        detail = {
            "name": name, "geom": geom, "subgroup_size": len(items),
            "pieces": pieces,
            "kept_hidden_share": getattr(keep, "hidden_share", None),
            "subgroup_max_hidden_share": subgroup_max_share,
            "kept_coverage": keep_cov, "subgroup_max_coverage": subgroup_max_cov,
        }
        # группа кода (по нормализованному имени) ⊇ группы по точному имени, поэтому
        # достаточно односторонних неравенств — они не зависят от нормализации
        if pieces is not None and pieces < len(items):
            detail["pieces_lt_subgroup"] = True
        if subgroup_max_share is not None:
            kept_share = getattr(keep, "hidden_share", None)
            if kept_share is None or kept_share < subgroup_max_share - 1e-9:
                detail["hidden_lt_subgroup_max"] = True
        if keep_cov is not None and keep_cov < subgroup_max_cov - 1e-6:
            detail["coverage_lt_subgroup_max"] = True
        emit("ONE.PER.NAME", req=["REQ-0008"], detail=detail)


# --- REQ-0009 ----------------------------------------------------------------

def prove_clip_near(args, result):
    pts = _get(args, "pts")
    limit = float(_get(args, "limit_m", 0.0))
    if pts is None or not result:
        return
    import numpy as np
    arr = np.asarray(pts, dtype=float)
    d = np.hypot(arr[:, 0], arr[:, 1])
    clipped = bool((d > limit).any())
    detail = {"limit_m": limit, "pieces": len(result)}
    # концы кусков — точки среза только если исходная линия уходит за окно с обеих сторон
    if clipped and d[0] > limit and d[-1] > limit:
        worst = 0.0
        for piece in result:
            for end in (piece[0], piece[-1]):
                worst = max(worst, abs(float(math.hypot(end[0], end[1])) - limit))
        detail["boundary_end_error_m"] = round(worst, 4)
        detail["ambiguous_ends"] = False
        if worst > 1.0:
            detail["boundary_end_error_gt_1m"] = True
    else:
        detail["ambiguous_ends"] = True
    emit("CLIP.NEAR", req=["REQ-0009"], detail=detail)


# --- REQ-0010 ----------------------------------------------------------------

def prove_relation_ways(args, result):
    lat = float(_get(args, "lat", 0.0))
    lon = float(_get(args, "lon", 0.0))
    radius = float(_get(args, "radius_m", 8000.0))
    keep_m = 2.5 * radius
    far_out = near_out = 0
    for el in result or []:
        pts = el.get("geometry") or []
        if not pts:
            continue
        nearest = min(_haversine_m(lat, lon, p["lat"], p["lon"]) for p in pts if p)
        if nearest > keep_m:
            far_out += 1
        else:
            near_out += 1
    emit("REL.WAYS", req=["REQ-0010"],
         detail={"returned": len(result or []),
                 "near_returned": near_out,
                 "far_member_returned": far_out > 0})


def prove_near_site(args, result):
    """Фильтр кусков отношения: решение сравнивается с независимым расчётом."""
    coords = _get(args, "coords") or []
    lat = float(_get(args, "lat", 0.0))
    lon = float(_get(args, "lon", 0.0))
    limit = float(_get(args, "limit_m", 0.0))
    if not coords:
        return
    nearest = min(_haversine_m(lat, lon, p["lat"], p["lon"]) for p in coords if p)
    within = nearest <= limit
    detail = {"within_keep": within, "nearest_m": round(nearest, 1),
              "limit_m": limit, "kept": bool(result)}
    if bool(result) != within:
        detail["decision_mismatch"] = True
    emit("NEAR.SITE", req=["REQ-0010"], detail=detail)


# --- REQ-0014 ----------------------------------------------------------------

def prove_merge_by_name(args, result):
    features = _get(args, "features", []) or []
    names = sorted({getattr(f, "name", None) for f in features} - {None})
    for name in names:
        lines = [m for m in (result or []) if getattr(m, "name", None) == name]
        emit("MERGE.NAME", req=["REQ-0014"],
             detail={"name": name, "lines": len(lines),
                     "ways": sum(getattr(m, "ways", 1) for m in lines),
                     "features_in": sum(1 for f in features
                                        if getattr(f, "name", None) == name)})


PROVE = {
    "geosite.geo:mountain_name": prove_mountain_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.calibrate:choose": prove_calibrate_choose,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:_near_site": prove_near_site,
    "geosite.water:merge_by_name": prove_merge_by_name,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для съёма лога: только вызовы кода проекта, без assert."""
from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import calibrate, geo, water
from geosite.water import Feature


def _feat(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_mountains_all_sectors():
    """REQ-0001: центры и границы всех 24 секторов."""
    for i in range(24):
        geo.mountain_name(i * 15.0)            # центры
    for i in range(24):
        geo.mountain_name(7.5 + i * 15.0)      # границы
    for b in (352.5, 359.0, 0.0, 3.0, 7.4, 7.6, 8.0, 90.0, 180.0, 270.0, 352.4):
        geo.mountain_name(b)


def test_scenario_loop_and_confidence():
    """REQ-0002/0015: подкова, прямая, пологая синусоида; три полосы уверенности."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)]))
    x = np.linspace(0, 20000, 400)
    water._detect_loop(np.column_stack([x - 10000, 300 * np.sin(x / 2000)]))
    water.loop_confidence(3.05, 185.0, 0.06)    # всё у порога → low
    water.loop_confidence(4.5, 220.0, 0.10)     # средний запас → medium
    water.loop_confidence(9.0, 300.0, 0.30)     # большой запас → high


def test_scenario_water_mouth_profiles():
    """REQ-0003: V-долина, плоскость (обе стороны в пределе), пологая долина."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    yy = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, yy)
    center = np.array([n * res / 2, n * res / 2])

    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    v = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(v, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)

    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)

    z3 = 100.0 + np.abs(xx) * math.tan(math.radians(3.0))
    gentle = DemGrid(z3.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                     "EPSG:32630", res)
    water._water_mouth(gentle, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_calibrate_matrix():
    """REQ-0004: все ветви правила выбора, включая «меньше четверти снимком»."""
    calibrate.choose(0.49, 0.39, reason="tidal_flat")
    calibrate.choose(0.02, 0.09, reason="shadow")
    calibrate.choose(0.0, 0.35, reason="axis_line")
    calibrate.choose(0.004, 0.12, reason="stale_osm")
    calibrate.choose(0.042, 0.194, reason="stale_osm")   # osm ≥ 0.5 %, но < 0.25·wc
    calibrate.choose(0.10, 0.20, reason="stale_osm")
    calibrate.choose(0.04, 0.06, reason="stale_osm")
    calibrate.choose(0.20, 0.215, reason=None)


def test_scenario_measure_feature_variants():
    """REQ-0005/0006/0011/0012/0013: доля трубы, канал, прилив, причины I-07b."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))

    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]

    mixed = water.MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1, tags={"waterway": "river"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    buried = water.MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    canal = water.MergedLine("osm-canal", "Canal", "canal", coords, 1, False,
                             tags={"waterway": "canal"})
    water.measure_feature(canal, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    tidal = water.MergedLine("osm-tide", "T", "river", coords, 1, False,
                             tags={"waterway": "river", "tidal": "yes"})
    water.measure_feature(tidal, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    # короткий кусок: 70 м в круге 2 км, вход и выход в одной горе
    short = water.MergedLine("osm-short", "Short", "stream",
                             [(-0.100, 51.500), (-0.099, 51.500)], 1, False,
                             hidden_share=0.0, tags={"waterway": "stream"})
    water.measure_feature(short, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)

    # вне круга выборки: русло в 3 км от участка, в круге 2 км от него ни метра
    far = water.MergedLine("osm-far", "Far", "stream",
                           [(-0.100, 51.527), (-0.099, 51.527)], 1, False,
                           hidden_share=0.0, tags={"waterway": "stream"})
    water.measure_feature(far, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)


def test_scenario_confluences_and_links():
    """REQ-0007: слияния линий; контур озера рядом — вне слияний, но во входах в водоём."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))

    a = _feat("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = _feat("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    water.find_confluences([a, b], site_xy=site, crs=32630, radius_m=5000)

    ring = [(-0.11 + 0.002 * i, 51.49) for i in range(10)]
    ring += [(ring[-1][0], 51.492), (ring[0][0], 51.492), (ring[0][0], ring[0][1])]
    lake = _feat("Lake", ring, kind="lake", tags={"natural": "water"}, osm_id=33)
    lake.geom = "area"
    water.find_confluences([a, b, lake], site_xy=site, crs=32630, radius_m=5000)
    water.find_waterbody_links([a, b, lake], site_xy=site, crs=32630, radius_m=8000)


def test_scenario_one_entry_per_name():
    """REQ-0008: три куска одной реки — длинный ближний, короткий подземный, дальний."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))

    def metric(osm_id, coords, hidden=None):
        return water.WaterMetrics(
            id=f"osm-{osm_id}", name="R", kind="river", order=None,
            nearest_m=100.0 + osm_id, in_mountain=None, out_mountain=None,
            bend=None, bend_kind=None, curvature_radius_m=None,
            straight_at_site=False, confluences=[], water_mouth=None,
            outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
            flow_agree=None, flow_chosen=None, flow_rule=None,
            flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
            dem_reason=None, tidal=None, tidal_source=None, source="osm",
            hidden_share=hidden, coords=coords)

    near_long = metric(1, [(-0.105, 51.500), (-0.095, 51.500)], hidden=0.2)
    near_short = metric(2, [(-0.100, 51.502), (-0.098, 51.502)], hidden=0.9)
    far = metric(3, [(0.05, 51.500), (0.06, 51.500)], hidden=None)
    water._one_entry_per_name([near_short, near_long, far],
                              site_xy=site, crs=32630, radius_m=8000.0)


def test_scenario_clip_near_boundary():
    """REQ-0009: линия уходит за окно с обеих сторон; вторая — целиком внутри."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)
    water.clip_near(np.array([[0.0, 0.0], [100.0, 0.0], [200.0, 0.0]]), 12000.0)


def test_scenario_relation_ways_far_drop(monkeypatch, tmp_path):
    """REQ-0010: близкий кусок возвращается, дальний (за 2.5 радиуса) отбрасывается."""
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)

    def fake_ask(query, **kwargs):
        if "out body;" in query:
            return {"elements": [{"type": "relation", "id": 99,
                                  "tags": {"waterway": "river", "name": "Тест"},
                                  "members": [{"type": "way", "ref": 1, "role": "main_stream"},
                                              {"type": "way", "ref": 2, "role": "main_stream"}]}]}
        return {"elements": [
            {"type": "way", "id": 1, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 56.33}, {"lon": 44.01, "lat": 56.335}]},
            {"type": "way", "id": 2, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 54.0}, {"lon": 44.01, "lat": 54.005}]},
        ]}

    monkeypatch.setattr(water, "_ask", fake_ask)
    water.relation_ways(56.33, 44.01, 8000)


def test_scenario_merge_by_name_matrix():
    """REQ-0014: склейка вплотную, разрыв 3.5 км, разные реки, синонимы имён."""
    a = _feat("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = _feat("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a, b])
    c = _feat("R", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=3)
    water.merge_by_name([a, c])
    d = _feat("B", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=4)
    water.merge_by_name([a, d])
    e = _feat("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=5)
    g = _feat("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream", osm_id=6)
    water.merge_by_name([e, g])
>>>
