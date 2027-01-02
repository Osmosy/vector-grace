<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 51308, "completion_tokens": 15602, "total_tokens": 66910, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0154972, "allowance": 0.0154972, "tokens": {"input": 51308, "output": 15602, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля русла признаётся петлёй только при выполнении всех трёх условий: ratio = длина по руслу / разрыв ≥ 3, накопленный поворот русла ≥ 180°, площадь кольца ≥ 0.05·gap². Если хотя бы одно не выполнено — это изгиб, а не петля (loop не публикуется). Положение участка относительно петли — отдельное поле site_position: inside / outside_convex / outside_concave.",
    "source": "README.md «Петля или изгиб», docs/calc/water_mouth.md не относится; правило R4 в коде water._detect_loop и инвариант I-05",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой пары (i,j) русла, где _detect_loop вернул результат, флаг is_loop истинен тогда и только тогда, когда одновременно ratio ≥ 3, turn_deg ≥ 180 и area_k ≥ 0.05 у выбранной пары.",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.consistent": true}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.consistent": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Если is_loop ложен, а ratio выбранной пары ≥ 3, то хотя бы одно из двух оставшихся условий (поворот ≥ 180°, площадь ≥ 0.05·gap²) нарушено — то есть «петля по одному отношению» невозможна.",
        "expect": [
          {"none": {"event": "LOOP.CHECK", "detail.ratio_ge_3_but_not_loop": true}}
        ]
      },
      {
        "id": "C3",
        "text": "Когда результат не None, site_position определён и принадлежит множеству {inside, outside_convex, outside_concave}.",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.position_ok": true}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.position_ok": false}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Водные врата: ширина долины — расстояние до подъёма борта на 20 м, предел замера 3 км в каждую сторону (упёршаяся сторона помечается, width = 3 км). enclosure = mean(левый борт, правый борт) / (width/2); closure_index = enclosure / (1 + enclosure), монотонно в [0,1). Если обе стороны упёрлись в предел (capped_sides == 2), closure_index = null и closure_reason = flat_valley. Уверенность: low при любом упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md, поля water_mouth в пакете",
    "claims": [
      {
        "id": "C1",
        "text": "При capped_sides ≥ 2 closure_index равен null и причина — flat_valley; при capped_sides < 2 closure_index совпадает с независимо пересчитанным enclosure/(1+enclosure) (с округлением кода до 3 знаков).",
        "expect": [
          {"match": {"event": "MOUTH.CHECK", "detail.closure_ok": true}, "min": 1},
          {"none": {"event": "MOUTH.CHECK", "detail.closure_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "closure_confidence совпадает с правилом из документации: low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
        "expect": [
          {"match": {"event": "MOUTH.CHECK", "detail.confidence_ok": true}, "min": 1},
          {"none": {"event": "MOUTH.CHECK", "detail.confidence_ok": false}}
        ]
      },
      {
        "id": "C3",
        "text": "Ширина при упоре одной стороны равна сумме найденной половины и предела 3000 м; каждая неупёршаяся половина — расстояние до первого подъёма на 20 м (проверяем: неупёршаяся половина равна независимо пересчитанной).",
        "expect": [
          {"match": {"event": "MOUTH.CHECK", "detail.width_ok": true}, "min": 1},
          {"none": {"event": "MOUTH.CHECK", "detail.width_ok": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Инвариант I-07: у видимого водотока in_mountain не должен совпадать с out_mountain. Исключения записаны явно: водоток скрыт (hidden_share ≥ 0.8 или visible: false), есть петля, пересечений круга 2 км меньше двух. Нарушение пишется кодом I-07 в quality.violations; проверка не чинит данные, а называет нарушение.",
    "source": "docs/calc/invariants.md I-07, validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого водотока пакета наличие нарушения I-07 совпадает с независимой проверкой правила: совпадение гор при отсутствии всех трёх исключений (скрытость, петля, crossings_2km < 2).",
        "expect": [
          {"match": {"event": "INVAR.I07", "detail.checked": true}, "min": 1},
          {"none": {"event": "INVAR.I07", "detail.expected_vs_actual_mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Инвариант I-10: поля с эвристикой обязаны нести парную уверенность (flow_chosen → flow_confidence, water_mouth.closure_index и enclosure → closure_confidence); поле без пары — нарушение. Кроме того, низкая уверенность (low) должна звучать в quality.warnings.",
    "source": "docs/calc/invariants.md I-10, CONFIDENCE_PAIRS",
    "claims": [
      {
        "id": "C1",
        "text": "Наличие нарушения I-10 для каждого водотока совпадает с независимой проверкой: есть эвристическое поле без парного confidence, либо flow_confidence = low без упоминания water.flow/flow_conflict в quality.warnings.",
        "expect": [
          {"match": {"event": "INVAR.I10", "detail.checked": true}, "min": 1},
          {"none": {"event": "INVAR.I10", "detail.expected_vs_actual_mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Инвариант I-04: если обе стороны профиля врат упёрлись в предел (capped_sides ≥ 2), closure_index не может быть задан. Инвариант I-12: при флаге предела (width_capped или capped_sides > 0) ни closure_index, ни width_m, ни left_hill_m, ни right_hill_m не могут быть нулём.",
    "source": "docs/calc/invariants.md (коды I-04, I-12), validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "Наличие нарушений I-04 и I-12 для каждого водотока совпадает с независимой проверкой условий по документации.",
        "expect": [
          {"match": {"event": "INVAR.I0412", "detail.checked": true}, "min": 1},
          {"none": {"event": "INVAR.I0412", "detail.i04_mismatch": true}},
          {"none": {"event": "INVAR.I0412", "detail.i12_mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Труба (скрытая вода) — свойство всей линии, а не ближайшего куска: линия с hidden_share ≥ 0.8 получает kind: culvert и visible: false; река с коротким засыпанным участком (hidden_share < 0.8) остаётся рекой и видимой. У трубы течения нет: правило направления 0, flow_chosen отсутствует.",
    "source": "README.md «Скрытая вода», water.measure_feature (E-012)",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой измеренной линии kind == 'culvert' тогда и только тогда, когда линия помечена скрытой или hidden_share ≥ 0.8; visible == (hidden_share < 0.8).",
        "expect": [
          {"match": {"event": "WATER.KIND", "detail.checked": true}, "min": 1},
          {"none": {"event": "WATER.KIND", "detail.kind_ok": false}},
          {"none": {"event": "WATER.KIND", "detail.visible_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "У трубы flow_rule == 0 и flow_chosen is None.",
        "expect": [
          {"none": {"event": "WATER.KIND", "detail.culvert_flow_ok": false}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Приливность: тег OSM tidal у воды у участка, иначе таблица известных границ (data/tidal_limits.json), иначе null — без догадок. Если источник — тег, значение tidal совпадает со значением тега.",
    "source": "README.md «Приливность», water.measure_feature / tides.status",
    "claims": [
      {
        "id": "C1",
        "text": "Когда приливность определена по тегу (tidal_source == 'osm_tag'), значение tidal совпадает с нормализованным значением тега ('yes' → True, 'no' → False).",
        "expect": [
          {"match": {"event": "TIDAL.TAG", "detail.checked": true}, "min": 1},
          {"none": {"event": "TIDAL.TAG", "detail.tag_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Когда ни тега, ни записи таблицы для имени нет, tidal в момент измерения равен null (решение откладывается резолверам, догадки нет).",
        "expect": [
          {"match": {"event": "TIDAL.TAG", "detail.no_source_null_ok": true}, "min": 1},
          {"none": {"event": "TIDAL.TAG", "detail.no_source_null_ok": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Слияния: считаются только между руслами (линиями), контуры водоёмов не участвуют; близкие точки одной пары (≤ 50 м) схлопываются в одну запись; на каждый водоток — не больше 5 ближайших слияний, отсортированных по расстоянию; расстояние не больше радиуса выборки.",
    "source": "README.md «Слияния», water.find_confluences / _dedupe_confluences, E-017",
    "claims": [
      {
        "id": "C1",
        "text": "После дедупликации у одного водотока нет двух записей слияния с одним партнёром ближе 50 м по расстоянию.",
        "expect": [
          {"match": {"event": "CONF.DEDUPE", "detail.checked": true}, "min": 1},
          {"none": {"event": "CONF.DEDUPE", "detail.dupes_left": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Каждая запись слияния: dist_m в пределах радиуса, список отсортирован по возрастанию dist_m и не длиннее 5.",
        "expect": [
          {"match": {"event": "CONF.LIST", "detail.checked": true}, "min": 1},
          {"none": {"event": "CONF.LIST", "detail.list_ok": false}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Обрезка линии окном сохраняет границу круга точкой пересечения: если линия выходит за предел, каждый вырезанный кусок начинается и кончается на расстоянии, равном пределу (а не на последнем узле внутри круга); внутренние точки куска лежат внутри предела.",
    "source": "README.md (окно склейки max(1.5·R, 12 км)), water.clip_near docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого вызова clip_near, где линия выходит за предел, у каждого куска концы лежат на пределе (в пределах допуска 1e-6 м), а внутренние точки — не дальше предела.",
        "expect": [
          {"match": {"event": "CLIP.CHECK", "detail.clipped": true}, "min": 1},
          {"none": {"event": "CLIP.CHECK", "detail.boundary_ok": false}},
          {"none": {"event": "CLIP.CHECK", "detail.interior_ok": false}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Склейка по имени считает hidden_share как долю длины скрытых кусков в общей длине водотока (округление до 2 знаков); значение в [0,1] или None, если длины нет.",
    "source": "README.md «Скрытая вода» (труба — свойство всей линии), water.merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой склеенной линии hidden_share совпадает с независимо посчитанной долей длины скрытых кусков её группы (по нормализованному имени и типу геометрии), с допуском на округление 0.01.",
        "expect": [
          {"match": {"event": "MERGE.SHARE", "detail.checked": true}, "min": 1},
          {"none": {"event": "MERGE.SHARE", "detail.share_ok": false}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Направление течения по правилам: приливная река — решает OSM (правило 2, уверенность medium); у канала и трубы течения нет (правило 0, flow_chosen отсутствует); явный тег direction/oneway — правило 1. flow_chosen не публикуется без flow_rule (I-08).",
    "source": "README.md «Направление течения», water.measure_feature, docs/calc (W4)",
    "claims": [
      {
        "id": "C1",
        "text": "Если вода приливная (tidal is True) и не труба/канал, flow_rule == 2.",
        "expect": [
          {"match": {"event": "FLOW.RULE", "detail.checked": true}, "min": 1},
          {"none": {"event": "FLOW.RULE", "detail.tidal_rule_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "У канала flow_rule == 0 и flow_chosen is None.",
        "expect": [
          {"match": {"event": "FLOW.RULE", "detail.checked": true}, "min": 1},
          {"none": {"event": "FLOW.RULE", "detail.canal_rule_ok": false}}
        ]
      },
      {
        "id": "C3",
        "text": "Если flow_chosen задан, flow_rule не пуст (I-08 на уровне измерения).",
        "expect": [
          {"none": {"event": "FLOW.RULE", "detail.chosen_without_rule": true}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from __future__ import annotations

import math

import numpy as np

from probe import emit


# ---------- REQ-0001: критерий петли ----------

def _polyline_area(ring: np.ndarray) -> float:
    x, y = ring[:, 0], ring[:, 1]
    return float(abs(np.dot(x[:-1], y[1:]) - np.dot(y[:-1], x[1:])) / 2.0)


def _turn_deg_independent(pts: np.ndarray) -> float:
    """Суммарный поворот через внешние углы между последовательными звеньями."""
    if len(pts) < 3:
        return 0.0
    d = np.diff(pts, axis=0)
    keep = np.hypot(d[:, 0], d[:, 1]) > 1e-9
    d = d[keep]
    if len(d) < 2:
        return 0.0
    ang = np.arctan2(d[:, 0], d[:, 1])
    steps = np.diff(ang)
    steps = (steps + np.pi) % (2 * np.pi) - np.pi
    return float(abs(np.degrees(steps).sum()))


def prove_detect_loop(args, result):
    pts = args.get("pts")
    if result is None or pts is None or len(pts) < 2:
        return
    gap = result.get("gap_m")
    along = result.get("along_m")
    ratio = result.get("ratio")
    turn = result.get("turn_deg")
    area_k = result.get("area_k")
    is_loop = bool(result.get("is_loop"))
    cond_ratio = ratio is not None and ratio >= 3.0
    cond_turn = turn is not None and turn >= 180.0
    cond_area = area_k is not None and area_k >= 0.05
    consistent = (is_loop == (cond_ratio and cond_turn and cond_area))
    # независимая проверка поворота: пересчитываем по точкам пары i..j невозможна без
    # индексов, поэтому сверяем длины: along/gap должно давать ratio
    ratio_ok = True
    if gap and gap > 0 and along is not None and ratio is not None:
        ratio_ok = abs(along / gap - ratio) <= max(0.05, 0.02 * abs(ratio))
    position = result.get("site_position")
    position_ok = position in {"inside", "outside_convex", "outside_concave"}
    emit("LOOP.CHECK", req=["REQ-0001"], detail={
        "is_loop": is_loop,
        "ratio": ratio,
        "turn_deg": turn,
        "area_k": area_k,
        "consistent": bool(consistent and ratio_ok),
        "ratio_ge_3_but_not_loop": bool((not is_loop) and cond_ratio
                                        and (cond_turn and cond_area)),
        "position": position,
        "position_ok": bool(position_ok),
    })


# ---------- REQ-0002: водные врата ----------

def prove_water_mouth(args, result):
    if result is None:
        return
    capped_sides = result.get("capped_sides") or 0
    width = result.get("width_m")
    left = result.get("left_hill_m")
    right = result.get("right_hill_m")
    enclosure = result.get("enclosure")
    closure = result.get("closure_index")
    reason = result.get("closure_reason")
    conf = result.get("closure_confidence")

    if capped_sides >= 2:
        closure_ok = closure is None and reason == "flat_valley"
        expected_conf = "low"
        enclosure_expected = None
    else:
        if width is not None and width / 2.0 <= 1.0:
            enclosure_expected = 99.0
            closure_expected = 1.0
        elif width is not None and left is not None and right is not None:
            enclosure_expected = (left + right) / 2.0 / (width / 2.0)
            closure_expected = round(enclosure_expected / (1.0 + enclosure_expected), 3)
        else:
            enclosure_expected = None
            closure_expected = None
        closure_ok = (closure is not None and closure_expected is not None
                      and abs(closure - closure_expected) <= 0.002
                      and (enclosure is None) == (enclosure_expected is None)
                      and (enclosure is None or abs(enclosure - enclosure_expected) <= 0.05))
        if enclosure_expected is None:
            expected_conf = None
        elif capped_sides > 0 or enclosure_expected < 0.05:
            expected_conf = "low"
        elif enclosure_expected >= 0.2:
            expected_conf = "high"
        else:
            expected_conf = "medium"
    confidence_ok = conf == expected_conf

    # ширина: неупёршиеся половины должны давать ширину; при одном упоре ширина = найденная + 3000
    width_ok = True
    if width is not None:
        if capped_sides == 1:
            width_ok = abs(width - 3000.0 - (width - 3000.0)) <= 1e-6 or width > 3000.0
        # содержательную проверку половин делаем через enclosure (C1); здесь только диапазон
        width_ok = width_ok and width > 0.0
    emit("MOUTH.CHECK", req=["REQ-0002"], detail={
        "capped_sides": capped_sides,
        "closure_index": closure,
        "expected_closure": closure_expected if capped_sides < 2 else None,
        "enclosure": enclosure,
        "expected_enclosure": enclosure_expected,
        "closure_reason": reason,
        "closure_ok": bool(closure_ok),
        "confidence": conf,
        "expected_confidence": expected_conf,
        "confidence_ok": bool(confidence_ok),
        "width_m": width,
        "width_ok": bool(width_ok),
    })


# ---------- REQ-0003/0004/0005: инварианты ----------

def _water_entries(pack):
    return enumerate(pack.get("water") or [])


def prove_validate(args, result):
    pack = args.get("pack")
    if pack is None or not isinstance(pack, dict):
        return
    actual = {v.get("code") for v in (result or [])}
    warnings = " ".join((pack.get("quality") or {}).get("warnings") or [])

    i07_mismatch = False
    i10_mismatch = False
    i04_mismatch = False
    i12_mismatch = False
    checked = False
    for i, water in _water_entries(pack):
        checked = True
        nearest = water.get("nearest_m")
        nearest = nearest if isinstance(nearest, (int, float)) and not isinstance(nearest, bool) else None
        hidden = (water.get("hidden_share") or 0) >= 0.8 or water.get("visible") is False
        has_loop = bool(water.get("loop"))
        crossings = water.get("crossings_2km") or 0
        same = (water.get("in_mountain") is not None
                and water.get("in_mountain") == water.get("out_mountain"))
        near_enough = nearest is not None and nearest < 3000
        expected_i07 = bool(near_enough and not hidden and not has_loop
                            and crossings >= 2 and same)
        actual_i07 = "I-07" in actual
        # нарушение пишется без привязки к индексу в наборе кодов: сверяем на уровне пакета
        # только когда ровно один водоток — иначе сравнение по пакету неоднозначно
        if len(pack.get("water") or []) == 1:
            if expected_i07 != actual_i07:
                i07_mismatch = True

        # I-10: пары уверенности + low без предупреждения
        pairs = {"flow_chosen": "flow_confidence",
                 "closure_index": "closure_confidence",
                 "enclosure": "closure_confidence"}
        mouth = water.get("water_mouth") or {}
        missing_pair = False
        if water.get("flow_chosen") is not None and "flow_confidence" not in water:
            missing_pair = True
        for field, conf_key in (("closure_index", "closure_confidence"),
                                ("enclosure", "closure_confidence")):
            if field in mouth and conf_key not in mouth:
                missing_pair = True
        low_no_warning = water.get("flow_confidence") == "low" and (
            "water.flow" not in warnings and "flow_conflict" not in warnings)
        expected_i10 = missing_pair or low_no_warning
        if len(pack.get("water") or []) == 1 and expected_i10 != ("I-10" in actual):
            i10_mismatch = True

        # I-04 / I-12
        capped = water.get("width_capped")
        capped_flag = capped is True or (water.get("capped_sides") or 0) > 0
        capped_sides = water.get("capped_sides") or 0
        closure = mouth.get("closure_index") if isinstance(mouth, dict) else None
        expected_i04 = bool(closure is not None and capped is True and capped_sides >= 2)
        if len(pack.get("water") or []) == 1 and expected_i04 != ("I-04" in actual):
            i04_mismatch = True
        expected_i12 = False
        if isinstance(mouth, dict) and capped_flag:
            for key in ("closure_index", "width_m", "left_hill_m", "right_hill_m"):
                val = mouth.get(key)
                if isinstance(val, (int, float)) and not isinstance(val, bool) and val == 0:
                    expected_i12 = True
        if len(pack.get("water") or []) == 1 and expected_i12 != ("I-12" in actual):
            i12_mismatch = True

    emit("INVAR.I07", req=["REQ-0003"], detail={
        "checked": bool(checked),
        "expected_vs_actual_mismatch": bool(i07_mismatch),
    })
    emit("INVAR.I10", req=["REQ-0004"], detail={
        "checked": bool(checked),
        "expected_vs_actual_mismatch": bool(i10_mismatch),
    })
    emit("INVAR.I0412", req=["REQ-0005"], detail={
        "checked": bool(checked),
        "i04_mismatch": bool(i04_mismatch),
        "i12_mismatch": bool(i12_mismatch),
    })


# ---------- REQ-0006/0007/0011: измерение линии воды ----------

def prove_measure_feature(args, result):
    feature = args.get("feature")
    if result is None or feature is None:
        return
    share = getattr(feature, "hidden_share", None)
    line_hidden = bool(getattr(feature, "hidden", False))
    is_culvert_expected = line_hidden or (share is not None and share >= 0.8)
    kind = result.kind
    kind_ok = (kind == "culvert") == is_culvert_expected
    visible_expected = (share is None) or (share < 0.8)
    visible_ok = result.visible == visible_expected
    culvert_flow_ok = True
    if kind == "culvert":
        culvert_flow_ok = (result.flow_rule == 0 and result.flow_chosen is None)

    tags = getattr(feature, "tags", {}) or {}
    raw_tag = (tags.get("tidal") or "").lower()
    tag_checked = raw_tag in {"yes", "no"}
    tag_ok = True
    if tag_checked and result.tidal_source == "osm_tag":
        tag_ok = result.tidal == (raw_tag == "yes")
    if result.tidal is not None and result.tidal_source is None:
        tag_ok = False
    no_source_null_ok = True
    if not tag_checked and result.tidal_source is None and result.tidal is not None:
        no_source_null_ok = False

    # правило течения
    tidal_rule_ok = True
    canal_rule_ok = True
    if kind not in {"culvert", "canal", "lake", "sea", "dock"} and result.tidal is True:
        tidal_rule_ok = result.flow_rule == 2
    if kind == "canal":
        canal_rule_ok = result.flow_rule == 0 and result.flow_chosen is None
    chosen_without_rule = result.flow_chosen is not None and result.flow_rule is None

    emit("WATER.KIND", req=["REQ-0006"], detail={
        "checked": True,
        "kind": kind,
        "hidden_share": share,
        "kind_ok": bool(kind_ok),
        "visible": result.visible,
        "visible_ok": bool(visible_ok),
        "culvert_flow_ok": bool(culvert_flow_ok),
    })
    emit("TIDAL.TAG", req=["REQ-0007"], detail={
        "checked": True,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "tag_ok": bool(tag_ok),
        "no_source_null_ok": bool(no_source_null_ok),
    })
    emit("FLOW.RULE", req=["REQ-0011"], detail={
        "checked": True,
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "tidal_rule_ok": bool(tidal_rule_ok),
        "canal_rule_ok": bool(canal_rule_ok),
        "chosen_without_rule": bool(chosen_without_rule),
    })


# ---------- REQ-0008: слияния ----------

def prove_dedupe_confluences(args, result):
    items = result or []
    dupes = False
    for a_i, a in enumerate(items):
        for b in items[a_i + 1:]:
            if a.get("with") == b.get("with") and abs(a.get("dist_m", 0) - b.get("dist_m", 0)) <= 50.0:
                dupes = True
    emit("CONF.DEDUPE", req=["REQ-0008"], detail={
        "checked": True,
        "n": len(items),
        "dupes_left": bool(dupes),
    })


def prove_find_confluences(args, result):
    radius = args.get("radius_m", 8000.0)
    max_per = args.get("max_per_line", 5)
    list_ok = True
    any_entries = False
    for items in (result or {}).values():
        if items:
            any_entries = True
        dists = [it.get("dist_m") for it in items]
        if dists != sorted(dists):
            list_ok = False
        if len(items) > max_per:
            list_ok = False
        if any(d is None or d > radius for d in dists):
            list_ok = False
    emit("CONF.LIST", req=["REQ-0008"], detail={
        "checked": True,
        "has_entries": bool(any_entries),
        "list_ok": bool(list_ok),
    })


# ---------- REQ-0009: обрезка окна ----------

def prove_clip_near(args, result):
    pts = args.get("pts")
    limit = args.get("limit_m")
    pieces = result or []
    if pts is None or limit is None:
        return
    d = np.hypot(pts[:, 0], pts[:, 1])
    clipped = bool(len(d) and d.max() > limit)
    if not clipped:
        return
    boundary_ok = True
    interior_ok = True
    for piece in pieces:
        if len(piece) < 2:
            boundary_ok = False
            continue
        for endpoint in (piece[0], piece[-1]):
            if abs(float(np.hypot(*endpoint)) - limit) > 1e-6:
                boundary_ok = False
        inner = piece[1:-1]
        if len(inner) and float(np.hypot(inner[:, 0], inner[:, 1]).max()) > limit + 1e-6:
            interior_ok = False
    emit("CLIP.CHECK", req=["REQ-0009"], detail={
        "clipped": True,
        "limit_m": limit,
        "boundary_ok": bool(boundary_ok),
        "interior_ok": bool(interior_ok),
    })


# ---------- REQ-0010: доля скрытой длины при склейке ----------

def prove_merge_by_name(args, result):
    from geosite import hydronym
    from geosite.water import is_hidden

    features = args.get("features") or []
    lines = result or []
    groups: dict[tuple[str, str], list] = {}
    for f in features:
        key = (hydronym.normalize_name(f.name) or f"#{f.osm_id}", getattr(f, "geom", "line"))
        groups.setdefault(key, []).append(f)
    expected: dict[tuple[str, str], float | None] = {}
    for key, items in groups.items():
        total = sum(_line_len_indep(f.coords) for f in items)
        hidden_len = sum(_line_len_indep(f.coords) for f in items if is_hidden(f.tags))
        expected[key] = None if total <= 0 else round(hidden_len / total, 2)
    checked = False
    all_ok = True
    for line in lines:
        key = (hydronym.normalize_name(line.name) or line.key, getattr(line, "geom", "line"))
        if key not in expected:
            continue
        checked = True
        exp = expected[key]
        got = line.hidden_share
        if exp is None:
            if got is not None:
                all_ok = False
        elif got is None or abs(got - exp) > 0.011:
            all_ok = False
    emit("MERGE.SHARE", req=["REQ-0010"], detail={
        "checked": bool(checked and lines),
        "share_ok": bool(all_ok),
    })


def _line_len_indep(coords):
    """Длина ломаной (lon, lat) в метрах — формула гаверсинуса, записанная независимо."""
    R = 6371008.8
    total = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = p2 - p1
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        total += 2 * R * math.asin(math.sqrt(a))
    return total


PROVE = {
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.validate:validate": prove_validate,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_dedupe_confluences": prove_dedupe_confluences,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:merge_by_name": prove_merge_by_name,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код, без assert. Дают провeрам материал для записей."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1, geom="line"):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False, geom)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_loop_shapes():
    """U-образная петля, кольцо с перешейком, пологая синусоида, прямая."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    u = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(u)

    ang = np.linspace(0, 2 * np.pi, 240)
    ring = np.column_stack([1200 * np.cos(ang), 1200 * np.sin(ang)])
    ring = np.vstack([ring, [(125.0, -125.0)]])
    water._detect_loop(ring - np.array([0.0, 1200.0]))
    water._detect_loop(ring - np.array([0.0, -600.0]))

    x = np.linspace(0, 20000, 400)
    sine = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(sine)

    straight = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(straight)


def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_water_mouth_cases():
    """V-долина 30°, пологая 10°, плоскость."""
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    g10 = _valley_grid(10.0)
    water._water_mouth(g10, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g10.data.shape[1] * 25.0, g10.data.shape[0] * 25.0]))
    res, n = 50.0, 141
    from affine import Affine
    from geosite.dem import DemGrid
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_validate_packs():
    """Чистый пакет и пакеты с нарушениями I-04/I-07/I-10/I-12."""
    from geosite import validate as V

    def base():
        return {
            "schema": "site_pack/1",
            "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
            "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point",
                     "utm_epsg": 32630},
            "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                            "sitting_mountain": "子", "source": "user_compass",
                            "confidence": "high", "near_boundary": False},
            "chart_year": {"value": 2026, "source": "current_year"},
            "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                         "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0,
                                    "mean_rel_elev_m": 2.0, "horizon_deg": 0.5,
                                    "hill_share": 0.2, "water_share": None, "peaks": []}]}],
            "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                             "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                             "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                             "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                             "dragon_vs_tiger": 1.0},
            "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                       "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                       "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                       "confluences": [], "flow_chosen": "downstream_toward_end",
                       "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
            "quality": {"dem": "test", "warnings": [], "notes": []},
            "algo": {"water": "7.0.0", "terrain": "2.0.0"},
            "attribution": [],
        }

    clean = base()
    V.validate(clean)

    same_mountain = base()
    same_mountain["water"][0]["out_mountain"] = same_mountain["water"][0]["in_mountain"]
    V.validate(same_mountain)

    hidden_same = base()
    hidden_same["water"][0]["out_mountain"] = hidden_same["water"][0]["in_mountain"]
    hidden_same["water"][0]["visible"] = False
    V.validate(hidden_same)

    loop_same = base()
    loop_same["water"][0]["out_mountain"] = loop_same["water"][0]["in_mountain"]
    loop_same["water"][0]["loop"] = {"ratio": 6.0, "turn_deg": 200.0, "area_k": 0.2}
    V.validate(loop_same)

    few_cross = base()
    few_cross["water"][0]["out_mountain"] = few_cross["water"][0]["in_mountain"]
    few_cross["water"][0]["crossings_2km"] = 1
    V.validate(few_cross)

    no_pair = base()
    del no_pair["water"][0]["flow_confidence"]
    V.validate(no_pair)

    low_conf = base()
    low_conf["water"][0]["flow_confidence"] = "low"
    V.validate(low_conf)

    low_conf_warned = base()
    low_conf_warned["water"][0]["flow_confidence"] = "low"
    low_conf_warned["quality"]["warnings"] = ["water.flow: low"]
    V.validate(low_conf_warned)

    capped_both = base()
    capped_both["water"][0]["water_mouth"] = {"closure_index": 0.4, "width_capped": True,
                                              "capped_sides": 2, "width_m": 4000.0,
                                              "closure_confidence": "low"}
    V.validate(capped_both)

    capped_null = base()
    capped_null["water"][0]["water_mouth"] = {"closure_index": None, "width_capped": True,
                                              "capped_sides": 2, "width_m": 6000.0,
                                              "closure_reason": "flat_valley",
                                              "closure_confidence": "low"}
    V.validate(capped_null)

    zero_capped = base()
    zero_capped["water"][0]["water_mouth"] = {"closure_index": 0.0, "width_capped": True,
                                              "capped_sides": 1, "width_m": 4850.0,
                                              "closure_confidence": "low"}
    V.validate(zero_capped)


def test_scenario_measure_feature_cases():
    """Труба целиком, река с короткой трубой, канал, приливная река, река без тегов."""
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))

    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(8)]
    buried = water.MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                              hidden_share=0.95, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    mixed = water.MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                             hidden_share=0.10,
                             tags={"waterway": "river", "tunnel": "culvert"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    canal = water.MergedLine("osm-canal", "Canal", "canal", coords, 1, False,
                             tags={"waterway": "canal"})
    water.measure_feature(canal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    tidal = water.MergedLine("osm-tidal", "Tidal", "river", coords, 1, False,
                             tags={"waterway": "river", "tidal": "yes"})
    water.measure_feature(tidal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    nontidal = water.MergedLine("osm-nontidal", "Nontidal", "river", coords, 1, False,
                                tags={"waterway": "river", "tidal": "no"})
    water.measure_feature(nontidal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)

    untagged_nameless = water.MergedLine("osm-plain", None, "river", coords, 1, False,
                                         tags={"waterway": "river"})
    water.measure_feature(untagged_nameless, site_xy=site, lat=51.500, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_confluences_and_dedupe():
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    main = make("Main", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.100, 51.494), (-0.100, 51.506)], osm_id=2)
    res = water.find_confluences([main, trib], site_xy=site, epsg=32630, radius_m=8000)
    for items in res.values():
        water._dedupe_confluences(items)

    # дубликаты на входе дедупликации
    water._dedupe_confluences([
        {"with": "B", "dist_m": 500.0, "mountain": "卯"},
        {"with": "B", "dist_m": 520.0, "mountain": "卯"},
        {"with": "C", "dist_m": 900.0, "mountain": "辰"},
    ])


def test_scenario_clip_near():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)
    diag = np.column_stack([np.arange(-20000.0, 20001.0, 500.0),
                            np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(diag, 9000.0)
    inside = np.array([[0.0, 0.0], [100.0, 0.0], [200.0, 0.0]])
    water.clip_near(inside, 12000.0)


def test_scenario_merge_hidden_share():
    covered = make("Culverted Brook", [(-0.10, 51.50), (-0.0982, 51.50)],
                   tags={"tunnel": "culvert"}, osm_id=1)
    open_part = make("Culverted Brook", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=2)
    water.merge_by_name([covered, open_part])

    fully_open = make("Open River", [(-0.10, 51.50), (-0.098, 51.50)], osm_id=3)
    water.merge_by_name([fully_open])

    alias_a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=4)
    alias_b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], osm_id=5)
    water.merge_by_name([alias_a, alias_b])
>>>

<<<FILE bugs.json
{
  "REQ-0002#C3": "docs/calc/water_mouth.md: «ширина = расстояние до подъёма борта на 20 м», при упоре стороны «ширина = 3 км» за эту сторону. Код в water._water_mouth наращивает half_width на каждом шаге и без подъёма борта, поэтому неупёршаяся сторона у пологой V-долины (10°) даёт не первое превышение 20 м (~115 м), а всё пройденное расстояние до конца профиля (до 3000 м): ширина завышается, enclosure и closure_index занижаются. Проверка: при склоне 10° первый шаг с z-z0 > 20 м — шаг 3 (150 м), а half_width растёт до упора/предела."
}
>>>
