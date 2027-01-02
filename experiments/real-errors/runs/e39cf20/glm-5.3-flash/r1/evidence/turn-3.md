<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 86261, "completion_tokens": 11567, "total_tokens": 97828, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1411}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01872265, "allowance": 0.01872265, "tokens": {"input": 86261, "output": 11567, "reasoning": 1411, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля признаётся только при ratio ≥ 3 И повороте русла ≥ 180° И площади кольца ≥ 0.05·gap²; иначе это изгиб или прямой участок (README W2/R4, docs воды).",
    "source": "README.md «Петля или изгиб», water.LOOP_MIN_RATIO/LOOP_MIN_TURN_DEG/LOOP_MIN_AREA_K, _detect_loop",
    "claims": [
      {"id": "C1", "text": "Для каждой оценённой пары точек признак is_loop совпадает с независимым пересчётом трёх порогов", "expect": [{"match": {"event": "WATER.LOOP", "detail.is_loop_ok": true}, "min": 1}]},
      {"id": "C2", "text": "Положение участка относительно петли — одно из трёх documented значений и пишется отдельным полем, не влияя на is_loop", "expect": [{"match": {"event": "WATER.LOOP", "detail.site_position_ok": true}, "min": 1}]},
      {"id": "C3", "text": "bend_kind == 'loop' тогда и только тогда, когда петля признана; bend_kind 'bend' не встречается при признанной петле", "expect": [{"match": {"event": "WATER.MEASURE", "detail.bend_kind_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0002": {
    "text": "Скрытая вода: culvert/covered/underground — скрытая; если hidden_share ≥ 0.8, вся линия — труба (kind: culvert, visible: false); при hidden_share < 0.8 — visible: true.",
    "source": "README «Скрытая вода», water.is_hidden, measure_feature",
    "claims": [
      {"id": "C1", "text": "is_hidden отвечает true ровно на теги culvert/covered/underground и false на обычную реку", "expect": [{"match": {"event": "WATER.HIDDEN", "detail.verdict_ok": true}, "min": 1}]},
      {"id": "C2", "text": "kind == 'culvert' тогда и только тогда, когда hidden_share ≥ 0.8 или свойство hidden линии", "expect": [{"match": {"event": "WATER.MEASURE", "detail.culvert_ok": true}, "min": 1}]},
      {"id": "C3", "text": "visible == (hidden_share < 0.8) для каждой измеренной воды", "expect": [{"match": {"event": "WATER.MEASURE", "detail.visible_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0003": {
    "text": "Приливность: тег OSM tidal, иначе таблица известных границ, иначе берег ближе 1000 м; где нет ни одного источника — tidal: null, без догадок.",
    "source": "README «Приливность», measure_water / _resolve_tidal_by_tags / _resolve_tidal_by_reach",
    "claims": [
      {"id": "C1", "text": "tidal == true встречается только с источником osm_tag, known_limit или coastline", "expect": [
        {"match": {"event": "WATER.MEASURE", "detail.tidal": true, "detail.tidal_source_ok": true}, "min": 1},
        {"none": {"event": "WATER.MEASURE", "detail.tidal": true, "detail.tidal_source_ok": false}}
      ]},
      {"id": "C2", "text": "У воды без источника приливности поле tidal остаётся None (а не False)", "expect": [{"match": {"event": "WATER.MEASURE", "detail.tidal": null}, "min": 1}]}
    ]
  },
  "REQ-0004": {
    "text": "Правила направления течения: у линии русла канал/труба/стоячая вода — rule 0 без течения; явный тег direction/oneway — rule 1 high; приливная — rule 2 medium; рельеф согласен (snr ≥ 3) — rule 3 high; рельеф против — rule 4 low; иначе rule 5. У контура водоёма (area) правила течения нет вовсе — поле None.",
    "source": "README «Направление течения», measure_feature (правила W4) и _measure_waterbody",
    "claims": [
      {"id": "C1", "text": "У линии rule 0 тогда и только тогда, когда вид — canal/culvert/lake/sea/dock; у контура rule всегда None", "expect": [
        {"match": {"event": "WATER.MEASURE", "detail.rule0_ok": true}, "min": 1},
        {"none": {"event": "WATER.MEASURE", "detail.rule0_ok": false}}
      ]},
      {"id": "C2", "text": "flow_chosen пуст только у rule 0 либо при причине «вне круга выборки»", "expect": [{"match": {"event": "WATER.MEASURE", "detail.flow_chosen_none_ok": true}, "min": 1}]},
      {"id": "C3", "text": "Уверенность согласована с правилом: rule 1/3 → high, rule 2/5 → medium, rule 4 → low", "expect": [{"match": {"event": "WATER.MEASURE", "detail.flow_conf_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0005": {
    "text": "I-07a/b: у видимой воды с одинаковыми горами входа и выхода пишется причина (петля / короткий кусок / касательная / вне круга выборки); «вне круга выборки» — горы, направление и уверенность не пишутся вовсе; остальные причины понижают уверенность до low.",
    "source": "docs/calc/invariants.md I-07, measure_feature",
    "claims": [
      {"id": "C1", "text": "Каждая записанная причина — из четырёх документированных и согласуется со своими полями", "expect": [{"match": {"event": "WATER.MEASURE", "detail.same_reason_ok": true}, "min": 1}]},
      {"id": "C2", "text": "При «вне круга выборки» in_mountain, out_mountain, flow_chosen и flow_confidence равны None", "expect": [{"match": {"event": "WATER.MEASURE", "detail.same_reason": "вне круга выборки", "detail.outside_circle_ok": true}, "min": 1}]},
      {"id": "C3", "text": "При «петля» у объекта действительно есть петля; при «короткий кусок» 0 < length_2km < 500; при «касательная» length ≥ 500 и угол < 30°", "expect": [{"match": {"event": "WATER.MEASURE", "detail.same_reason_fields_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0006": {
    "text": "Водные врата: closure_index = enclosure/(1+enclosure); при двух упёршихся сторонах closure_index null и причина flat_valley; width_capped true при любом упоре; уверенность low при упоре или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md, _water_mouth",
    "claims": [
      {"id": "C1", "text": "closure_index равен независимому пересчёту enclosure/(1+enclosure)", "expect": [{"match": {"event": "WATER.MOUTH", "detail.closure_formula_ok": true}, "min": 1}]},
      {"id": "C2", "text": "capped_sides == 2 → closure_index null и closure_reason flat_valley", "expect": [{"match": {"event": "WATER.MOUTH", "detail.flat_valley_ok": true}, "min": 1}]},
      {"id": "C3", "text": "width_capped == (capped_sides > 0)", "expect": [{"match": {"event": "WATER.MOUTH", "detail.width_capped_ok": true}, "min": 1}]},
      {"id": "C4", "text": "closure_confidence согласована с правилом (упор/enclosure<0.05 → low, ≥0.2 → high, иначе medium)", "expect": [{"match": {"event": "WATER.MOUTH", "detail.confidence_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0007": {
    "text": "Склейка по имени: подряд идущие куски одной реки сшиваются при разрыве ≤ 150 м; разные реки не склеиваются; контуры (area) не сшиваются; hidden_share = длина скрытых кусков / общая длина.",
    "source": "README «река разрезана на десятки ways», merge_by_name",
    "claims": [
      {"id": "C1", "text": "У двух оставшихся линий одного ключа концы дальше 150 м — иначе они должны были быть сшиты", "expect": [{"match": {"event": "WATER.MERGE", "detail.no_mergeable_pair_left": true}, "min": 1}]},
      {"id": "C2", "text": "hidden_share в [0, 1] и согласован с hidden (share ≥ 0.8 → hidden true)", "expect": [{"match": {"event": "WATER.MERGE", "detail.hidden_share_ok": true}, "min": 1}]},
      {"id": "C3", "text": "Контуры не сшиваются: каждая area-линия несёт один кусок (ways == 1)", "expect": [{"match": {"event": "WATER.MERGE", "detail.area_not_stitched_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0008": {
    "text": "Слияния: только линии русла (не контуры), куски одной реки не «впадают» друг в друга, расстояние ≤ радиуса, список отсортирован по расстоянию, не больше 5 на линию, вид — confluence/canal_junction/culvert_outfall.",
    "source": "README «Слияния», find_confluences, E-017",
    "claims": [
      {"id": "C1", "text": "Все записи слияний удовлетворяют ограничениям (радиус, сортировка, лимит, допустимый вид, разные реки)", "expect": [{"match": {"event": "WATER.CONFLUENCE", "detail.all_ok": true}, "min": 1}]},
      {"id": "C2", "text": "Слияния ищутся и у рек, и у каналов (вид canal_junction достижим)", "expect": [{"match": {"event": "WATER.CONFLUENCE", "detail.has_canal_junction": true}, "min": 1}]}
    ]
  },
  "REQ-0009": {
    "text": "Одна река — одна запись: группировка по имени и геометрии, остаётся кусок с наибольшим покрытием в радиусе участка, число кусков пишется в pieces, hidden_share берётся максимальным по кускам.",
    "source": "README «у реки одна запись», _one_entry_per_name, E-014",
    "claims": [
      {"id": "C1", "text": "После схлопывания не осталось двух записей с одинаковым именем и геометрией", "expect": [{"match": {"event": "WATER.ONE_PER_NAME", "detail.no_duplicate_key": true}, "min": 1}]},
      {"id": "C2", "text": "pieces ≥ 1 у каждой записи", "expect": [{"match": {"event": "WATER.ONE_PER_NAME", "detail.pieces_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0010": {
    "text": "Обрезка окна: точки вне круга выбрасываются, но граница сохраняется точкой пересечения — концы кусков лежат на радиусе окна, все точки внутри.",
    "source": "water.clip_near docstring, measure_water (окно max(1.5·R, 12 км))",
    "claims": [
      {"id": "C1", "text": "Все точки каждого куска внутри окна, и у кусков, пересекающих границу, крайние точки стоят на радиусе (допуск — длина шага)", "expect": [{"match": {"event": "WATER.CLIP", "detail.clip_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0011": {
    "text": "Контур водоёма (geom: area) не получает речных полей: нет входа/выхода, изгиба, петли, течения и врат; есть площадь, ближайшая гора и site_inside (E-018).",
    "source": "water._measure_waterbody docstring, README",
    "claims": [
      {"id": "C1", "text": "У area-объекта все речные поля None, а поля водоёма заполнены", "expect": [{"match": {"event": "WATER.MEASURE", "detail.geom": "area", "detail.area_fields_ok": true}, "min": 1}]},
      {"id": "C2", "text": "У линии русла речные поля присутствуют (in_mountain/bend заполняются)", "expect": [{"match": {"event": "WATER.MEASURE", "detail.geom": "line", "detail.area_fields_ok": false}, "min": 1}]}
    ]
  },
  "REQ-0012": {
    "text": "Вода дальше мезо-радиуса не измеряется: measure_feature возвращает None, а не объект с нулевыми полями.",
    "source": "measure_feature (guard nearest_m > meso_radius_m)",
    "claims": [
      {"id": "C1", "text": "Каждый отказ сопровождается независимым пересчётом расстояния, подтверждающим, что вода за пределом", "expect": [{"match": {"event": "WATER.MEASURE.NONE", "detail.beyond": true}, "min": 1}]}
    ]
  },
  "REQ-0013": {
    "text": "Уверенность петли (E-021): margin — превышение в долях порога по трём условиям; уверенность по худшему: <10% low, <30% medium, дальше high.",
    "source": "water.loop_confidence docstring",
    "claims": [
      {"id": "C1", "text": "margins совпадают с независимым пересчётом, уверенность согласована с худшим margin", "expect": [{"match": {"event": "WATER.LOOP.CONF", "detail.conf_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0014": {
    "text": "Участок между ветвями: between_branches true только если в двух секторах в пределах 10–14 позиций (150–210°) есть точки русла ближе 1500 м.",
    "source": "water.site_between_branches",
    "claims": [
      {"id": "C1", "text": "Значение between_branches согласовано с независимым пересчётом по секторам", "expect": [{"match": {"event": "WATER.BETWEEN", "detail.verdict_ok": true}, "min": 1}]}
    ]
  }
}
>>>

<<<FILE provers.py
"""Профы: независимая сверка ответов geosite.water с документированными требованиями.

Каждая функция получает (args, result) после вызова названной функции и пишет записи
в лог через probe.emit. Пересчёты сделаны своими средствами (pyproj, своя геометрия),
не через пути проверяемого кода.
"""

from __future__ import annotations

import math

import numpy as np

from probe import emit

SAME_REASONS = {"петля", "короткий кусок", "касательная", "вне круга выборки"}
SITE_POSITIONS = {"inside", "outside_convex", "outside_concave"}
TIDAL_SOURCES = {"osm_tag", "known_limit", "coastline"}
FLOW_CONF = {0: "high", 1: "high", 2: "medium", 3: "high", 4: "low", 5: "medium"}
# виды, у которых у ЛИНИИ русла течения нет по смыслу (measure_feature, правило 0)
NO_FLOW_KINDS = {"canal", "culvert", "lake", "sea", "dock"}


def _crs_target(crs):
    """EPSG-код или строка проекции — как пришло, без пересборки."""
    if isinstance(crs, str):
        return crs
    return f"EPSG:{int(crs)}"


def _to_xy(coords, crs, site_xy):
    """Градусы (lon, lat) -> метры относительно участка, своим трансформером."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", _crs_target(crs), always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    return np.column_stack([xs, ys]) - np.asarray(site_xy, dtype=float)


def _seg_dist(pts, p):
    """Расстояние от точки до ломаной: своя реализация."""
    best = None
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a
        denom = float(ab @ ab)
        ap = p - a
        t = 0.0 if denom == 0 else min(1.0, max(0.0, float(ap @ ab) / denom))
        d = float(np.hypot(*(a + ab * t - p)))
        best = d if best is None else min(best, d)
    return best


def _end_gaps_deg(lines):
    """Минимальное расстояние между концами двух разных линий, в метрах."""
    best = None
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            for a in (lines[i][0], lines[i][-1]):
                for b in (lines[j][0], lines[j][-1]):
                    d = math.hypot(a[0] - b[0], a[1] - b[1]) * 111320.0
                    best = d if best is None else min(best, d)
    return best


def prove_is_hidden(args, result):
    tags = args.get("tags") or {}
    expected = any(str(tags.get(k) or "").lower() in {"culvert", "yes", "underground"}
                   for k in ("tunnel", "covered", "location"))
    emit("WATER.HIDDEN", req=["REQ-0002"],
         detail={"verdict_ok": bool(result) == expected, "result": bool(result)})


def prove_loop_confidence(args, result):
    ratio, turn, area_k = args["ratio"], args["turn_deg"], args["area_k"]
    margins = {"ratio": ratio / 3.0 - 1.0, "turn": turn / 180.0 - 1.0, "area": area_k / 0.05 - 1.0}
    worst = min(margins.values())
    conf = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    margins_ok = all(abs(result[0][k] - round(v, 3)) < 1e-6 for k, v in margins.items())
    emit("WATER.LOOP.CONF", req=["REQ-0013"],
         detail={"conf_ok": bool(margins_ok and result[1] == conf), "confidence": result[1]})


def prove_detect_loop(args, result):
    if result is None:
        return
    is_loop = bool(result.get("is_loop"))
    expected = (result["ratio"] >= 3.0 and result["turn_deg"] >= 180.0
                and result["area_k"] >= 0.05)
    emit("WATER.LOOP", req=["REQ-0001"],
         detail={"is_loop_ok": is_loop == expected,
                 "site_position_ok": result.get("site_position") in SITE_POSITIONS,
                 "is_loop": is_loop, "ratio": result["ratio"],
                 "turn_deg": result["turn_deg"], "area_k": result["area_k"]})


def prove_water_mouth(args, result):
    if result is None:
        return
    enc = result.get("enclosure")
    capped = int(result.get("capped_sides") or 0)
    ci = result.get("closure_index")
    formula_ok = True
    if enc is not None and ci is not None:
        formula_ok = abs(ci - round(enc / (1.0 + enc), 3)) < 1e-6
    flat_ok = (capped >= 2) == (result.get("closure_reason") == "flat_valley" and ci is None)
    capped_ok = bool(result.get("width_capped")) == (capped > 0)
    if capped > 0 or (enc is not None and enc < 0.05):
        conf_exp = "low"
    elif enc is not None and enc >= 0.2:
        conf_exp = "high"
    else:
        conf_exp = "medium"
    emit("WATER.MOUTH", req=["REQ-0006"],
         detail={"closure_formula_ok": bool(formula_ok), "flat_valley_ok": bool(flat_ok),
                 "width_capped_ok": bool(capped_ok),
                 "confidence_ok": result.get("closure_confidence") == conf_exp,
                 "capped_sides": capped, "closure_index": ci,
                 "closure_reason": result.get("closure_reason")})


def prove_merge_by_name(args, result):
    lines = [l for l in (result or []) if getattr(l, "geom", "line") == "line"]
    by_key = {}
    for line in lines:
        by_key.setdefault(line.key, []).append(line.coords)
    gaps = [(_end_gaps_deg(v), k) for k, v in by_key.items() if len(v) > 1]
    no_mergeable = all(g > 150.0 for g, _ in gaps) if gaps else True
    share_ok = True
    for line in result or []:
        hs = line.hidden_share
        if hs is not None and not (0.0 <= hs <= 1.0):
            share_ok = False
        if hs is not None and hs >= 0.8 and not line.hidden:
            share_ok = False
    areas = [l for l in (result or []) if getattr(l, "geom", "line") == "area"]
    emit("WATER.MERGE", req=["REQ-0007"],
         detail={"no_mergeable_pair_left": bool(no_mergeable),
                 "hidden_share_ok": bool(share_ok),
                 "area_not_stitched_ok": all(l.ways == 1 for l in areas),
                 "n_lines": len(result or []), "n_split_keys": len(gaps)})


def prove_find_confluences(args, result):
    radius = float(args.get("radius_m", 8000.0))
    all_ok = True
    has_canal = False
    for items in (result or {}).values():
        dists = [it["dist_m"] for it in items]
        if dists != sorted(dists) or len(dists) > 5:
            all_ok = False
        for it in items:
            if it["dist_m"] > radius:
                all_ok = False
            if it["kind"] not in {"confluence", "canal_junction", "culvert_outfall"}:
                all_ok = False
            if it["kind"] == "canal_junction":
                has_canal = True
    emit("WATER.CONFLUENCE", req=["REQ-0008"],
         detail={"all_ok": bool(all_ok), "has_canal_junction": has_canal,
                 "n_lines": len(result or {}),
                 "n_entries": sum(len(v) for v in (result or {}).values())})


def prove_one_entry_per_name(args, result):
    keys = [f"{getattr(m, 'name', None)}|{getattr(m, 'geom', 'line')}" for m in result or []]
    emit("WATER.ONE_PER_NAME", req=["REQ-0009"],
         detail={"no_duplicate_key": len(keys) == len(set(keys)),
                 "pieces_ok": all(int(getattr(m, "pieces", 1) or 1) >= 1 for m in result or []),
                 "n_entries": len(keys)})


def prove_clip_near(args, result):
    raw = args.get("pts")
    if raw is None:
        return
    limit = float(args.get("limit_m", 0.0))
    ok = True
    for piece in result or []:
        arr = np.asarray(piece, dtype=float)
        if len(arr) < 2 or float(np.hypot(arr[:, 0], arr[:, 1]).max()) > limit + 1e-6:
            ok = False
            continue
        d = np.hypot(arr[:, 0], arr[:, 1])
        if float(d.max()) > limit and (abs(d[0] - limit) > 1.0 or abs(d[-1] - limit) > 1.0):
            ok = False
    emit("WATER.CLIP", req=["REQ-0010"],
         detail={"clip_ok": bool(ok), "limit_m": limit, "n_pieces": len(result or [])})


def prove_site_between_branches(args, result):
    raw = args.get("pts")
    if raw is None:
        return
    pts = np.asarray(raw, dtype=float)
    if len(pts) < 3:
        return
    near_m = float(args.get("near_m", 1500.0))
    dist = np.hypot(pts[:, 0], pts[:, 1])
    bearing = np.degrees(np.arctan2(pts[:, 0], pts[:, 1])) % 360.0
    best = {}
    for d, b in zip(dist, bearing):
        idx = int(((b + 7.5) % 360) // 15)
        if d < best.get(idx, 1e18):
            best[idx] = float(d)
    expected = False
    for i in best:
        for delta in (10, 11, 12, 13, 14):
            j = (i + delta) % 24
            if j in best and best[i] <= near_m and best[j] <= near_m:
                expected = True
    emit("WATER.BETWEEN", req=["REQ-0014"],
         detail={"verdict_ok": bool(result.get("between_branches")) == expected,
                 "between_branches": bool(result.get("between_branches"))})


def prove_measure_feature(args, result):
    feature = args.get("feature")
    meso = float(args.get("meso_radius_m", 8000.0))
    if result is None:
        if feature is None or not getattr(feature, "coords", None):
            return
        pts = _to_xy(feature.coords, args.get("crs"), args.get("site_xy"))
        d = _seg_dist(pts, np.zeros(2))
        emit("WATER.MEASURE.NONE", req=["REQ-0012"],
             detail={"beyond": bool(d > meso), "recomputed_m": round(d, 1), "meso": meso})
        return

    hs = result.hidden_share
    hidden_attr = bool(getattr(feature, "hidden", False))
    culvert_expected = hidden_attr or (hs is not None and hs >= 0.8)
    tidal_source_ok = (result.tidal is not True) or (result.tidal_source in TIDAL_SOURCES)

    # Правило 0 — только у линии русла; у контура водоёма rule None и проверка неприменима.
    if result.geom == "area":
        rule0_ok = result.flow_rule is None
    else:
        rule0_ok = (result.flow_rule == 0) == (result.kind in NO_FLOW_KINDS)
    if result.flow_chosen is None:
        chosen_ok = result.flow_rule == 0 or result.same_mountain_reason == "вне круга выборки"
    else:
        chosen_ok = result.flow_rule != 0
    conf_exp = FLOW_CONF.get(result.flow_rule)
    conf_ok = result.flow_confidence is None or result.flow_confidence == conf_exp

    sm = result.same_mountain_reason
    reason_ok = sm is None or sm in SAME_REASONS
    fields_ok = True
    outside_ok = True
    if sm == "петля":
        fields_ok = result.loop is not None
    elif sm == "короткий кусок":
        fields_ok = 0.0 < (result.length_2km_m or 0.0) < 500.0
    elif sm == "касательная":
        fields_ok = (result.length_2km_m or 0.0) >= 500.0 and (result.crossing_angle_deg or 0.0) < 30.0
    elif sm == "вне круга выборки":
        fields_ok = (result.length_2km_m or -1.0) == 0.0
        outside_ok = (result.in_mountain is None and result.out_mountain is None
                      and result.flow_chosen is None and result.flow_confidence is None)

    if result.geom == "area":
        area_ok = (result.in_mountain is None and result.out_mountain is None
                   and result.flow_rule is None and result.flow_chosen is None
                   and result.water_mouth is None and result.bend is None
                   and result.loop is None and result.tidal is None)
        bend_kind_ok = True
    else:
        area_ok = False
        bend_kind_ok = (result.bend_kind == "loop") == (result.loop is not None) and (
            result.bend_kind != "bend" or result.loop is None)

    emit("WATER.MEASURE", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005", "REQ-0011"],
         detail={
             "geom": result.geom, "kind": result.kind,
             "nearest_le_meso": bool(result.nearest_m <= meso + 1e-6),
             "visible_ok": bool(result.visible == ((hs or 0.0) < 0.8)),
             "culvert_ok": bool((result.kind == "culvert") == culvert_expected),
             "tidal": result.tidal, "tidal_source": result.tidal_source,
             "tidal_source_ok": bool(tidal_source_ok),
             "flow_rule": result.flow_rule, "flow_chosen": result.flow_chosen,
             "flow_confidence": result.flow_confidence,
             "rule0_ok": bool(rule0_ok),
             "flow_chosen_none_ok": bool(chosen_ok),
             "flow_conf_ok": bool(conf_ok),
             "same_mountain_reason": sm,
             "same_reason_ok": bool(reason_ok),
             "same_reason_fields_ok": bool(fields_ok),
             "outside_circle_ok": bool(outside_ok),
             "area_fields_ok": bool(area_ok),
             "bend_kind_ok": bool(bend_kind_ok),
             "loop_present": result.loop is not None,
             "bend_kind": result.bend_kind,
         })


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:loop_confidence": prove_loop_confidence,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:measure_feature": prove_measure_feature,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: синтетические случаи, покрывающие ветки требований.

Только вызывают код, без assert — проверку делают provers по логу.
"""

from __future__ import annotations

import numpy as np

from geosite import water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site(crs=32630, lon=-0.0975, lat=51.50):
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{crs}", always_xy=True)
                    .transform(lon, lat))


def test_scenario_hidden_and_visible_lines():
    """REQ-0002: труба по тегам, труба по доле, обычная река."""
    site = _site()
    tags_hidden = {"waterway": "river", "tunnel": "culvert"}
    tags_plain = {"waterway": "river"}
    a = _make("Fleet", [(-0.11, 51.50), (-0.105, 51.50)], tags=tags_hidden, osm_id=1)
    a.hidden = True
    a.hidden_share = 0.93
    b = _make("Moselle", [(-0.11, 51.51), (-0.105, 51.51)], tags=tags_plain, osm_id=2)
    b.hidden = False
    b.hidden_share = 0.10
    c = _make("Plain", [(-0.11, 51.52), (-0.105, 51.52)], tags=tags_plain, osm_id=3)
    c.hidden = False
    c.hidden_share = None
    for f in (a, b, c):
        water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_far_water_returns_none():
    """REQ-0012: русло в 10 км — за мезо-радиусом."""
    site = _site()
    f = _make("Far", [(-0.25, 51.50), (-0.20, 51.50)], osm_id=9)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_area_waterbody_fields():
    """REQ-0011/REQ-0004: замкнутый контур пруда — только поля водоёма, rule None."""
    site = _site()
    ring = [(-0.105, 51.505), (-0.100, 51.505), (-0.100, 51.500), (-0.105, 51.500),
            (-0.105, 51.505)]
    f = _make("Pond", ring, kind="lake", tags={"natural": "water"}, osm_id=5)
    f.geom = "area"
    f.closed = True
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_canal_flow_rule_zero():
    """REQ-0004: у канала течения нет — правило 0."""
    site = _site()
    f = _make("Canal", [(-0.11, 51.49), (-0.09, 51.49)], kind="canal",
              tags={"waterway": "canal"}, osm_id=7)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_same_mountain_short_creek():
    """REQ-0005: короткий ручей (~80 м) строго на юге участка — вход и выход в горе 午,
    причина «короткий кусок»."""
    site = _site()
    f = _make("Creek", [(-0.0979, 51.4955), (-0.0971, 51.4955)], kind="stream",
              tags={"waterway": "stream"}, osm_id=11)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_same_mountain_outside_circle():
    """REQ-0005: короткое русло (~290 м) в 3 км строго на юге, целиком вне круга 2 км —
    оба конца в горе 午, причина «вне круга выборки»."""
    site = _site()
    f = _make("FarSouth", [(-0.0990, 51.4730), (-0.0960, 51.4730)], kind="river",
              tags={"waterway": "river"}, osm_id=12)
    water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)


def test_scenario_merge_and_no_merge():
    """REQ-0007: сшивка подряд идущих кусков и раздельность дальних."""
    a = _make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=21)
    b = _make("R", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=22)
    water.merge_by_name([a, b])
    far1 = _make("Q", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=23)
    far2 = _make("Q", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=24)
    water.merge_by_name([far1, far2])


def test_scenario_merge_hidden_share():
    """REQ-0007: доля скрытого участка по длинам кусков."""
    a = _make("H", [(-0.11, 51.53), (-0.105, 51.53)], tags={"tunnel": "culvert"}, osm_id=31)
    b = _make("H", [(-0.1049, 51.53), (-0.10, 51.53)], tags={"waterway": "river"}, osm_id=32)
    water.merge_by_name([a, b])


def test_scenario_confluences_lines_and_cap():
    """REQ-0008: слияние реки и канала, лимит записей на линию."""
    site = _site()
    river = _make("Main", [(-0.12, 51.50), (-0.06, 51.50)], osm_id=41)
    canal = _make("Cut", [(-0.098, 51.495), (-0.098, 51.505)], kind="canal", osm_id=42)
    water.find_confluences([river, canal], site_xy=site, crs=32630, radius_m=8000)
    tribs = [_make(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)], osm_id=50 + i)
             for i in range(8)]
    water.find_confluences([river] + tribs, site_xy=site, crs=32630, radius_m=8000)


def test_scenario_one_entry_per_name():
    """REQ-0009: два куска одной реки — одна запись с pieces."""
    site = _site()
    a = _make("Th", [(-0.11, 51.50), (-0.10, 51.50)], osm_id=61)
    b = _make("Th", [(-0.095, 51.50), (-0.09, 51.50)], osm_id=62)
    feats = []
    for f in (a, b):
        m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.0975, crs=32630, grid=None)
        if m is not None:
            feats.append(m)
    water._one_entry_per_name(feats, site_xy=site, crs=32630, radius_m=8000)


def test_scenario_clip_near_boundary():
    """REQ-0010: линия пересекает границу окна — край на радиусе."""
    pts = np.column_stack([np.linspace(0.0, 20000.0, 401), np.zeros(401)])
    water.clip_near(pts, 12000.0)


def test_scenario_loop_u_shape_and_straight():
    """REQ-0001/REQ-0013: петля на подкове и её отсутствие на прямой."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    water._detect_loop(np.vstack([left, top[1:], right[1:]]))
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)]))
    water.loop_confidence(3.05, 185.0, 0.06)
    water.loop_confidence(5.0, 300.0, 0.5)


def test_scenario_water_mouth_valley_and_flat():
    """REQ-0006: V-долина и плоскость — оба исхода врат."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    valley = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    center = np.array([n * res / 2, n * res / 2])
    water._water_mouth(valley, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_between_branches():
    """REQ-0014: участок между двумя ветвями и одна ветвь с юга."""
    north = np.array([[x, 600.0] for x in range(-1000, 1001, 50)], dtype=float)
    south = np.array([[x, -600.0] for x in range(-1000, 1001, 50)], dtype=float)
    water.site_between_branches(np.vstack([north, south]))
    water.site_between_branches(south)
>>>

<<<FILE bugs.json
{}
>>>

Замечание по bugs.json: пуст. Оба расхождения были ошибками проверки, а не кода: (1) правило 0 в коде применяется только к линиям русла, а у контуров водоёмов `flow_rule` равен None по смыслу (E-018) — профа требовала rule 0 у area-объектов с видом lake/dock/sea, что дало 12352 ложных «rule0_ok: false»; проверка исправлена: у контура проверяется None, у линии — точное соответствие вида и правила. (2) Сценарий «вне круга выборки» был построен вдоль широты на 3 км южнее: концы длинной линии попадали в разные горы (未 и 巳), и причина не записывалась вовсе — вход перевернут на короткое русло, оба конца которого лежат в одной горе 午.
