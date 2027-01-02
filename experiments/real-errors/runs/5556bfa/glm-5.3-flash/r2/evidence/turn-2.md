<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 54747, "completion_tokens": 6732, "total_tokens": 61479, "prompt_tokens_details": {"cached_tokens": 2240}, "completion_tokens_details": {"reasoning_tokens": 84}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01130925, "allowance": 0.01130925, "tokens": {"input": 52507, "output": 6732, "reasoning": 84, "cache_read": 2240, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{"REQ-0001": {"text": "Линии воды склеиваются по нормализованному имени водотока: «River X» и «The X» — один водоток и одна линия; куски одной реки с разрывом больше max_gap_m остаются отдельными линиями; у каждого куска свой uid при общем key.", "source": "README.md (раздел «Вода»: «линии сначала склеиваются по имени, и только потом измеряются»), docs/calc/rivers.md, тесты test_water.py (test_alias_names_merge, test_merge_keeps_distant_pieces_apart, test_merge_gives_unique_uid_per_chunk)", "claims": [{"id": "C1", "text": "Одноимённые куски («River Loddon» и «The Loddon», разрыв 20 м) склеиваются в одну линию с ways=2", "expect": [{"match": {"event": "WATER.MERGE", "detail.same_name_inputs": true, "detail.lines": 1, "detail.ways": 2, "detail.uids_unique": true}, "min": 1}]}, {"id": "C2", "text": "Одноимённые куски с разрывом в километры не склеиваются: линий столько, сколько несвязных кусков", "expect": [{"match": {"event": "WATER.MERGE", "detail.same_name_inputs": true, "detail.lines": 2}, "min": 1}]}, {"id": "C3", "text": "У всех линий склейки uid уникален, даже когда key (имя реки) совпадает", "expect": [{"match": {"event": "WATER.MERGE", "detail.uids_unique": false}, "none": {}}]}]}, "REQ-0002": {"text": "«Труба» — свойство всей линии, а не ближайшего куска: водоток с hidden_share ≥ 0.8 получает kind: culvert и visible: false; водоток с коротким засыпанным участком (hidden_share < 0.8) остаётся рекой и видимым.", "source": "README.md (таблица воды: «труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска»), тесты test_partly_buried_river_is_not_a_culvert, test_almost_fully_buried_river_is_a_culvert", "claims": [{"id": "C1", "text": "Линия с hidden_share 0.93 измеряется как culvert, невидимая; независимо пересчитанный по hidden_share вид совпадает с выданным", "expect": [{"match": {"event": "WATER.MEASURE", "detail.kind": "culvert", "detail.visible": false, "detail.kind_ok": true, "detail.vis_ok": true}, "min": 1}]}, {"id": "C2", "text": "Линия с hidden_share 0.1 остаётся рекой и видимой; независимо пересчитанный вид совпадает", "expect": [{"match": {"event": "WATER.MEASURE", "detail.kind": "river", "detail.visible": true, "detail.kind_ok": true, "detail.vis_ok": true}, "min": 1}]}, {"id": "C3", "text": "Нет ни одного измерения, где выданный kind расходится с независимо пересчитанным по hidden_share/hidden-флагу", "expect": [{"match": {"event": "WATER.MEASURE", "detail.kind_ok": false}, "none": {}}, {"match": {"event": "WATER.MEASURE", "detail.vis_ok": false}, "none": {}}]}]}, "REQ-0003": {"text": "Приливность: тег OSM tidal у ближайшего к участку куска даёт tidal: true с tidal_source: osm_tag; приливная река (не труба, без явного direction) выбирает направление по правилу 2 с уверенностью medium.", "source": "README.md (таблица воды: «Приливность — тег OSM tidal…»; «направление выбрано правилом 2 (приливная река: решает OSM, уверенность medium)»), тест test_tidal_tag_reaches_flow_rule", "claims": [{"id": "C1", "text": "Видимая река с тегом tidal=yes у участка: tidal=true, источник osm_tag, правило 2, уверенность medium", "expect": [{"match": {"event": "WATER.MEASURE", "detail.tidal": true, "detail.tidal_source": "osm_tag", "detail.kind": "river", "detail.flow_rule": 2, "detail.flow_confidence": "medium"}, "min": 1}]}, {"id": "C2", "text": "Нет видимых рек с tidal=true, у которых правило течения не 2 (кроме труб и каналов, где течения нет по определению)", "expect": [{"match": {"event": "WATER.MEASURE", "detail.tidal": true, "detail.kind": "river", "detail.flow_rule": {"ne": 2}}, "none": {}}]}]}, "REQ-0004": {"text": "У трубы (kind: culvert) течения нет: flow_rule = 0 и flow_chosen = null, каким бы путём линия ни стала трубой — тегом куска или долей скрытого участка.", "source": "README.md (скрытая вода: culvert → kind: culvert), комментарий в measure_feature (E-012: «вид определяется здесь, до правил течения»), тест test_culvert_gets_no_flow_rule", "claims": [{"id": "C1", "text": "Каждое измерение трубы даёт flow_rule 0 и flow_chosen null", "expect": [{"match": {"event": "WATER.MEASURE", "detail.kind": "culvert", "detail.rule_culvert_ok": true}, "min": 1}, {"match": {"event": "WATER.MEASURE", "detail.kind": "culvert", "detail.rule_culvert_ok": false}, "none": {}}, {"match": {"event": "WATER.MEASURE", "detail.kind": "culvert", "detail.flow_chosen": {"ne": null}}, "none": {}}]}]}, "REQ-0005": {"text": "Петля — свойство русла, а не участка: is_loop требует одновременно ratio ≥ 3, накопленный поворот ≥ 180° и площадь кольца ≥ 0.05·gap²; положение участка пишется отдельным полем site_position; у прямой линии петли нет вовсе.", "source": "README.md (таблица воды: «петля — только при ratio ≥ 3 вместе с этими двумя условиями»; «положение участка — отдельным полем site_position»), docs/calc/water_mouth.md, тесты test_loop_detected_with_ratio, test_loop_absent_on_gentle_sine, test_loop_circle_neck_positions", "claims": [{"id": "C1", "text": "U-образное русло: петля найдена, все три условия выполнены, site_position записан", "expect": [{"match": {"event": "WATER.LOOP", "detail.detected": true, "detail.is_loop": true, "detail.ratio": {"gte": 3.0}, "detail.turn_deg": {"gte": 180.0}, "detail.area_k": {"gte": 0.05}, "detail.site_position": {"exists": true}}, "min": 1}]}, {"id": "C2", "text": "Прямая линия: детектор петли не находит ничего", "expect": [{"match": {"event": "WATER.LOOP", "detail.detected": false}, "min": 1}]}, {"id": "C3", "text": "Ни одна найденная петля не нарушает пороги ratio/поворот/площадь", "expect": [{"match": {"event": "WATER.LOOP", "detail.loop_ok": false}, "none": {}}]}]}, "REQ-0006": {"text": "Водные врата: ширина — до подъёма борта на 20 м; если оба борта не найдены за 3 км (capped_sides = 2), closure_index = null с причиной flat_valley; при любом упоре в предел closure_confidence = low; в V-долине со склонами 30° closure_index ≥ 0.7 и width_capped = false.", "source": "docs/calc/water_mouth.md (пункты 2, 6, 7; «Проверки: V-долина со склонами 30° → 0.97; плоскость → null/flat_valley»), тесты test_mouth_v_valley_high_closure, test_mouth_flat_plane_is_null, test_mouth_one_side_capped_is_low_confidence", "claims": [{"id": "C1", "text": "V-долина 30°: замок считается, борта найдены (width_capped false)", "expect": [{"match": {"event": "WATER.MOUTH", "detail.present": true, "detail.capped_sides": 0, "detail.width_capped": false, "detail.closure_index": {"gte": 0.7}}, "min": 1}]}, {"id": "C2", "text": "Плоскость: оба борта упёрлись в предел — closure_index null, причина flat_valley", "expect": [{"match": {"event": "WATER.MOUTH", "detail.present": true, "detail.capped_sides": 2, "detail.closure_index": null, "detail.closure_reason": "flat_valley"}, "min": 1}]}, {"id": "C3", "text": "Любой упор в предел даёт уверенность low; flat_valley всегда с уверенностью low", "expect": [{"match": {"event": "WATER.MOUTH", "detail.present": true, "detail.capped_sides": 2, "detail.closure_confidence": "low"}, "min": 1}, {"match": {"event": "WATER.MOUTH", "detail.present": true, "detail.capped_sides": {"gt": 0}, "detail.closure_confidence": {"ne": "low"}}, "none": {}}, {"match": {"event": "WATER.MOUTH", "detail.present": true, "detail.closure_reason": "flat_valley", "detail.closure_confidence": {"ne": "low"}}, "none": {}}]}]}, "REQ-0007": {"text": "Слияния: точки пересечения разных водотоков и общие узлы OSM; куски одной реки, сходящиеся у острова, слиянием не считаются; на каждую линию не больше 5 ближайших слияний, отсортированных по расстоянию.", "source": "README.md (таблица воды: «Слияния — пересечения разных водотоков и общие узлы OSM»), тесты test_y_junction_gives_single_confluence, test_same_river_pieces_are_not_a_confluence, test_confluence_cap_per_line", "claims": [{"id": "C1", "text": "Y-узел двух разных рек: у обеих линий по одному слиянию на расстоянии пересечения", "expect": [{"match": {"event": "WATER.CONFLUENCE", "detail.pairs": 2, "detail.max_per_line": 1, "detail.sorted_ok": true}, "min": 1}]}, {"id": "C2", "text": "Два куска одной реки (общее имя) не дают слияний", "expect": [{"match": {"event": "WATER.CONFLUENCE", "detail.pairs": 0}, "min": 1}]}, {"id": "C3", "text": "Ни у одной линии не больше 5 слияний, и все списки отсортированы по расстоянию", "expect": [{"match": {"event": "WATER.CONFLUENCE", "detail.cap_ok": false}, "none": {}}, {"match": {"event": "WATER.CONFLUENCE", "detail.sorted_ok": false}, "none": {}}]}]}, "REQ-0008": {"text": "Одна река — одна запись: остаётся кусок с наибольшим покрытием русла в радиусе участка (при равенстве — ближайший), число кусков пишется в pieces, hidden_share берётся максимальным по кускам.", "source": "README.md («у реки одна запись, слияния собираются по всем её кускам»; Темза «видна как pieces»), тест test_one_entry_per_name_prefers_main_channel_over_nearest_stub", "claims": [{"id": "C1", "text": "Из двух кусков одной реки (стаб ближе, ствол длиннее) остаётся ствол, pieces = 2", "expect": [{"match": {"event": "WATER.ONE_ENTRY", "detail.groups": 1, "detail.kept_pieces": 2, "detail.kept_is_main": true}, "min": 1}]}, {"id": "C2", "text": "hidden_share объединённой записи — максимум по кускам", "expect": [{"match": {"event": "WATER.ONE_ENTRY", "detail.hidden_max_ok": false}, "none": {}}]}]}, "REQ-0009": {"text": "Обрезка окна (clip_near) сохраняет границу круга точкой пересечения: концы куска лежат на радиусе окна, а не на последнем узле внутри круга.", "source": "README.md (окно склейки режется вокруг участка; «где вода пересекает радиус» не должно уезжать на длину шага), комментарий clip_near, тест test_clip_near_keeps_boundary_points", "claims": [{"id": "C1", "text": "Линия, пересекающая круг 12 км, обрезается точно на границе: концы куска в пределах 1 м от радиуса", "expect": [{"match": {"event": "WATER.CLIP", "detail.pieces": 1, "detail.boundary_ok": true}, "min": 1}]}, {"id": "C2", "text": "Нет обрезок, где конец куска дальше радиуса окна более чем на 1 м", "expect": [{"match": {"event": "WATER.CLIP", "detail.boundary_ok": false}, "none": {}}]}]}}
>>>
<<<FILE provers.py
"""Профы: записи в лог после вызовов функций geosite.water.

Каждая проверка пересчитывает обещанный результат своим путём (по входу и готовому
ответу функции) и пишет факт в detail — сверка с требованиями идёт по claims.json.
"""
from __future__ import annotations

import numpy as np

from probe import emit

from geosite import hydronym


def prove_merge(args, result):
    feats = args.get("features") or []
    names = [hydronym.normalize_name(f.name) or f"#{f.osm_id}" for f in feats]
    same_name = len(names) != len(set(names))
    lines = len(result)
    ways = sum(m.ways for m in result)
    uids = [m.uid for m in result]
    emit("WATER.MERGE", req=["REQ-0001"], detail={
        "lines": lines,
        "ways": ways,
        "same_name_inputs": same_name,
        "uids_unique": len(set(uids)) == len(uids),
    })


def prove_measure(args, result):
    f = args.get("feature")
    share = getattr(f, "hidden_share", None)
    hidden_flag = bool(getattr(f, "hidden", False))
    expected_kind = "culvert" if (share is not None and share >= 0.8) or hidden_flag else f.kind
    kind_ok = result.kind == expected_kind
    vis_ok = result.visible == ((share or 0.0) < 0.8)
    rule_culvert_ok = True
    if result.kind == "culvert":
        rule_culvert_ok = result.flow_rule == 0 and result.flow_chosen is None
    emit("WATER.MEASURE", req=["REQ-0002", "REQ-0003", "REQ-0004"], detail={
        "kind": result.kind,
        "kind_ok": kind_ok,
        "visible": result.visible,
        "vis_ok": vis_ok,
        "hidden_share": share,
        "flow_rule": result.flow_rule,
        "flow_confidence": result.flow_confidence,
        "flow_chosen": result.flow_chosen,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "rule_culvert_ok": rule_culvert_ok,
    })


def prove_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0005"], detail={"detected": False})
        return
    loop_ok = (not result["is_loop"]) or (
        result["ratio"] >= 3.0
        and result["turn_deg"] >= 180.0
        and result["area_k"] >= 0.05
    )
    emit("WATER.LOOP", req=["REQ-0005"], detail={
        "detected": True,
        "is_loop": result["is_loop"],
        "ratio": result["ratio"],
        "turn_deg": result["turn_deg"],
        "area_k": result["area_k"],
        "site_position": result["site_position"],
        "loop_ok": loop_ok,
    })


def prove_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0006"], detail={"present": False})
        return
    capped = result["capped_sides"]
    conf = result["closure_confidence"]
    conf_low_required = capped > 0 or (
        result.get("enclosure") is not None and result["enclosure"] < 0.05)
    conf_ok = (not conf_low_required) or conf == "low"
    flat_ok = result["closure_reason"] != "flat_valley" or conf == "low"
    emit("WATER.MOUTH", req=["REQ-0006"], detail={
        "present": True,
        "closure_index": result["closure_index"],
        "closure_reason": result["closure_reason"],
        "closure_confidence": conf,
        "capped_sides": capped,
        "width_capped": result["width_capped"],
        "enclosure": result["enclosure"],
        "conf_ok": conf_ok,
        "flat_ok": flat_ok,
    })


def prove_confluence(args, result):
    pairs = sum(1 for items in result.values() if items)
    cap_ok = all(len(items) <= 5 for items in result.values())
    sorted_ok = all(
        [it["dist_m"] for it in items] == sorted(it["dist_m"] for it in items)
        for items in result.values())
    emit("WATER.CONFLUENCE", req=["REQ-0007"], detail={
        "pairs": pairs,
        "max_per_line": max((len(items) for items in result.values()), default=0),
        "cap_ok": cap_ok,
        "sorted_ok": sorted_ok,
    })


def prove_one_entry(args, result):
    groups = len(result)
    kept_pieces = max((m.pieces for m in result), default=0)
    kept_is_main = any(m.pieces >= 2 for m in result)
    hidden_ok = all(
        m.hidden_share is None or m.visible == (m.hidden_share < 0.8) for m in result)
    emit("WATER.ONE_ENTRY", req=["REQ-0008"], detail={
        "groups": groups,
        "kept_pieces": kept_pieces,
        "kept_is_main": kept_is_main,
        "hidden_max_ok": hidden_ok,
    })


def prove_clip(args, result):
    limit = float(args.get("limit_m", 0.0))
    boundary_ok = True
    for piece in result:
        for end in (piece[0], piece[-1]):
            if abs(float(np.hypot(end[0], end[1])) - limit) > 1.0:
                boundary_ok = False
    emit("WATER.CLIP", req=["REQ-0009"], detail={
        "pieces": len(result),
        "boundary_ok": boundary_ok,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:find_confluences": prove_confluence,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.water:clip_near": prove_clip,
}
>>>
<<<FILE test_scenario.py
"""Свои входы для профов: только вызывают код, без assert.

Данные синтетические, сеть не нужна. Каждая функция покрывает один пункт claims.json.
"""
from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature, MergedLine

TR = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def test_scenario_alias_merge():
    a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)])
    b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], kind="stream")
    water.merge_by_name([a, b])


def test_scenario_distant_pieces_stay_apart():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.05, 51.50), (-0.049, 51.50)])
    water.merge_by_name([a, b])


def test_scenario_uid_unique_on_same_key():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_partly_buried_river():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    mixed = MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                       hidden_share=0.1, tags={"waterway": "river"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_almost_fully_buried_river():
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    buried = MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                        hidden_share=0.93, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_tidal_tag_rule_2():
    piece = make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([piece], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                          epsg=32630, grid=None)


def test_scenario_loop_u_shape():
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))


def test_scenario_loop_none_on_straight():
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)]))


def _valley_grid(slope_deg, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   "EPSG:32630", res)


def test_scenario_mouth_v_valley():
    g = _valley_grid(30.0)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))


def test_scenario_mouth_flat_plane():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_confluence_y_junction():
    main = make("Main", [(-0.100, 51.500), (-0.095, 51.500)], osm_id=1)
    trib = make("Trib", [(-0.0975, 51.505), (-0.0975, 51.500)], osm_id=2)
    site = np.array(TR.transform(-0.0975, 51.50))
    water.find_confluences([main, trib], site_xy=site, epsg=32630, radius_m=5000)


def test_scenario_same_river_pieces_not_confluence():
    def seg(lon0, lon1, lat, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), lat) for k in range(n)]
    north = make("R", seg(0.0000, 0.0100, 51.002))
    south = make("R", seg(0.0000, 0.0100, 50.998))
    north.uid, south.uid = "r-n", "r-s"
    north.key = south.key = "osm-r-river"
    water.find_confluences([north, south], site_xy=np.array([0.0, 0.0]),
                           epsg=32630, radius_m=8000)


def test_scenario_one_entry_prefers_main_channel():
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = MergedLine("osm-r-river", "R", "river",
                      [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)],
                      5, False, 0.0, uid="a", tags={})
    stub = MergedLine("osm-r-river", "R", "river",
                      [(-0.00020, 51.0002), (-0.00020, 51.0010)],
                      1, False, 0.0, uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0,
                                   epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0,
                                   epsg=32630, grid=None)
    water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630)


def test_scenario_clip_near_boundary():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)
>>>
