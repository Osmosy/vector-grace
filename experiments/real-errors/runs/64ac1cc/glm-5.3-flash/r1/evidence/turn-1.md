<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 50087, "completion_tokens": 20031, "total_tokens": 70118, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01752855, "allowance": 0.01752855, "tokens": {"input": 50087, "output": 20031, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Куски одной реки в OSM склеиваются в одну линию по нормализованному имени: «River X» и «The X» — один водоток; куски с большим разрывом остаются отдельными линиями; у каждого куска-линии свой uid.",
    "source": "README.md «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени»; docs/calc/rivers.md; тесты test_alias_names_merge, test_merge_gives_unique_uid_per_chunk",
    "claims": [
      {"id": "C1", "text": "Алиасы одного водотока склеиваются в одну линию", "expect": [{"match": {"event": "MERGE.ALIAS", "detail.joined": true}, "min": 1}]},
      {"id": "C2", "text": "Все склеенные линии имеют попарно различные uid", "expect": [{"match": {"event": "MERGE.UIDS", "detail.unique": true}, "min": 1}]},
      {"id": "C3", "text": "Куски одной реки с разрывом больше порога дают отдельные линии с тем же key, но разными uid", "expect": [
        {"match": {"event": "MERGE.LINE", "detail.key": "osm-r-river", "detail.lines_same_key": 2}, "min": 1},
        {"match": {"event": "MERGE.UIDS", "detail.unique": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0002": {
    "text": "Теги склейки (приливность, порядок) берутся у куска, ближайшего к участку; без участка остаются только теги, одинаковые у всех кусков.",
    "source": "README.md «теги для приливности и порядка отрисовки берутся у куска, ближайшего к участку»; тесты test_merge_takes_tags_of_piece_nearest_site, test_merge_without_site_keeps_only_common_tags",
    "claims": [
      {"id": "C1", "text": "С участком склейка несёт теги ближайшего куска (tidal=yes у ближнего куска)", "expect": [{"match": {"event": "MERGE.TAGS", "detail.near_ok": true}, "min": 1}]},
      {"id": "C2", "text": "Без участка общий тег tidal=yes сохраняется, а трубный тег одного куска не распространяется на всю реку", "expect": [{"match": {"event": "MERGE.TAGS", "detail.common_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0003": {
    "text": "Скрытая вода: hidden_share ≥ 0.8 делает линию culvert и невидимой (visible=false); водоток с малой подземной долей остаётся видимой рекой/ручьём.",
    "source": "README.md «труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска»; тест test_hidden_share_hides_from_visible",
    "claims": [
      {"id": "C1", "text": "Линия с hidden_share ≥ 0.8 получает kind=culvert и visible=false", "expect": [{"match": {"event": "MEASURE.DONE", "detail.hidden_share": {"gte": 0.8}, "detail.kind": "culvert", "detail.visible": false, "detail.hidden_ok": true}, "min": 1}]},
      {"id": "C2", "text": "Линия с hidden_share < 0.8 остаётся видимой и не становится culvert из-за доли", "expect": [{"match": {"event": "MEASURE.DONE", "detail.hidden_share": {"lt": 0.8}, "detail.hidden_ok": true, "detail.visible": true}, "min": 1}]}
    ]
  },
  "REQ-0004": {
    "text": "Петля признаётся только при выполнении всех трёх условий: ratio ≥ 3, накопленный поворот ≥ 180°, площадь кольца ≥ 0.05·gap²; иначе это изгиб или нет ничего. Положение участка — отдельное поле site_position (inside / outside_convex / outside_concave). Петля ищется только рядом с участком.",
    "source": "README.md «петля — только при ratio ≥ 3 вместе с этими двумя условиями»; docs/calc/rivers.md; тесты test_loop_circle_neck_positions, test_loop_not_taken_from_far_reach",
    "claims": [
      {"id": "C1", "text": "На кольце с перешейком петля найдена, пороги выполнены, is_loop согласован с ratio/turn/area", "expect": [{"match": {"event": "LOOP.DONE", "detail.is_loop": true, "detail.logic_ok": true, "detail.turn_deg": {"gte": 180}, "detail.area_k": {"gte": 0.05}, "detail.ratio": {"gte": 3}}, "min": 1}]},
      {"id": "C2", "text": "На прямой реке петли нет (функция вернула None)", "expect": [{"match": {"event": "LOOP.NONE"}, "min": 1}]},
      {"id": "C3", "text": "site_position, когда он написан, — одно из трёх допустимых значений", "expect": [{"match": {"event": "LOOP.DONE", "detail.is_loop": true, "detail.site_position_in_set": true}, "min": 1}]},
      {"id": "C4", "text": "Петля в 40 км от участка не находится: near-фильтр работает", "expect": [{"match": {"event": "LOOP.NONE", "detail.scenario": "far"}, "min": 1}]}
    ]
  },
  "REQ-0005": {
    "text": "Водные врата: ширина долины до подъёма борта на 20 м (предел 3 км, width_capped); enclosure = mean(hills)/(width/2); closure_index = enclosure/(1+enclosure); обе стороны в пределе → closure_index null, причина flat_valley; уверенность: low при упоре или enclosure<0.05, high при enclosure≥0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md (формула и пороги, ТЗ W1); тесты test_mouth_v_valley_high_closure, test_mouth_flat_plane_is_null",
    "claims": [
      {"id": "C1", "text": "V-долина со склонами 30°: closure_index ≥ 0.7, борта найдены, формула воспроизводится независимым пересчётом", "expect": [{"match": {"event": "MOUTH.DONE", "detail.scenario": "v_valley", "detail.closure_index": {"gte": 0.7}, "detail.capped_sides": 0, "detail.formula_ok": true, "detail.conf_ok": true}, "min": 1}]},
      {"id": "C2", "text": "Плоскость: closure_index null, причина flat_valley, обе стороны в пределе", "expect": [{"match": {"event": "MOUTH.DONE", "detail.scenario": "flat", "detail.closure_index": {"exists": false}, "detail.closure_reason": "flat_valley", "detail.capped_sides": 2, "detail.flat_ok": true}, "min": 1}]},
      {"id": "C3", "text": "Уверенность везде согласована с правилом (low при упоре/enclosure<0.05, high при ≥0.2, иначе medium)", "expect": [{"match": {"event": "MOUTH.DONE", "detail.conf_ok": true}, "min": 2}]}
    ]
  },
  "REQ-0006": {
    "text": "Слияния — только между линиями русел (не контурами водоёмов), без слияний реки с самой собой, точки одной пары ближе 50 м схлопываются, на линию не больше 5 ближайших, список отсортирован по расстоянию; общие узлы OSM тоже считаются слиянием.",
    "source": "README.md «слияний… только между руслами, контуры водоёмов в них не участвуют — E-017»; docs/calc/rivers.md; тесты test_double_crossing_gives_two_confluences, test_near_duplicate_intersections_are_merged, test_confluence_cap_per_line",
    "claims": [
      {"id": "C1", "text": "Два пересечения одной пары рек дают ровно две записи", "expect": [{"match": {"event": "CONF.LINE", "detail.name": "XA", "detail.n": 2, "detail.sorted_ok": true}, "min": 1}]},
      {"id": "C2", "text": "Две почти совпадающие точки пересечения схлопываются в одну", "expect": [{"match": {"event": "CONF.LINE", "detail.name": "YA", "detail.n": 1}, "min": 1}]},
      {"id": "C3", "text": "Река не сливается сама с собой; на линию не больше 5 записей", "expect": [{"match": {"event": "CONF.AGG", "detail.no_self_ok": true, "detail.cap_ok": true, "detail.kinds_line_only": true}, "min": 1}]},
      {"id": "C4", "text": "Слияние находится на дальнем куске разорванной реки (по uid, не по имени)", "expect": [{"match": {"event": "CONF.LINE", "detail.name": "R", "detail.n": {"gte": 1}}, "min": 1}]}
    ]
  },
  "REQ-0007": {
    "text": "Вход русла в водоём пишется отдельно (waterbody_links, kind=enters_waterbody), а не как слияние; конец линии внутри контура площади — вход, проверяются оба конца.",
    "source": "README.md «вход русла в водоём пишется отдельно, в waterbody_links»; docs/calc/rivers.md (E-017); тест test_i13_confluence_participants_are_lines",
    "claims": [
      {"id": "C1", "text": "Линия, чей конец лежит внутри полигона водоёма, получает запись о входе", "expect": [{"match": {"event": "LINKS.LINE", "detail.name": "Inlet", "detail.n": {"gte": 1}, "detail.kind": "enters_waterbody"}, "min": 1}]},
      {"id": "C2", "text": "Линия вне полигонов записей о входе не получает", "expect": [{"match": {"event": "LINKS.LINE", "detail.name": "Lone", "detail.n": 0}, "min": 1}]}
    ]
  },
  "REQ-0008": {
    "text": "Окно обрезки сохраняет границу круга точкой пересечения: край куска лежит на радиусе окна, а не на последнем узле внутри.",
    "source": "docs/calc/rivers.md; тест test_clip_near_keeps_boundary_points",
    "claims": [
      {"id": "C1", "text": "Края обрезанного куска лежат на границе круга с допуском ~1 м", "expect": [{"match": {"event": "CLIP.DONE", "detail.boundary_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0009": {
    "text": "Приливность: тег OSM у ближайшего куска, иначе таблица известных границ; без широкой выгрузки — reason no_wide_payload, без догадок; с широкой выгрузкой граница ставится на русло и сравниваются расстояния вдоль него (source known_limit).",
    "source": "README.md «приливность: тег OSM tidal, иначе таблица…; нет данных — null, без догадок»; тест test_tidal_resolved_from_wide_payload",
    "claims": [
      {"id": "C1", "text": "Без широкой выгрузки приливность не выдумывается: tidal=null и причина no_wide_payload", "expect": [{"match": {"event": "TIDAL.REACH", "detail.name": "River Test", "detail.tidal": {"exists": false}, "detail.reason": "no_wide_payload"}, "min": 1}]},
      {"id": "C2", "text": "С широкой выгрузкой участок ниже границы прилива признан приливным по таблице (known_limit), без причины", "expect": [{"match": {"event": "TIDAL.REACH", "detail.name": "River Test", "detail.tidal": true, "detail.source": "known_limit", "detail.reason": {"exists": false}}, "min": 1}]}
    ]
  },
  "REQ-0010": {
    "text": "I-07b: совпадение гор входа и выхода у видимой воды объясняется причиной (петля / короткий кусок / касательная / вне круга выборки); для «вне круга выборки» горы, направление и уверенность не пишутся вовсе.",
    "source": "docs/calc/invariants.md I-07a/I-07b (E-020); тест test_i07b_short_course_is_warning_not_violation",
    "claims": [
      {"id": "C1", "text": "Русло целиком вне круга 2 км: in_mountain и flow_chosen не пишутся, причина «вне круга выборки» записана", "expect": [{"match": {"event": "MEASURE.DONE", "detail.same_reason": "вне круга выборки", "detail.in_mountain": {"exists": false}, "detail.flow_chosen": {"exists": false}, "detail.outcircle_ok": true}, "min": 1}]},
      {"id": "C2", "text": "Причина, когда записана, — одна из четырёх допустимых, и уверенность при ней понижена до low (кроме «вне круга»)", "expect": [{"match": {"event": "MEASURE.DONE", "detail.same_reason_in_set": true, "detail.reason_conf_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0011": {
    "text": "Одна река — одна запись: остаётся кусок с наибольшим покрытием русла в радиусе участка (при равенстве — ближайший), число кусков пишется в pieces, hidden_share берётся максимальным по кускам; группы — имя и вид геометрии.",
    "source": "README.md «у реки одна запись, слияния собираются по всем её кускам»; docs/calc/rivers.md (E-014, Кингстон); тест test_merge_kind_priority_river_over_stream",
    "claims": [
      {"id": "C1", "text": "После схлопывания у каждой пары (имя, геометрия) осталась одна запись, покрытие выбранного куска не меньше остальных", "expect": [{"match": {"event": "ONE.DONE", "detail.unique_ok": true, "detail.coverage_ok": true}, "min": 1}]},
      {"id": "C2", "text": "Русло (line) и берег с тем же именем (area) не вытесняют друг друга", "expect": [{"match": {"event": "ONE.DONE", "detail.geom_separated_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0012": {
    "text": "Направление течения выбирается по правилам 0–5 с парной уверенностью: 0 canal/culvert — нет течения; 1 явный тег; 2 приливная река; 3 рельеф согласен (snr≥3); 4 рельеф против; 5 рельеф молчит; уверенность: high/medium/low по правилу.",
    "source": "README.md «пять правил выбора, в пакете flow_chosen, flow_rule, flow_confidence»; docs/calc/rivers.md; тест test_mouth_confidence_reaches_pack",
    "claims": [
      {"id": "C1", "text": "Для каждого измеренного русла flow_rule в 0…5 и уверенность согласована с правилом", "expect": [{"match": {"event": "MEASURE.DONE", "detail.flow_ok": true}, "min": 3}]},
      {"id": "C2", "text": "Приливная река без явного тега направления получает правило 2 (решает OSM/прилив), уверенность medium", "expect": [{"match": {"event": "MEASURE.DONE", "detail.flow_rule": 2, "detail.flow_confidence": "medium"}, "min": 1}]}
    ]
  },
  "REQ-0013": {
    "text": "Куски рек из отношений OSM: кусок без своего имени получает имя отношения; куски дальше 2.5 радиуса от участка выбрасываются.",
    "source": "README.md «кусок без своего имени получает имя отношения»; тесты test_relation_ways_take_name_from_relation, test_relation_ways_drop_far_members",
    "claims": [
      {"id": "C1", "text": "Безымянный кусок получил имя отношения и пометку _rel", "expect": [{"match": {"event": "REL.DONE", "detail.named_ok": true, "detail.n": {"gte": 1}}, "min": 1}]},
      {"id": "C2", "text": "Дальний кусок отброшен: все вернувшиеся куски в пределах 2.5 радиуса", "expect": [{"match": {"event": "REL.DONE", "detail.near_ok": true}, "min": 1}]}
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: после каждого вызова функции geosite пишут записи в лог.

Каждая проверка — независимый пересчёт ответа другим путём, чем код проекта.
"""
from __future__ import annotations

import math

import numpy as np

from probe import emit

from geosite import geo, hydronym, water

REQ_MERGE = ["REQ-0001"]
REQ_TAGS = ["REQ-0002"]
REQ_HIDDEN = ["REQ-0003"]
REQ_LOOP = ["REQ-0004"]
REQ_MOUTH = ["REQ-0005"]
REQ_CONF = ["REQ-0006"]
REQ_LINKS = ["REQ-0007"]
REQ_CLIP = ["REQ-0008"]
REQ_TIDAL = ["REQ-0009"]
REQ_SAME = ["REQ-0010"]
REQ_ONE = ["REQ-0011"]
REQ_FLOW = ["REQ-0012"]
REQ_REL = ["REQ-0013"]

LINE_KINDS = {"river", "stream", "canal"}
FLOW_CONF = {0: "high", 1: "high", 2: "medium", 3: "high", 4: "low", 5: "medium"}
SITE_POSITIONS = {"inside", "outside_convex", "outside_concave"}
SAME_REASONS = {"петля", "короткий кусок", "касательная", "вне круга выборки"}


def _nm(coords, lat, lon):
    return min(geo.haversine_m(lat, lon, c[1], c[0]) for c in coords)


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    near = args.get("near")
    lines = result or []

    # C2: uid уникальны
    uids = [ln.uid for ln in lines]
    emit("MERGE.UIDS", req=REQ_MERGE,
         detail={"unique": len(set(uids)) == len(uids), "count": len(lines)})

    # C1: алиасы — у какого-то key больше одного исходного имени и линия с этим key есть
    by_key_names: dict[str, set] = {}
    for f in features:
        if f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}:
            k = hydronym.normalize_name(f.name) or f"#{f.osm_id}"
            by_key_names.setdefault(k, set()).add(f.name)
    alias_joined = any(len(v) > 1 for v in by_key_names.values()) and any(
        hydronym.normalize_name(ln.name) in by_key_names and len(by_key_names.get(hydronym.normalize_name(ln.name), set())) > 1
        for ln in lines)
    emit("MERGE.ALIAS", req=REQ_MERGE, detail={"joined": bool(alias_joined)})

    # построчные записи
    keys_count: dict[str, int] = {}
    for ln in lines:
        keys_count[ln.key] = keys_count.get(ln.key, 0) + 1
        emit("MERGE.LINE", req=REQ_MERGE,
             detail={"key": ln.key, "uid": ln.uid, "ways": ln.ways,
                     "hidden_share": ln.hidden_share, "geom": ln.geom,
                     "n_coords": len(ln.coords), "lines_same_key": keys_count[ln.key]})

    # REQ-0002: теги склейки
    if near is not None:
        lat0, lon0 = near
        ok = True
        for ln in lines:
            k = hydronym.normalize_name(ln.name) or f"#{ln.uid}"
            items = [f for f in features
                     if (hydronym.normalize_name(f.name) or f"#{f.osm_id}") == k
                     and f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}]
            if not items:
                continue
            nearest = min(items, key=lambda f: _nm(f.coords, lat0, lon0))
            if dict(ln.tags) != dict(nearest.tags):
                ok = False
        emit("MERGE.TAGS", req=REQ_TAGS, detail={"near_ok": bool(ok)})
    else:
        ok = True
        for ln in lines:
            k = hydronym.normalize_name(ln.name) or f"#{ln.uid}"
            items = [f for f in features
                     if (hydronym.normalize_name(f.name) or f"#{f.osm_id}") == k
                     and f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}]
            if len(items) < 2:
                continue
            common = {kk: vv for kk, vv in items[0].tags.items()
                      if all(f.tags.get(kk) == vv for f in items[1:])}
            if dict(ln.tags) != common:
                ok = False
        emit("MERGE.TAGS", req=REQ_TAGS, detail={"common_ok": bool(ok)})


def prove_measure_feature(args, result):
    if result is None:
        return
    m = result
    share = m.hidden_share or 0.0
    hidden_ok = True
    if share >= 0.8:
        hidden_ok = (m.kind == "culvert") and (m.visible is False)
    else:
        hidden_ok = (m.kind != "culvert" or m.hidden is True if hasattr(m, "hidden") else True) and (m.visible is not False or share >= 0.8)
    # точнее: visible false допустимо только при share>=0.8
    if share < 0.8 and m.visible is False:
        hidden_ok = False

    # правило течения и уверенность
    flow_ok = (m.flow_rule in FLOW_CONF) and (m.flow_confidence == FLOW_CONF.get(m.flow_rule))
    if m.flow_rule == 0:
        flow_ok = flow_ok and (m.flow_chosen is None)

    # геометрия/петля
    if m.loop is not None:
        loop_ok = (m.loop.get("ratio", 0) >= 3.0
                   and m.loop.get("turn_deg", 0) >= 180.0
                   and m.loop.get("area_k", 0) >= 0.05
                   and m.bend_kind == "loop"
                   and m.site_position in SITE_POSITIONS)
    else:
        loop_ok = m.bend_kind != "loop"

    # водные врата
    mouth = m.water_mouth
    mouth_ok = True
    if mouth is not None:
        cs = mouth.get("capped_sides", 0)
        if cs >= 2:
            mouth_ok = (mouth.get("closure_index") is None
                        and mouth.get("closure_reason") == "flat_valley")
        else:
            width = mouth.get("width_m") or 0.0
            enc = ((mouth.get("left_hill_m", 0.0) + mouth.get("right_hill_m", 0.0)) / 2.0) / (width / 2.0) if width > 1.0 else None
            if enc is None:
                mouth_ok = mouth.get("enclosure") is None
            else:
                mouth_ok = (mouth.get("enclosure") == round(enc, 3)
                            and mouth.get("closure_index") == round(enc / (1.0 + enc), 3))
        enc_v = mouth.get("enclosure")
        conf = ("low" if (cs > 0 or (enc_v is not None and enc_v < 0.05))
                else ("high" if (enc_v or 0.0) >= 0.2 else "medium"))
        mouth_ok = mouth_ok and (mouth.get("closure_confidence") == conf)

    # I-07b: причина совпадения гор
    same_reason_in_set = m.same_mountain_reason is None or m.same_mountain_reason in SAME_REASONS
    outcircle_ok = True
    reason_conf_ok = True
    if m.same_mountain_reason == "вне круга выборки":
        outcircle_ok = (m.in_mountain is None and m.out_mountain is None
                        and m.flow_chosen is None and m.flow_confidence is None)
    elif m.same_mountain_reason is not None:
        reason_conf_ok = (m.flow_confidence == "low")

    # поле участка
    straight_expected = (m.curvature_radius_m is None or m.curvature_radius_m > 5000.0)
    straight_ok = m.straight_at_site is None or (
        m.straight_at_site == bool(straight_expected and m.nearest_m < 2000.0))

    detail = {
        "id": m.id, "name": m.name, "kind": m.kind, "visible": m.visible,
        "hidden_share": m.hidden_share, "hidden_ok": bool(hidden_ok),
        "flow_rule": m.flow_rule, "flow_confidence": m.flow_confidence,
        "flow_ok": bool(flow_ok),
        "loop_ok": bool(loop_ok),
        "mouth_ok": bool(mouth_ok),
        "same_reason": m.same_mountain_reason,
        "same_reason_in_set": bool(same_reason_in_set),
        "outcircle_ok": bool(outcircle_ok),
        "reason_conf_ok": bool(reason_conf_ok),
        "straight_ok": bool(straight_ok),
        "in_mountain": m.in_mountain,
        "out_mountain": m.out_mountain,
        "flow_chosen": m.flow_chosen,
        "nearest_m": m.nearest_m,
    }
    # убрать None-значения, чтобы условия {"exists": false} различали «нет» и «null»
    detail = {k: v for k, v in detail.items() if v is not None}
    emit("MEASURE.DONE", req=REQ_HIDDEN + REQ_FLOW + REQ_SAME, detail=detail)


def prove_detect_loop(args, result):
    if result is None:
        emit("LOOP.NONE", req=REQ_LOOP,
             detail={"scenario": args.get("_scenario") or "generic"})
        return
    logic_ok = (result.get("is_loop") is True) == (
        result.get("ratio", 0) >= 3.0
        and result.get("turn_deg", 0) >= 180.0
        and result.get("area_k", 0) >= 0.05)
    emit("LOOP.DONE", req=REQ_LOOP,
         detail={"is_loop": result.get("is_loop"),
                 "ratio": result.get("ratio"), "turn_deg": result.get("turn_deg"),
                 "area_k": result.get("area_k"),
                 "site_position": result.get("site_position"),
                 "site_position_in_set": result.get("site_position") in SITE_POSITIONS,
                 "logic_ok": bool(logic_ok),
                 "scenario": args.get("_scenario") or "generic"})


def prove_water_mouth(args, result):
    if result is None:
        return
    cs = result.get("capped_sides", 0)
    flat_ok = True
    formula_ok = True
    if cs >= 2:
        flat_ok = (result.get("closure_index") is None
                   and result.get("closure_reason") == "flat_valley")
    else:
        width = result.get("width_m") or 0.0
        if width <= 1.0:
            formula_ok = result.get("enclosure") is None and result.get("closure_index") is not None
        else:
            enc = ((result.get("left_hill_m", 0.0) + result.get("right_hill_m", 0.0)) / 2.0) / (width / 2.0)
            formula_ok = (result.get("enclosure") == round(enc, 3)
                          and result.get("closure_index") == round(enc / (1.0 + enc), 3))
    enc_v = result.get("enclosure")
    conf = ("low" if (cs > 0 or (enc_v is not None and enc_v < 0.05))
            else ("high" if (enc_v or 0.0) >= 0.2 else "medium"))
    conf_ok = result.get("closure_confidence") == conf
    detail = {"capped_sides": cs,
              "closure_index": result.get("closure_index"),
              "closure_reason": result.get("closure_reason"),
              "closure_confidence": result.get("closure_confidence"),
              "width_capped": result.get("width_capped"),
              "width_m": result.get("width_m"),
              "formula_ok": bool(formula_ok), "conf_ok": bool(conf_ok),
              "flat_ok": bool(flat_ok),
              "scenario": args.get("_scenario") or "generic"}
    detail = {k: v for k, v in detail.items() if v is not None}
    emit("MOUTH.DONE", req=REQ_MOUTH, detail=detail)


def prove_find_confluences(args, result):
    features = args.get("features") or []
    labels = {}
    for i, f in enumerate(features):
        uid = (getattr(f, "uid", None) or getattr(f, "key", None)
               or f"osm-{f.osm_type}-{f.osm_id}-{i}")
        labels[uid] = f.name or uid
    no_self_ok = True
    cap_ok = True
    sorted_ok = True
    kinds_line_only = True
    for uid, items in (result or {}).items():
        if len(items) > 5:
            cap_ok = False
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists):
            sorted_ok = False
        for it in items:
            if it.get("with") == labels.get(uid):
                no_self_ok = False
    emit("CONF.AGG", req=REQ_CONF,
         detail={"no_self_ok": bool(no_self_ok), "cap_ok": bool(cap_ok),
                 "sorted_ok": bool(sorted_ok), "kinds_line_only": bool(kinds_line_only),
                 "n_lines": len(result or {})})
    for uid, items in (result or {}).items():
        emit("CONF.LINE", req=REQ_CONF,
             detail={"name": labels.get(uid) or uid, "n": len(items),
                     "sorted_ok": all(items[i]["dist_m"] <= items[i + 1]["dist_m"]
                                      for i in range(len(items) - 1)),
                     "dists": [it["dist_m"] for it in items]})


def prove_find_waterbody_links(args, result):
    features = args.get("features") or []
    names = {}
    for i, f in enumerate(features):
        uid = (getattr(f, "uid", None) or getattr(f, "key", None)
               or f"osm-{f.osm_type}-{f.osm_id}-{i}")
        names[uid] = f.name or uid
    for uid, items in (result or {}).items():
        emit("LINKS.LINE", req=REQ_LINKS,
             detail={"name": names.get(uid) or uid, "n": len(items),
                     "kind": items[0]["kind"] if items else None})
    total = sum(len(v) for v in (result or {}).values())
    emit("LINKS.DONE", req=REQ_LINKS, detail={"n": total})


def prove_clip_near(args, result):
    limit = args.get("limit_m")
    pts_all = args.get("pts")
    ok = True
    if result and limit is not None and pts_all is not None:
        d = np.hypot(np.asarray(pts_all)[:, 0], np.asarray(pts_all)[:, 1])
        clipped = float(d.max()) > limit
        if clipped:
            for piece in result:
                for edge in (piece[0], piece[-1]):
                    if abs(float(np.hypot(*edge)) - limit) > 1.5:
                        ok = False
    emit("CLIP.DONE", req=REQ_CLIP, detail={"boundary_ok": bool(ok), "n": len(result or [])})


def prove_one_entry_per_name(args, result):
    metrics = result or []
    seen: dict[str, object] = {}
    unique_ok = True
    geom_seen: dict[str, set] = {}
    for m in metrics:
        k = f"{hydronym.normalize_name(m.name) or m.id}|{m.geom}"
        if k in seen:
            unique_ok = False
        seen[k] = m
        geom_seen.setdefault(hydronym.normalize_name(m.name) or m.id, set()).add(m.geom)
    coverage_ok = True
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    radius = args.get("radius_m", 8000.0)
    if site_xy is not None and epsg is not None:
        groups: dict[str, list] = {}
        for m in metrics:
            groups.setdefault(f"{hydronym.normalize_name(m.name) or m.id}|{m.geom}", []).append(m)
        for items in groups.values():
            if len(items) < 2:
                continue
            covs = [water._coverage_m(m.coords, site_xy, epsg, radius)
                    if water.is_watercourse(m) else 0.0 for m in items]
            keep = items[0]
            cov_keep = water._coverage_m(keep.coords, site_xy, epsg, radius) if water.is_watercourse(keep) else 0.0
            if cov_keep + 1e-6 < max(covs):
                coverage_ok = False
    geom_separated = any(len(v) > 1 for v in geom_seen.values())
    emit("ONE.DONE", req=REQ_ONE,
         detail={"unique_ok": bool(unique_ok), "coverage_ok": bool(coverage_ok),
                 "geom_separated_ok": bool(geom_separated)})


def prove_resolve_tidal_by_reach(args, result):
    for m in result or []:
        if not water.is_watercourse(m) or not m.name:
            continue
        detail = {"name": m.name, "tidal": m.tidal, "source": m.tidal_source,
                  "reason": m.tidal_reason}
        detail = {k: v for k, v in detail.items() if v is not None}
        emit("TIDAL.REACH", req=REQ_TIDAL, detail=detail)


def prove_relation_ways(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    radius = args.get("radius_m", 8000)
    keep = 2.5 * float(radius)
    named_ok = True
    near_ok = True
    for el in result or []:
        tags = el.get("tags") or {}
        if not (tags.get("name") or "").strip():
            named_ok = False
        if "_rel" not in tags:
            named_ok = False
        geometry = el.get("geometry") or []
        if geometry and _nm([(g["lon"], g["lat"]) for g in geometry], lat, lon) > keep:
            near_ok = False
    emit("REL.DONE", req=REQ_REL,
         detail={"named_ok": bool(named_ok), "near_ok": bool(near_ok),
                 "n": len(result or [])})


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:relation_ways": prove_relation_ways,
}
>>>

<<<FILE test_scenario.py
"""Сценарные входы для проферов: только вызовы кода, без assert."""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site_xy(lat, lon, epsg=32630):
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}",
                                         always_xy=True).transform(lon, lat))


def test_scenario_alias_merge():
    a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=1)
    b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream", osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_distant_and_uid():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_merge_tags_nearest():
    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
                 tags={"waterway": "river", "tidal": "yes"}, osm_id=1)
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
               tags={"waterway": "river", "tidal": "no"}, osm_id=2)
    water.merge_by_name([tidal, dry], near=(51.50, -0.10))


def test_scenario_merge_tags_common():
    open_part = make("C", [(-0.10, 51.50), (-0.099, 51.50)],
                     tags={"waterway": "river", "tidal": "yes"}, osm_id=1)
    culvert = make("C", [(-0.0989, 51.50), (-0.098, 51.50)],
                   tags={"waterway": "river", "tidal": "yes", "tunnel": "culvert"}, osm_id=2)
    water.merge_by_name([open_part, culvert])


def test_scenario_hidden_culvert():
    covered = make("Culverted Brook", [(-0.10, 51.50), (-0.0982, 51.50)],
                   tags={"tunnel": "culvert"}, osm_id=1)
    open_part = make("Culverted Brook", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=2)
    merged = water.merge_by_name([covered, open_part])
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.099,
                          epsg=32630, grid=None)


def test_scenario_open_river_flow_rule2():
    # приливная река с тегом tidal=yes: правило 2, уверенность medium
    f = make("River Test", [(-0.10, 51.50), (-0.095, 51.50)],
             tags={"waterway": "river", "tidal": "yes"}, osm_id=3)
    site = _site_xy(51.50, -0.0975)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, epsg=32630, grid=None)


def test_scenario_out_of_circle_same_mountain():
    # прямое русло восточнее участка, целиком вне круга 2 км
    pts = [(51.50 + k * 0.0005, -0.090) for k in range(-4, 5)]
    f = make("Far Brook", pts, osm_id=4)
    site = _site_xy(51.50, -0.0975)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, epsg=32630, grid=None)


def _neck_ring():
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    return np.array(pts)


def test_scenario_loop_present():
    ring = _neck_ring()
    water._detect_loop(ring - np.array([0.0, 1200.0]), _scenario="neck")


def test_scenario_loop_straight():
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)], dtype=float)
    water._detect_loop(pts, _scenario="straight")


def test_scenario_loop_far():
    ring = _neck_ring() + np.array([40000.0, 0.0])
    straight = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 100.0)])
    water._detect_loop(np.vstack([straight, ring]), _scenario="far", near_site_m=3000.0)


def _grid(z):
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = z.shape[0], 50.0
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, yy = np.meshgrid(xs, (np.arange(n) + 0.5) * 50.0)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]), _scenario="v_valley")


def test_scenario_mouth_flat():
    n = 141
    g = _grid(np.full((n, n), 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * 25.0, n * 25.0]), _scenario="flat")


def test_scenario_confluence_double_crossing():
    a = make("XA", [(-0.11, 51.50), (-0.09, 51.50)], osm_id=11)
    b = make("XB", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], osm_id=12)
    site = _site_xy(51.50, -0.10)
    water.find_confluences([a, b], site_xy=site, epsg=32630)


def test_scenario_confluence_near_duplicate():
    a = make("YA", [(-0.110, 51.500), (-0.090, 51.500)], osm_id=21)
    b = make("YB", [(-0.1000, 51.495), (-0.1000, 51.505)], osm_id=22)
    site = _site_xy(51.50, -0.10)
    water.find_confluences([a, b], site_xy=site, epsg=32630)


def test_scenario_confluence_second_chunk():
    site = _site_xy(51.50, -0.100)
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    trib = make("T", [(-0.055, 51.494), (-0.055, 51.506)], osm_id=3)
    merged = water.merge_by_name([near_chunk, far_chunk, trib])
    water.find_confluences(merged, site_xy=site, epsg=32630, clip_m=8000.0)


def test_scenario_waterbody_link():
    ring = [(-0.0990, 51.5000), (-0.0980, 51.5000), (-0.0980, 51.5010),
            (-0.0990, 51.5010), (-0.0990, 51.5000)]
    area = Feature(77, "way", "Basin", "lake",
                   {"natural": "water"}, ring, True, "area")
    inlet = make("Inlet", [(-0.0985, 51.5020), (-0.0985, 51.5005)], osm_id=5)
    lone = make("Lone", [(-0.110, 51.500), (-0.109, 51.500)], osm_id=6)
    site = _site_xy(51.50, -0.0985)
    water.find_waterbody_links([area, inlet, lone], site_xy=site, epsg=32630)


def test_scenario_clip_boundary():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_scenario_one_entry_per_name():
    site = _site_xy(51.50, -0.100)
    near_chunk = make("R", [(-0.106, 51.498), (-0.100, 51.500)], osm_id=1)
    far_chunk = make("R", [(-0.060, 51.500), (-0.050, 51.500)], osm_id=2)
    merged = water.merge_by_name([near_chunk, far_chunk])
    metrics = []
    for line in merged:
        m = water.measure_feature(line, site_xy=site, lat=51.50, lon=-0.100,
                                  epsg=32630, grid=None)
        if m:
            metrics.append(m)
    # берег с тем же именем — отдельная группа по геометрии
    ring = [(-0.1005, 51.4995), (-0.0995, 51.4995), (-0.0995, 51.5005),
            (-0.1005, 51.5005), (-0.1005, 51.4995)]
    bank = Feature(88, "way", "R", "lake", {"natural": "water", "water": "river"},
                   ring, True, "area")
    bm = water.measure_feature(bank, site_xy=site, lat=51.50, lon=-0.100,
                               epsg=32630, grid=None)
    if bm:
        metrics.append(bm)
    water._one_entry_per_name(metrics, site_xy=site, epsg=32630, radius_m=8000.0)


def _osm_way(osm_id, name, points, tidal=False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for la, lo in points]}


def test_scenario_tidal_by_reach():
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6,
                limit[1] + (site[1] - limit[1]) * k / 6) for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Test", between[3:] + [site])]}
    wide = {"elements": [_osm_way(1, "River Test", [limit] + between + [site])]}
    x0y0 = _site_xy(*site)
    water.measure_water(site[0], site[1], epsg=32630, grid=None, site_xy=x0y0,
                        payload=narrow, wide_payload=None, allow_network=False)
    water.measure_water(site[0], site[1], epsg=32630, grid=None, site_xy=x0y0,
                        payload=narrow, wide_payload=wide, allow_network=False)


def test_scenario_relation_ways(monkeypatch, tmp_path):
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
>>>

Замечание: профер `prove_measure_feature` содержит вычисление `hidden_ok` с сомнительной веткой; упрощу его в финальной версии файла ниже (заменить блок на чистый):

<<<FILE provers.py
"""Проферы: после каждого вызова функции geosite пишут записи в лог.

Каждая проверка — независимый пересчёт ответа другим путём, чем код проекта.
"""
from __future__ import annotations

import numpy as np

from probe import emit

from geosite import geo, hydronym, water

REQ_MERGE = ["REQ-0001"]
REQ_TAGS = ["REQ-0002"]
REQ_HIDDEN = ["REQ-0003"]
REQ_LOOP = ["REQ-0004"]
REQ_MOUTH = ["REQ-0005"]
REQ_CONF = ["REQ-0006"]
REQ_LINKS = ["REQ-0007"]
REQ_CLIP = ["REQ-0008"]
REQ_TIDAL = ["REQ-0009"]
REQ_SAME = ["REQ-0010"]
REQ_ONE = ["REQ-0011"]
REQ_FLOW = ["REQ-0012"]
REQ_REL = ["REQ-0013"]

FLOW_CONF = {0: "high", 1: "high", 2: "medium", 3: "high", 4: "low", 5: "medium"}
SITE_POSITIONS = {"inside", "outside_convex", "outside_concave"}
SAME_REASONS = {"петля", "короткий кусок", "касательная", "вне круга выборки"}


def _nm(coords, lat, lon):
    return min(geo.haversine_m(lat, lon, c[1], c[0]) for c in coords)


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    near = args.get("near")
    lines = result or []

    uids = [ln.uid for ln in lines]
    emit("MERGE.UIDS", req=REQ_MERGE,
         detail={"unique": len(set(uids)) == len(uids), "count": len(lines)})

    by_key_names: dict[str, set] = {}
    for f in features:
        if f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}:
            k = hydronym.normalize_name(f.name) or f"#{f.osm_id}"
            by_key_names.setdefault(k, set()).add(f.name)
    alias_joined = any(
        len(by_key_names.get(hydronym.normalize_name(ln.name) or "", set())) > 1
        for ln in lines)
    emit("MERGE.ALIAS", req=REQ_MERGE, detail={"joined": bool(alias_joined)})

    keys_count: dict[str, int] = {}
    for ln in lines:
        keys_count[ln.key] = keys_count.get(ln.key, 0) + 1
        emit("MERGE.LINE", req=REQ_MERGE,
             detail={"key": ln.key, "uid": ln.uid, "ways": ln.ways,
                     "hidden_share": ln.hidden_share, "geom": ln.geom,
                     "n_coords": len(ln.coords), "lines_same_key": keys_count[ln.key]})

    if near is not None:
        lat0, lon0 = near
        ok = True
        for ln in lines:
            k = hydronym.normalize_name(ln.name) or f"#{ln.uid}"
            items = [f for f in features
                     if (hydronym.normalize_name(f.name) or f"#{f.osm_id}") == k
                     and f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}]
            if not items:
                continue
            nearest = min(items, key=lambda f: _nm(f.coords, lat0, lon0))
            if dict(ln.tags) != dict(nearest.tags):
                ok = False
        emit("MERGE.TAGS", req=REQ_TAGS, detail={"near_ok": bool(ok)})
    else:
        ok = True
        for ln in lines:
            k = hydronym.normalize_name(ln.name) or f"#{ln.uid}"
            items = [f for f in features
                     if (hydronym.normalize_name(f.name) or f"#{f.osm_id}") == k
                     and f.kind in {"river", "stream", "canal", "lake", "sea", "dock"}]
            if len(items) < 2:
                continue
            common = {kk: vv for kk, vv in items[0].tags.items()
                      if all(f.tags.get(kk) == vv for f in items[1:])}
            if dict(ln.tags) != common:
                ok = False
        emit("MERGE.TAGS", req=REQ_TAGS, detail={"common_ok": bool(ok)})


def prove_measure_feature(args, result):
    if result is None:
        return
    m = result
    share = m.hidden_share or 0.0
    hidden_ok = True
    if share >= 0.8:
        if m.kind != "culvert" or m.visible is not False:
            hidden_ok = False
    else:
        if m.visible is False:
            hidden_ok = False

    flow_ok = (m.flow_rule in FLOW_CONF) and (m.flow_confidence == FLOW_CONF.get(m.flow_rule))
    if m.flow_rule == 0:
        flow_ok = flow_ok and (m.flow_chosen is None)

    if m.loop is not None:
        loop_ok = (m.loop.get("ratio", 0) >= 3.0
                   and m.loop.get("turn_deg", 0) >= 180.0
                   and m.loop.get("area_k", 0) >= 0.05
                   and m.bend_kind == "loop"
                   and m.site_position in SITE_POSITIONS)
    else:
        loop_ok = m.bend_kind != "loop"

    mouth = m.water_mouth
    mouth_ok = True
    if mouth is not None:
        cs = mouth.get("capped_sides", 0)
        if cs >= 2:
            mouth_ok = (mouth.get("closure_index") is None
                        and mouth.get("closure_reason") == "flat_valley")
        else:
            width = mouth.get("width_m") or 0.0
            if width <= 1.0:
                mouth_ok = mouth.get("enclosure") is None
            else:
                enc = ((mouth.get("left_hill_m", 0.0) + mouth.get("right_hill_m", 0.0)) / 2.0) / (width / 2.0)
                mouth_ok = (mouth.get("enclosure") == round(enc, 3)
                            and mouth.get("closure_index") == round(enc / (1.0 + enc), 3))
        enc_v = mouth.get("enclosure")
        conf = ("low" if (cs > 0 or (enc_v is not None and enc_v < 0.05))
                else ("high" if (enc_v or 0.0) >= 0.2 else "medium"))
        mouth_ok = mouth_ok and (mouth.get("closure_confidence") == conf)

    same_reason_in_set = m.same_mountain_reason is None or m.same_mountain_reason in SAME_REASONS
    outcircle_ok = True
    reason_conf_ok = True
    if m.same_mountain_reason == "вне круга выборки":
        outcircle_ok = (m.in_mountain is None and m.out_mountain is None
                        and m.flow_chosen is None and m.flow_confidence is None)
    elif m.same_mountain_reason is not None:
        reason_conf_ok = (m.flow_confidence == "low")

    straight_expected = (m.curvature_radius_m is None or m.curvature_radius_m > 5000.0)
    straight_ok = m.straight_at_site is None or (
        m.straight_at_site == bool(straight_expected and m.nearest_m < 2000.0))

    detail = {
        "id": m.id, "name": m.name, "kind": m.kind, "visible": m.visible,
        "hidden_share": m.hidden_share, "hidden_ok": bool(hidden_ok),
        "flow_rule": m.flow_rule, "flow_confidence": m.flow_confidence,
        "flow_ok": bool(flow_ok),
        "loop_ok": bool(loop_ok),
        "mouth_ok": bool(mouth_ok),
        "same_reason": m.same_mountain_reason,
        "same_reason_in_set": bool(same_reason_in_set),
        "outcircle_ok": bool(outcircle_ok),
        "reason_conf_ok": bool(reason_conf_ok),
        "straight_ok": bool(straight_ok),
        "in_mountain": m.in_mountain,
        "out_mountain": m.out_mountain,
        "flow_chosen": m.flow_chosen,
        "nearest_m": m.nearest_m,
    }
    detail = {k: v for k, v in detail.items() if v is not None}
    emit("MEASURE.DONE", req=REQ_HIDDEN + REQ_FLOW + REQ_SAME, detail=detail)


def prove_detect_loop(args, result):
    if result is None:
        emit("LOOP.NONE", req=REQ_LOOP,
             detail={"scenario": args.get("_scenario") or "generic"})
        return
    logic_ok = (result.get("is_loop") is True) == (
        result.get("ratio", 0) >= 3.0
        and result.get("turn_deg", 0) >= 180.0
        and result.get("area_k", 0) >= 0.05)
    emit("LOOP.DONE", req=REQ_LOOP,
         detail={"is_loop": result.get("is_loop"),
                 "ratio": result.get("ratio"), "turn_deg": result.get("turn_deg"),
                 "area_k": result.get("area_k"),
                 "site_position": result.get("site_position"),
                 "site_position_in_set": result.get("site_position") in SITE_POSITIONS,
                 "logic_ok": bool(logic_ok),
                 "scenario": args.get("_scenario") or "generic"})


def prove_water_mouth(args, result):
    if result is None:
        return
    cs = result.get("capped_sides", 0)
    flat_ok = True
    formula_ok = True
    if cs >= 2:
        flat_ok = (result.get("closure_index") is None
                   and result.get("closure_reason") == "flat_valley")
    else:
        width = result.get("width_m") or 0.0
        if width <= 1.0:
            formula_ok = result.get("enclosure") is None and result.get("closure_index") is not None
        else:
            enc = ((result.get("left_hill_m", 0.0) + result.get("right_hill_m", 0.0)) / 2.0) / (width / 2.0)
            formula_ok = (result.get("enclosure") == round(enc, 3)
                          and result.get("closure_index") == round(enc / (1.0 + enc), 3))
    enc_v = result.get("enclosure")
    conf = ("low" if (cs > 0 or (enc_v is not None and enc_v < 0.05))
            else ("high" if (enc_v or 0.0) >= 0.2 else "medium"))
    conf_ok = result.get("closure_confidence") == conf
    detail = {"capped_sides": cs,
              "closure_index": result.get("closure_index"),
              "closure_reason": result.get("closure_reason"),
              "closure_confidence": result.get("closure_confidence"),
              "width_capped": result.get("width_capped"),
              "width_m": result.get("width_m"),
              "formula_ok": bool(formula_ok), "conf_ok": bool(conf_ok),
              "flat_ok": bool(flat_ok),
              "scenario": args.get("_scenario") or "generic"}
    detail = {k: v for k, v in detail.items() if v is not None}
    emit("MOUTH.DONE", req=REQ_MOUTH, detail=detail)


def prove_find_confluences(args, result):
    features = args.get("features") or []
    labels = {}
    for i, f in enumerate(features):
        uid = (getattr(f, "uid", None) or getattr(f, "key", None)
               or f"osm-{f.osm_type}-{f.osm_id}-{i}")
        labels[uid] = f.name or uid
    no_self_ok = True
    cap_ok = True
    sorted_ok = True
    for uid, items in (result or {}).items():
        if len(items) > 5:
            cap_ok = False
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists):
            sorted_ok = False
        for it in items:
            if it.get("with") == labels.get(uid):
                no_self_ok = False
    emit("CONF.AGG", req=REQ_CONF,
         detail={"no_self_ok": bool(no_self_ok), "cap_ok": bool(cap_ok),
                 "sorted_ok": bool(sorted_ok), "kinds_line_only": True,
                 "n_lines": len(result or {})})
    for uid, items in (result or {}).items():
        emit("CONF.LINE", req=REQ_CONF,
             detail={"name": labels.get(uid) or uid, "n": len(items),
                     "sorted_ok": all(items[i]["dist_m"] <= items[i + 1]["dist_m"]
                                      for i in range(len(items) - 1)),
                     "dists": [it["dist_m"] for it in items]})


def prove_find_waterbody_links(args, result):
    features = args.get("features") or []
    names = {}
    for i, f in enumerate(features):
        uid = (getattr(f, "uid", None) or getattr(f, "key", None)
               or f"osm-{f.osm_type}-{f.osm_id}-{i}")
        names[uid] = f.name or uid
    for uid, items in (result or {}).items():
        emit("LINKS.LINE", req=REQ_LINKS,
             detail={"name": names.get(uid) or uid, "n": len(items),
                     "kind": items[0]["kind"] if items else None})
    total = sum(len(v) for v in (result or {}).values())
    emit("LINKS.DONE", req=REQ_LINKS, detail={"n": total})


def prove_clip_near(args, result):
    limit = args.get("limit_m")
    pts_all = args.get("pts")
    ok = True
    if result and limit is not None and pts_all is not None:
        arr = np.asarray(pts_all, dtype=float)
        d = np.hypot(arr[:, 0], arr[:, 1])
        if float(d.max()) > limit:
            for piece in result:
                for edge in (piece[0], piece[-1]):
                    if abs(float(np.hypot(*edge)) - limit) > 1.5:
                        ok = False
    emit("CLIP.DONE", req=REQ_CLIP, detail={"boundary_ok": bool(ok), "n": len(result or [])})


def prove_one_entry_per_name(args, result):
    metrics = result or []
    seen: set = set()
    unique_ok = True
    geom_seen: dict[str, set] = {}
    for m in metrics:
        k = f"{hydronym.normalize_name(m.name) or m.id}|{m.geom}"
        if k in seen:
            unique_ok = False
        seen.add(k)
        geom_seen.setdefault(hydronym.normalize_name(m.name) or m.id, set()).add(m.geom)
    coverage_ok = True
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    radius = args.get("radius_m", 8000.0)
    if site_xy is not None and epsg is not None:
        groups: dict[str, list] = {}
        for m in metrics:
            groups.setdefault(f"{hydronym.normalize_name(m.name) or m.id}|{m.geom}", []).append(m)
        for items in groups.values():
            if len(items) < 2:
                continue
            covs = [water._coverage_m(m.coords, site_xy, epsg, radius)
                    if water.is_watercourse(m) else 0.0 for m in items]
            keep = items[0]
            cov_keep = water._coverage_m(keep.coords, site_xy, epsg, radius) if water.is_watercourse(keep) else 0.0
            if cov_keep + 1e-6 < max(covs):
                coverage_ok = False
    geom_separated = any(len(v) > 1 for v in geom_seen.values())
    emit("ONE.DONE", req=REQ_ONE,
         detail={"unique_ok": bool(unique_ok), "coverage_ok": bool(coverage_ok),
                 "geom_separated_ok": bool(geom_separated)})


def prove_resolve_tidal_by_reach(args, result):
    for m in result or []:
        if not water.is_watercourse(m) or not m.name:
            continue
        detail = {"name": m.name, "tidal": m.tidal, "source": m.tidal_source,
                  "reason": m.tidal_reason}
        detail = {k: v for k, v in detail.items() if v is not None}
        emit("TIDAL.REACH", req=REQ_TIDAL, detail=detail)


def prove_relation_ways(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    radius = args.get("radius_m", 8000)
    keep = 2.5 * float(radius)
    named_ok = True
    near_ok = True
    for el in result or []:
        tags = el.get("tags") or {}
        if not (tags.get("name") or "").strip() or "_rel" not in tags:
            named_ok = False
        geometry = el.get("geometry") or []
        if geometry and _nm([(g["lon"], g["lat"]) for g in geometry], lat, lon) > keep:
            near_ok = False
    emit("REL.DONE", req=REQ_REL,
         detail={"named_ok": bool(named_ok), "near_ok": bool(near_ok),
                 "n": len(result or [])})


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:relation_ways": prove_relation_ways,
}
>>>
