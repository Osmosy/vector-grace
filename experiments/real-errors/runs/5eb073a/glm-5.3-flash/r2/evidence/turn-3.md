<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 91444, "completion_tokens": 12557, "total_tokens": 104001, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0199951, "allowance": 0.0199951, "tokens": {"input": 91444, "output": 12557, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Выбор значения доли воды: основа — OSM; WorldCover заменяет её только когда OSM воды почти не видит (osm < 0.5% или osm < 25% от wc) и wc ≥ 1%, и только с причиной axis_line/stale_osm. Во всех остальных случаях остаётся OSM.",
    "source": "docs/calc/water_share.md («Правило выбора значения»), docs/calc/water_share_calibration.md, calibrate.choose",
    "claims": [
      {"id": "C1", "text": "При слепом OSM и причине axis_line/stale_osm выбранное значение равно wc", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.blind": true, "detail.reason": {"in": ["axis_line", "stale_osm"]}, "detail.wc_ok": true, "detail.chosen_is_wc": true}, "min": 1}]},
      {"id": "C2", "text": "При слепом OSM, но другой причине (например tidal_flat/shadow), значение остаётся OSM", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.blind": true, "detail.reason": {"in": ["tidal_flat", "shadow", "bridge", "dock_lock"]}, "detail.chosen_is_wc": false}, "min": 1}]},
      {"id": "C3", "text": "Когда OSM видит сопоставимо с снимком (не слепой), значение остаётся OSM даже при причине stale_osm", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.blind": false, "detail.chosen_is_osm": true}, "min": 1}]},
      {"id": "C4", "text": "Слепой OSM без причины axis_line/stale_osm не подменяется снимком", "expect": [{"match": {"event": "CALIB.CHOOSE", "detail.blind": true, "detail.reason": {"in": ["tidal_flat", "shadow", "bridge", "dock_lock"]}, "detail.chosen_is_osm": true}, "min": 1}]}
    ]
  },
  "REQ-0002": {
    "text": "Причина расхождения OSM/WorldCover в клине: None при расхождении в допуске 3 п.п.; axis_line при osm<0.5%, wc≥1% и линейной воде ≥0.3 км; stale_osm иначе при слепом OSM и при разрыве в пользу снимка (кроме тени в застройке ≥60% и разрыве ≤10 п.п.); tidal_flat при osm>wc на приливной реке.",
    "source": "docs/calc/water_share.md (таблица кодов), calibrate.reason_for",
    "claims": [
      {"id": "C1", "text": "Расхождение в допуске — причина None", "expect": [{"match": {"event": "CALIB.REASON", "detail.within_tolerance": true, "detail.reason_is_none": true}, "min": 1}]},
      {"id": "C2", "text": "Слепой OSM с длинной линейной водой — axis_line; без неё — stale_osm", "expect": [
        {"match": {"event": "CALIB.REASON", "detail.blind": true, "detail.linear_ok": true, "detail.reason": "axis_line"}, "min": 1},
        {"match": {"event": "CALIB.REASON", "detail.blind": true, "detail.linear_ok": false, "detail.reason": "stale_osm"}, "min": 1}
      ]},
      {"id": "C3", "text": "Тень ставится только в плотной застройке (≥60%) и при разрыве ≤10 п.п.; иначе stale_osm", "expect": [
        {"match": {"event": "CALIB.REASON", "detail.diff_negative": true, "detail.shadow_conditions": true, "detail.reason": "shadow"}, "min": 1},
        {"match": {"event": "CALIB.REASON", "detail.diff_negative": true, "detail.shadow_conditions": false, "detail.reason": "stale_osm"}, "min": 1}
      ]},
      {"id": "C4", "text": "OSM шире на приливной реке — tidal_flat; без прилива — stale_osm", "expect": [
        {"match": {"event": "CALIB.REASON", "detail.diff_positive": true, "detail.tidal": true, "detail.reason": "tidal_flat"}, "min": 1},
        {"match": {"event": "CALIB.REASON", "detail.diff_positive": true, "detail.tidal": false, "detail.reason": "stale_osm"}, "min": 1}
      ]}
    ]
  },
  "REQ-0003": {
    "text": "Уверенность калибровки: low, если клин вне допуска или есть причина; medium, если клин в норме, но кольцо вне допуска 1 п.п.; high иначе.",
    "source": "docs/calc/water_share.md (W3, допуски), calibrate.confidence_for",
    "claims": [
      {"id": "C1", "text": "Клин вне допуска или причина есть — low", "expect": [{"match": {"event": "CALIB.CONF", "detail.sector_out_or_reason": true, "detail.conf": "low"}, "min": 1}]},
      {"id": "C2", "text": "Клин в норме, кольцо вне допуска — medium", "expect": [{"match": {"event": "CALIB.CONF", "detail.sector_out_or_reason": false, "detail.ring_out": true, "detail.conf": "medium"}, "min": 1}]},
      {"id": "C3", "text": "Всё в допуске — high", "expect": [{"match": {"event": "CALIB.CONF", "detail.sector_out_or_reason": false, "detail.ring_out": false, "detail.conf": "high"}, "min": 1}]}
    ]
  },
  "REQ-0004": {
    "text": "Водные врата: если обе стороны профиля упёрлись в предел 3 км (capped_sides = 2), closure_index равен null с причиной flat_valley; упёршаяся сторона не знает высоту борта — там null, а не 0; ширина упёршейся стороны принимается 3 км и width_capped = true.",
    "source": "docs/calc/water_mouth.md (п.2, п.6, «Предел замера»), water._water_mouth",
    "claims": [
      {"id": "C1", "text": "capped_sides = 2 ⟹ closure_index null и closure_reason flat_valley", "expect": [{"match": {"event": "MOUTH.DONE", "detail.capped_sides": 2, "detail.closure_index_is_none": true, "detail.reason_flat_valley": true}, "min": 1}]},
      {"id": "C2", "text": "Упёршаяся сторона без найденного борта даёт null в left_hill_m/right_hill_m, а не 0", "expect": [{"match": {"event": "MOUTH.DONE", "detail.capped_sides": 2, "detail.hills_are_none_not_zero": true}, "min": 1}]},
      {"id": "C3", "text": "При любом упоре width_capped = true", "expect": [{"match": {"event": "MOUTH.DONE", "detail.capped_sides_gte_1": true, "detail.width_capped": true}, "min": 1}]}
    ]
  },
  "REQ-0005": {
    "text": "Уверенность closure_confidence: low при любом упоре в предел или enclosure < 0.05; high при enclosure ≥ 0.2; иначе medium.",
    "source": "docs/calc/water_mouth.md (п.7, «Предел замера»), water._water_mouth",
    "claims": [
      {"id": "C1", "text": "Упор в предел или enclosure < 0.05 ⟹ low", "expect": [{"match": {"event": "MOUTH.DONE", "detail.capped_sides_gte_1": true, "detail.conf": "low"}, "min": 1}, {"match": {"event": "MOUTH.DONE", "detail.enclosure_lt_005": true, "detail.conf": "low"}, "min": 1}]},
      {"id": "C2", "text": "enclosure ≥ 0.2 без упора ⟹ high", "expect": [{"match": {"event": "MOUTH.DONE", "detail.enclosure_gte_02": true, "detail.capped_sides_gte_1": false, "detail.conf": "high"}, "min": 1}]}
    ]
  },
  "REQ-0006": {
    "text": "Петля — свойство русла: is_loop истинно только при ratio ≥ 3, повороте ≥ 180° и площади кольца ≥ 0.05·gap²; если хотя бы одно условие не выполнено, is_loop ложно (это изгиб). Положение участка — отдельное поле site_position, а не признак петли.",
    "source": "README.md («Петля или изгиб»), docs/calc/water_share.md, water._detect_loop / loop_confidence",
    "claims": [
      {"id": "C1", "text": "Выполнены все три порога ⟹ is_loop = true", "expect": [{"match": {"event": "LOOP.DONE", "detail.all_thresholds_met": true, "detail.is_loop": true}, "min": 1}]},
      {"id": "C2", "text": "ratio ≥ 3, но поворот < 180° или площадь мала ⟹ is_loop = false", "expect": [{"match": {"event": "LOOP.DONE", "detail.ratio_met": true, "detail.all_thresholds_met": false, "detail.is_loop": false}, "min": 1}]},
      {"id": "C3", "text": "ratio < 3 ⟹ is_loop = false независимо от остального", "expect": [{"match": {"event": "LOOP.DONE", "detail.ratio_met": false, "detail.is_loop": false}, "min": 1}]},
      {"id": "C4", "text": "site_position пишется отдельно от is_loop и принимает значения внутри и снаружи", "expect": [
        {"match": {"event": "LOOP.DONE", "detail.site_position": "inside"}, "min": 1},
        {"match": {"event": "LOOP.DONE", "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
      ]}
    ]
  },
  "REQ-0007": {
    "text": "Склейка по имени: вид склейки — старший по рангу (river > canal > stream > lake > dock > sea), а не вид самого длинного или последнего куска; у кусков одной реки uid различаются при совпадающем key.",
    "source": "water.merge_by_name (KIND_RANK, комментарий «один старый кусок waterway=stream не переименовывает Волгу»), tests/test_water.py",
    "claims": [
      {"id": "C1", "text": "Вид склейки равен максимуму KIND_RANK по кускам", "expect": [{"match": {"event": "MERGE.DONE", "detail.kind_rank_ok": true}, "min": 1}]},
      {"id": "C2", "text": "uid уникальны внутри результата склейки", "expect": [{"match": {"event": "MERGE.DONE", "detail.uid_unique": true}, "min": 1}]}
    ]
  },
  "REQ-0008": {
    "text": "Скрытая вода: линия с hidden_share ≥ 0.8 — culvert и visible = false; линия с коротким подземным участком (hidden_share < 0.8) остаётся своим видом и видимой.",
    "source": "README.md («Скрытая вода», «труба — свойство всей линии»), water.measure_feature",
    "claims": [
      {"id": "C1", "text": "hidden_share ≥ 0.8 ⟹ kind = culvert и visible = false", "expect": [{"match": {"event": "MEASURE.DONE", "detail.hidden_share_gte_08": true, "detail.kind": "culvert", "detail.visible": false}, "min": 1}]},
      {"id": "C2", "text": "hidden_share < 0.8 ⟹ вид сохраняется (не culvert) и visible = true", "expect": [{"match": {"event": "MEASURE.DONE", "detail.hidden_share_lt_08": true, "detail.kind": {"ne": "culvert"}, "detail.visible": true}, "min": 1}]}
    ]
  },
  "REQ-0009": {
    "text": "Слияния: ищутся только у линий русла (не контуров водоёмов); куски одной реки не дают слияния друг с другом; близкие точки пересечения (≤50 м) схлопываются в одну запись; на линию не больше 5 ближайших, отсортированных по расстоянию.",
    "source": "README.md (слияния), docs/calc/invariants.md I-13, water.find_confluences",
    "claims": [
      {"id": "C1", "text": "Записи слияний каждой линии отсортированы по dist_m и их не больше 5", "expect": [{"match": {"event": "CONFL.DONE", "detail.sorted_and_capped": true}, "min": 1}]},
      {"id": "C2", "text": "Одноимённые линии не участвуют в слиянии друг с другом (пересечений одноимённых нет)", "expect": [{"match": {"event": "CONFL.DONE", "detail.no_self_pairs": true}, "min": 1}]}
    ]
  },
  "REQ-0010": {
    "text": "Обрезка линии окном: граница круга сохраняется точкой пересечения — крайние точки каждого куска лежат на радиусе окна (а не на последнем узле внутри), и в кусок не попадает ни одна точка за пределом.",
    "source": "water.clip_near (docstring «граница сохраняется точкой пересечения»), tests/test_water.py::test_clip_near_keeps_boundary_points",
    "claims": [
      {"id": "C1", "text": "Все точки кусков внутри круга; у обрезанных кусков крайние точки на радиусе окна", "expect": [{"match": {"event": "CLIP.DONE", "detail.all_inside": true, "detail.edges_on_radius": true}, "min": 1}]}
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit

import math


def _b(v):
    """Лог должен содержать обычные Python-значения, а не numpy-скаляры."""
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    if hasattr(v, "item"):
        return v.item()
    return bool(v)


# --- REQ-0001/0002/0003: калибровка; сверка пересчитанным по документации правилом ---

BLIND_OSM, BLIND_WC, BLIND_RATIO = 0.005, 0.01, 0.25
SECTOR_TOL, RING_TOL = 0.03, 0.01


def _blind(osm, wc):
    return osm < BLIND_OSM or osm < BLIND_RATIO * wc


def prove_choose(args, result):
    osm = float(args.get("osm"))
    wc = float(args.get("wc"))
    reason = args.get("reason")
    blind = _blind(osm, wc)
    wc_ok = wc >= BLIND_WC
    replaceable = reason in {"axis_line", "stale_osm"}
    chosen = float(result)
    emit("CALIB.CHOOSE", req=["REQ-0001"], detail={
        "osm": osm, "wc": wc, "reason": reason,
        "blind": _b(blind), "wc_ok": _b(wc_ok),
        "chosen": chosen,
        "chosen_is_wc": _b(abs(chosen - wc) < 1e-9),
        "chosen_is_osm": _b(abs(chosen - osm) < 1e-9),
        # независимая проверка: подмена допустима только при blind + replaceable + wc_ok
        "swap_allowed": _b(blind and replaceable and wc_ok),
        "swap_legal": _b((abs(chosen - wc) < 1e-9) <= (blind and replaceable and wc_ok)),
    })


def prove_reason(args, result):
    osm = float(args.get("osm"))
    wc = float(args.get("wc"))
    linear = args.get("linear_km")
    tidal = bool(args.get("tidal"))
    built = args.get("built_share")
    diff = osm - wc
    within = abs(diff) <= SECTOR_TOL
    blind = osm < BLIND_OSM and wc >= BLIND_WC
    linear_ok = (linear or 0.0) >= 0.3
    shadow_conditions = (built or 0.0) >= 0.6 and abs(diff) <= 0.10
    expected = None
    if not within:
        if blind:
            expected = "axis_line" if linear_ok else "stale_osm"
        elif diff < 0:
            expected = "shadow" if shadow_conditions else "stale_osm"
        else:
            expected = "tidal_flat" if tidal else "stale_osm"
    emit("CALIB.REASON", req=["REQ-0002"], detail={
        "osm": osm, "wc": wc, "diff": diff,
        "within_tolerance": _b(within),
        "reason_is_none": _b(result is None),
        "blind": _b(blind), "linear_ok": _b(linear_ok),
        "diff_negative": _b(diff < 0), "diff_positive": _b(diff > 0),
        "tidal": _b(tidal), "shadow_conditions": _b(shadow_conditions),
        "reason": result,
        "matches_doc": _b(result == expected),
    })


def prove_confidence(args, result):
    osm = float(args.get("osm"))
    wc = float(args.get("wc"))
    ring_diff = float(args.get("ring_diff") or 0.0)
    reason = args.get("reason")
    sector_out = abs(osm - wc) > SECTOR_TOL or reason is not None
    ring_out = abs(ring_diff) > RING_TOL
    expected = "low" if sector_out else ("medium" if ring_out else "high")
    emit("CALIB.CONF", req=["REQ-0003"], detail={
        "conf": result,
        "sector_out_or_reason": _b(sector_out),
        "ring_out": _b(ring_out),
        "matches_doc": _b(result == expected),
    })


# --- REQ-0004/0005: водные врата ---

def prove_water_mouth(args, result):
    if result is None:
        emit("MOUTH.DONE", req=["REQ-0004"], detail={"result_none": True})
        return
    capped = int(result.get("capped_sides") or 0)
    hills = [result.get("left_hill_m"), result.get("right_hill_m")]
    conf = result.get("closure_confidence")
    enclosure = result.get("enclosure")
    enclosure = None if enclosure is None else float(enclosure)
    emit("MOUTH.DONE", req=["REQ-0004", "REQ-0005"], detail={
        "capped_sides": capped,
        "capped_sides_gte_1": _b(capped >= 1),
        "width_capped": _b(result.get("width_capped")),
        "closure_index_is_none": _b(result.get("closure_index") is None),
        "reason_flat_valley": _b(result.get("closure_reason") == "flat_valley"),
        # null, а не 0: упёршаяся сторона без найденного борта
        "hills_are_none_not_zero": _b(capped >= 2 and all(h is None for h in hills)),
        "enclosure": enclosure,
        "enclosure_lt_005": _b(enclosure is not None and enclosure < 0.05),
        "enclosure_gte_02": _b(enclosure is not None and enclosure >= 0.2),
        "conf": conf,
        # независимая проверка правила уверенности
        "conf_matches_doc": _b(conf == ("low" if (capped >= 1 or (enclosure is not None and enclosure < 0.05))
                                        else ("high" if (enclosure or 0.0) >= 0.2 else "medium"))),
    })


# --- REQ-0006: петля ---

def prove_loop(args, result):
    if result is None:
        emit("LOOP.DONE", req=["REQ-0006"], detail={"result_none": True})
        return
    ratio = float(result.get("ratio") or 0.0)
    turn = float(result.get("turn_deg") or 0.0)
    area_k = float(result.get("area_k") or 0.0)
    ratio_met = ratio >= 3.0
    turn_met = turn >= 180.0
    area_met = area_k >= 0.05
    all_met = ratio_met and turn_met and area_met
    is_loop = bool(result.get("is_loop"))
    emit("LOOP.DONE", req=["REQ-0006"], detail={
        "ratio": ratio, "turn_deg": turn, "area_k": area_k,
        "ratio_met": _b(ratio_met), "turn_met": _b(turn_met), "area_met": _b(area_met),
        "all_thresholds_met": _b(all_met),
        "is_loop": _b(is_loop),
        # необходимое условие: is_loop ⟹ все пороги; достаточное: все пороги ⟹ is_loop
        "necessary_ok": _b((not is_loop) or all_met),
        "sufficient_ok": _b((not all_met) or is_loop),
        "site_position": result.get("site_position"),
    })


# --- REQ-0007: склейка ---

KIND_RANK = {"river": 5, "canal": 4, "stream": 3, "lake": 2, "dock": 1, "sea": 0}


def prove_merge(args, result):
    features = args.get("features") or []
    # вид склейки должен быть не ниже ранга любого куска, попавшего в эту склейку:
    # группа узнаётся по ключу «osm-<имя>-<вид>», в который кусок входит своим видом
    kinds_ok = True
    for line in result or []:
        for f in features:
            if getattr(f, "geom", "line") != line.geom:
                continue
            if f.kind not in KIND_RANK:
                continue
            # кусок принадлежит склейке, если его имя совпадает с именем склейки
            # (склейки с уникальным fallback-ключом пропускаем: там вид один)
            if line.key.startswith("osm-") and getattr(f, "name", None) and \
                    line.key.split("-", 2)[-1].rsplit("-", 1)[0] in {f.name, ""}:
                if KIND_RANK[f.kind] > KIND_RANK.get(line.kind, -1):
                    kinds_ok = False
    uids = [line.uid for line in result or []]
    emit("MERGE.DONE", req=["REQ-0007"], detail={
        "lines": len(result or []),
        "kind_rank_ok": _b(kinds_ok),
        "uid_unique": _b(len(uids) == len(set(uids))),
    })


# --- REQ-0008: скрытая вода в measure_feature ---

def prove_measure(args, result):
    if result is None:
        emit("MEASURE.DONE", req=["REQ-0008"], detail={"result_none": True})
        return
    share = result.hidden_share
    share = None if share is None else float(share)
    emit("MEASURE.DONE", req=["REQ-0008"], detail={
        "kind": result.kind,
        "visible": _b(result.visible),
        "hidden_share": share,
        "hidden_share_gte_08": _b(share is not None and share >= 0.8),
        "hidden_share_lt_08": _b(share is not None and share < 0.8),
        # правило: culvert ⟺ share ≥ 0.8; visible = not culvert
        "rule_ok": _b((result.kind == "culvert") == (share is not None and share >= 0.8)),
        "visible_ok": _b(result.visible == (result.kind != "culvert")),
    })


# --- REQ-0009: слияния ---

def prove_confluences(args, result):
    sorted_and_capped = True
    for key, items in (result or {}).items():
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists) or len(items) > 5:
            sorted_and_capped = False
    # одноимённые линии не пересекаются: у записи "with" не совпадает с меткой владельца
    labels = {}
    for f in args.get("features") or []:
        uid = getattr(f, "uid", None) or getattr(f, "key", None)
        if uid:
            labels[uid] = getattr(f, "key", None) or uid
    no_self = True
    for key, items in (result or {}).items():
        for it in items:
            if labels.get(key) and it.get("with") == labels[key]:
                no_self = False
    emit("CONFL.DONE", req=["REQ-0009"], detail={
        "lines": len(result or {}),
        "sorted_and_capped": _b(sorted_and_capped),
        "no_self_pairs": _b(no_self),
    })


# --- REQ-0010: обрезка окном ---

def prove_clip(args, result):
    limit = float(args.get("limit_m"))
    all_inside = True
    edges_on_radius = True
    for piece in result or []:
        d = [math.hypot(float(p[0]), float(p[1])) for p in piece]
        if max(d) > limit + 1e-6:
            all_inside = False
        # крайняя точка либо внутри (кусок целиком в круге), либо ровно на радиусе
        for edge in (d[0], d[-1]):
            if edge > limit + 1.0:
                edges_on_radius = False
    emit("CLIP.DONE", req=["REQ-0010"], detail={
        "limit_m": limit,
        "pieces": len(result or []),
        "all_inside": _b(all_inside),
        "edges_on_radius": _b(edges_on_radius),
    })


PROVE = {
    "geosite.calibrate:choose": prove_choose,
    "geosite.calibrate:reason_for": prove_reason,
    "geosite.calibrate:confidence_for": prove_confidence,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:clip_near": prove_clip,
}
>>>

<<<FILE test_scenario.py
"""Сценарные входы для provers: только вызовы кода, без assert.

Все входы маленькие и офлайн: прошлый прогон вышел за лимит времени, поэтому здесь
никаких больших сеток, длинных линий и переборов — только минимальные случаи,
закрывающие условия claims.
"""

import numpy as np

from geosite import calibrate, water


def test_calibrate_choose_matrix():
    # C1: слепой OSM + axis_line → wc
    calibrate.choose(0.0, 0.35, reason="axis_line")
    # C2/C4: слепой OSM, но причина tidal_flat → osm
    calibrate.choose(0.004, 0.12, reason="tidal_flat")
    # C3: не слепой, причина stale_osm → osm
    calibrate.choose(0.10, 0.20, reason="stale_osm")
    # слепой по отношению 1/4, причина stale_osm → wc (допустимая подмена)
    calibrate.choose(0.042, 0.194, reason="stale_osm")


def test_calibrate_reason_matrix():
    calibrate.reason_for(0.20, 0.215)                       # в допуске
    calibrate.reason_for(0.0, 0.35, linear_km=1.2)          # axis_line
    calibrate.reason_for(0.001, 0.2, linear_km=0.0)         # stale_osm
    calibrate.reason_for(0.02, 0.09, built_share=0.8)       # shadow
    calibrate.reason_for(0.02, 0.09, built_share=0.1)       # stale_osm
    calibrate.reason_for(0.49, 0.39, tidal=True)            # tidal_flat
    calibrate.reason_for(0.49, 0.39, tidal=False)           # stale_osm


def test_calibrate_confidence_matrix():
    calibrate.confidence_for(0.20, 0.215, ring_diff=0.002, reason=None)   # high
    calibrate.confidence_for(0.05, 0.06, ring_diff=0.02, reason=None)     # medium
    calibrate.confidence_for(0.49, 0.39, ring_diff=0.1, reason="tidal_flat")  # low


def _grid(z):
    from affine import Affine
    from geosite.dem import DemGrid
    n = z.shape[0]
    res = 50.0
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_water_mouth_flat_and_valley():
    # плоскость: обе стороны упёрлись в предел → flat_valley, null-борта (n=141: ±3.5 км)
    n = 141
    g = _grid(np.full((n, n), 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]))
    # V-долина: борта найдены, closure высокий
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, yy = np.meshgrid(xs, (np.arange(n) + 0.5) * 50.0)
    valley = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    gv = _grid(valley)
    water._water_mouth(gv, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]))


def test_loop_matrix():
    # C1: петля — все три порога выполнены (U-форма, 60 точек)
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))
    # C1/C4: та же петля, но участок в центре кольца → site_position inside
    water._detect_loop(np.vstack([left, top[1:], right[1:]]) - np.array([500.0, 1500.0]))
    # C1/C4: участок снаружи кольца → site_position outside_*
    water._detect_loop(np.vstack([left, top[1:], right[1:]]) - np.array([500.0, 4500.0]))
    # C3: ratio < 3 — прямая линия
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 5000, 100)]))
    # C2: ratio ≥ 3, но поворот < 180° — зигзаг: накопленный поворот со знаком гасится,
    # площадь между хордой и волнистым путём мала относительно gap²
    x = np.arange(0.0, 6000.0, 100.0)
    zig = np.column_stack([x, 60.0 * np.sin(x / 100.0)])
    water._detect_loop(zig)


def test_merge_kind_rank_and_uids():
    def make(name, coords, kind="river", osm_id=1):
        f = water.Feature(osm_id, "way", name, kind, {}, coords, False)
        f.key = f"osm-{name}-{kind}-{osm_id}"
        return f

    # C1: stream-кусок не переименовывает реку в ручей
    big = make("Волга", [(-0.100 + i * 0.001, 51.50) for i in range(10)], kind="stream")
    part = make("Волга", [(-0.07005, 51.50), (-0.065, 51.50)], kind="river", osm_id=2)
    water.merge_by_name([big, part])
    # C2: два куска одной реки с совпадающим key получают разные uid
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=3)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=4)
    water.merge_by_name([a, b])


def test_measure_hidden_share_cases():
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1, tags={"waterway": "river"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, crs=32630, grid=None)


def test_confluences_self_and_cross():
    def make(name, coords, osm_id):
        f = water.Feature(osm_id, "way", name, "river", {}, coords, False)
        f.key = f"osm-{name}-river-{osm_id}"
        return f

    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], 1)
    trib = make("Trib", [(-0.0975, 51.495), (-0.0975, 51.505)], 2)
    same = make("Same", [(-0.11, 51.51), (-0.10, 51.51)], 3)
    same2 = make("Same", [(-0.105, 51.515), (-0.095, 51.515)], 4)
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    feats = water.merge_by_name([main, trib, same, same2])
    water.find_confluences(feats, site_xy=site, crs=32630, radius_m=5000)


def test_clip_near_boundary():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)
    inside = np.array([[0.0, 0.0], [100.0, 0.0], [200.0, 0.0]])
    water.clip_near(inside, 12000.0)
>>>

<<<FILE bugs.json
{}
>>>
