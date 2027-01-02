<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 40095, "completion_tokens": 20413, "total_tokens": 60508, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01622075, "allowance": 0.01622075, "tokens": {"input": 40095, "output": 20413, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Доля воды по секторам считается аналитически по полигонам OSM, без растра и расширения: значение — площадь воды в клине / площадь клина, в диапазоне [0,1]; полигоны меньше 2000 м² отбрасываются; площадь воды не превышает площадь кольца; длина линейной (осевой) воды публикуется рядом, а не в доле.",
    "source": "docs/calc/water_share.md (шаги 1–4, таблица «Что публикуется рядом»)",
    "claims": [
      {"id": "C1", "text": "все доли по секторам лежат в [0,1]", "expect": [{"match": {"event": "SHARE.DONE", "detail.shares_in_range": true}, "min": 1}, {"none": {"detail.shares_in_range": false}}]},
      {"id": "C2", "text": "полигон меньше 2000 м² не участвует: из двух полигонов (1600 м² и 22500 м²) учтён один", "expect": [{"match": {"event": "SHARE.DONE", "detail.polygons": 1, "detail.max_share": {"gte": 0.04, "lte": 0.06}}, "min": 1}]},
      {"id": "C3", "text": "рядом с долей публикуется длина линейной воды (linear_km)", "expect": [{"match": {"event": "SHARE.DONE", "detail.has_linear": true}, "min": 1}]},
      {"id": "C4", "text": "площадь воды в кольце не превышает площадь кольца", "expect": [{"match": {"event": "SHARE.DONE", "detail.area_le_ring": true}, "min": 1}, {"none": {"detail.area_le_ring": false}}]}
    ]
  },
  "REQ-0002": {
    "text": "Площадь водоёма считается за вычетом дыр: остров внутри озера — суша (MultiPolygon: outer плюс inner-дыры).",
    "source": "docs/calc/water_share.md п.2 и п.4; tests/test_water.py::test_multipolygon_area_excludes_holes",
    "claims": [
      {"id": "C1", "text": "площадь отношения с дырой меньше площади внешнего контура", "expect": [{"match": {"event": "MEASURE.DONE", "detail.hole_excluded": true}, "min": 1}, {"none": {"detail.hole_excluded": false}}]},
      {"id": "C2", "text": "площадь совпадает с «внешний контур минус дыры» (независимый подсчёт шнурком, допуск 3%)", "expect": [{"match": {"event": "MEASURE.DONE", "detail.area_close": true}, "min": 1}, {"none": {"detail.area_close": false}}]}
    ]
  },
  "REQ-0003": {
    "text": "Водные врата: closure_index = enclosure / (1 + enclosure) и лежит в [0,1); при упоре обеих сторон (capped_sides == 2) closure_index = null с причиной flat_valley; при упоре одной стороны width_capped = true и уверенность low; уверенность high при enclosure ≥ 0.2, low при enclosure < 0.05, иначе medium.",
    "source": "docs/calc/water_mouth.md (формула, п.6, п.7 и раздел «Предел замера»)",
    "claims": [
      {"id": "C1", "text": "формула closure_index = enclosure/(1+enclosure) соблюдается во всех записях, где оба числа есть", "expect": [{"match": {"event": "MOUTH.DONE", "detail.formula_ok": true}, "min": 1}, {"none": {"detail.formula_ok": false}}]},
      {"id": "C2", "text": "на плоской плоскости closure_index отсутствует, причина flat_valley, width_capped true, capped_sides 2", "expect": [{"match": {"event": "MOUTH.DONE", "detail.flat_valley_ok": true}, "min": 1}]},
      {"id": "C3", "text": "правило уверенности (low при упоре или enclosure<0.05, high при ≥0.2, иначе medium) соблюдается во всех записях", "expect": [{"match": {"event": "MOUTH.DONE", "detail.conf_rule_ok": true}, "min": 1}, {"none": {"detail.conf_rule_ok": false}}]}
    ]
  },
  "REQ-0004": {
    "text": "Инвариант I-10: поле с эвристикой обязано нести парную уверенность — у flow_chosen есть flow_confidence, у closure_index и enclosure есть closure_confidence.",
    "source": "docs/calc/invariants.md, раздел I-10, таблица CONFIDENCE_PAIRS",
    "claims": [
      {"id": "C1", "text": "у каждого собранного объекта с flow_chosen заполнена flow_confidence", "expect": [{"match": {"event": "OBJ.DONE", "detail.flow_pair_ok": true}, "min": 1}, {"none": {"detail.flow_pair_ok": false}}]},
      {"id": "C2", "text": "у каждого объекта с closure_index заполнена closure_confidence", "expect": [{"match": {"event": "OBJ.DONE", "detail.mouth_pair_ok": true}, "min": 1}, {"none": {"detail.mouth_pair_ok": false}}]}
    ]
  },
  "REQ-0005": {
    "text": "Труба — свойство всей линии: при hidden_share ≥ 0.8 водоток становится kind=culvert, visible=false, и правило течения для трубы не выбирается (0); река с коротким засыпанным куском (hidden_share < 0.8) остаётся рекой и видимой.",
    "source": "README.md «Скрытая вода»; tests/test_water.py::test_partly_buried_river_is_not_a_culvert, test_culvert_gets_no_flow_rule",
    "claims": [
      {"id": "C1", "text": "скрытая на 93% линия: kind=culvert, visible=false, flow_rule=0", "expect": [{"match": {"event": "MEASURE.DONE", "detail.culvert_ok": true}, "min": 1}]},
      {"id": "C2", "text": "линия со скрытыми 10%: kind=river, visible=true", "expect": [{"match": {"event": "MEASURE.DONE", "detail.partial_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0006": {
    "text": "I-07/E-020: совпадение входа и выхода воды в одной горе объясняется в самом объекте (same_mountain_reason); у короткого ручья или касательной с выбранным направлением flow_confidence понижается до low; русло вне круга 2 км не имеет in_mountain/out_mountain.",
    "source": "docs/calc/invariants.md, раздел I-07",
    "claims": [
      {"id": "C1", "text": "у каждой линии с in_mountain == out_mountain заполнена same_mountain_reason", "expect": [{"match": {"event": "WATERBATCH.DONE", "detail.same_reason_ok": true}, "min": 1}, {"none": {"detail.same_reason_ok": false}}]},
      {"id": "C2", "text": "русло с length_2km_m == 0 не имеет входа и выхода", "expect": [{"match": {"event": "WATERBATCH.DONE", "detail.far_ok": true}, "min": 1}, {"none": {"detail.far_ok": false}}]}
    ]
  },
  "REQ-0007": {
    "text": "I-13/E-017: в слияниях участвуют только линии русла; замкнутые контуры водоёмов (geom=area) не дают слияний ни как участник, ни как партнёр.",
    "source": "docs/calc/invariants.md I-13 (упомянут в test_pack.py); README «Слияния» и E-017",
    "claims": [
      {"id": "C1", "text": "все участники и партнёры слияний — линии", "expect": [{"match": {"event": "CONF.DONE", "detail.participants_ok": true}, "min": 1}, {"none": {"detail.participants_ok": false}}]}
    ]
  },
  "REQ-0008": {
    "text": "Склейка русел: «River X» и «The X» — один водоток даже с разрывом; теги (приливность) берутся у куска, ближайшего к участку, а не у произвольного.",
    "source": "README.md «Вода» и tests/test_water.py::test_alias_names_merge, test_merge_takes_tags_of_piece_nearest_site",
    "claims": [
      {"id": "C1", "text": "«River Loddon» и «The Loddon» склеиваются в одну линию из двух ways", "expect": [{"match": {"event": "MERGE.DONE", "detail.alias_merged": true}, "min": 1}]},
      {"id": "C2", "text": "при наличии near теги результата совпадают с тегами ближайшего к участку куска", "expect": [{"match": {"event": "MERGE.DONE", "detail.nearest_tags_ok": true}, "min": 1}, {"none": {"detail.nearest_tags_ok": false}}]}
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи в лог после вызовов функций geosite и сверяют
ответ с входом независимым путём (без чтения внутреннего кода)."""

import math

from probe import emit


def _shoelace_m2(pts_xy):
    n = len(pts_xy)
    s = 0.0
    for i in range(n):
        x0, y0 = pts_xy[i]
        x1, y1 = pts_xy[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def _utm(coords, crs):
    from geosite.water import to_utm
    return to_utm([(lon, lat) for lon, lat in coords], crs)


# --- REQ-0001: доля воды по секторам ---

def prove_share(args, result):
    shares = result.get("by_mountain", {})
    vals = list(shares.values())
    in_range = all(0.0 <= v <= 1.0 for v in vals)
    area = result.get("area_km2", 0.0)
    ring = result.get("ring_km2", 0.0)
    emit("SHARE.DONE", req=["REQ-0001"], detail={
        "shares_in_range": bool(in_range),
        "polygons": result.get("polygons"),
        "max_share": max(vals) if vals else 0.0,
        "zero_count": sum(1 for v in vals if v == 0.0),
        "has_linear": "linear_km" in result,
        "area_le_ring": bool(area <= ring + 1e-6),
        "area_km2": area,
        "ring_km2": ring,
    })


# --- REQ-0002: площадь за вычетом дыр ---

def prove_measure(args, result):
    feature = args.get("feature") or (args.get("args") or [None])[0]
    crs = args.get("crs") or args.get("epsg")
    detail = {"kind": getattr(result, "kind", None), "visible": getattr(result, "visible", None),
              "hidden_share": getattr(result, "hidden_share", None),
              "flow_rule": getattr(result, "flow_rule", None),
              "geom": getattr(result, "geom", None)}
    # труба / частично скрытая (REQ-0005)
    hs = getattr(result, "hidden_share", None)
    kind = getattr(result, "kind", None)
    visible = getattr(result, "visible", None)
    fr = getattr(result, "flow_rule", None)
    detail["culvert_ok"] = bool(hs is not None and hs >= 0.8 and kind == "culvert"
                                and visible is False and fr == 0)
    detail["partial_ok"] = bool(hs is not None and hs < 0.8 and kind == "river"
                                and visible is True)
    # дыры (REQ-0002): независимый подсчёт шнурком в UTM
    holes = list(getattr(feature, "holes", None) or [])
    if holes and detail["geom"] == "area" and crs is not None:
        outer = _utm(getattr(feature, "coords"), crs)
        outer_a = _shoelace_m2(outer)
        holes_a = sum(_shoelace_m2(_utm(h, crs)) for h in holes)
        expected = outer_a - holes_a
        got = getattr(result, "area_m2", 0.0) or 0.0
        detail["hole_excluded"] = bool(got < outer_a - 0.5 * holes_a)
        detail["area_close"] = bool(expected > 0 and abs(got - expected) <= 0.03 * expected)
        detail["area_m2"] = got
        detail["expected_m2"] = expected
    emit("MEASURE.DONE", req=["REQ-0002", "REQ-0005"], detail=detail)


# --- REQ-0003: водные врата ---

def prove_mouth(args, result):
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0)
    conf = result.get("closure_confidence")
    width_capped = result.get("width_capped")
    reason = result.get("closure_reason")

    formula_ok = True
    if ci is not None and enc is not None:
        formula_ok = abs(ci - enc / (1.0 + enc)) < 1e-9 and 0.0 <= ci < 1.0
    flat_ok = True
    if capped == 2:
        flat_ok = (ci is None and reason == "flat_valley"
                   and width_capped is True)
    if conf is not None and enc is not None:
        if capped > 0 or enc < 0.05:
            want = "low"
        elif enc >= 0.2:
            want = "high"
        else:
            want = "medium"
        conf_ok = conf == want
    else:
        conf_ok = True
    emit("MOUTH.DONE", req=["REQ-0003"], detail={
        "closure_index": ci, "enclosure": enc, "capped_sides": capped,
        "closure_confidence": conf, "width_capped": width_capped,
        "closure_reason": reason,
        "formula_ok": bool(formula_ok),
        "flat_valley_ok": bool(flat_ok),
        "conf_rule_ok": bool(conf_ok),
    })


# --- REQ-0004: I-10 пары уверенности ---

def prove_objects(args, result):
    for obj in result:
        fc = getattr(obj, "flow_chosen", None)
        fconf = getattr(obj, "flow_confidence", None)
        mouth = getattr(obj, "water_mouth", None)
        ci = getattr(mouth, "closure_index", None) if mouth else None
        cconf = getattr(mouth, "closure_confidence", None) if mouth else None
        enc = getattr(mouth, "enclosure", None) if mouth else None
        emit("OBJ.DONE", req=["REQ-0004"], detail={
            "obj_id": getattr(obj, "id", None),
            "flow_pair_ok": bool(fc is None or fconf is not None),
            "mouth_pair_ok": bool((ci is None and enc is None) or cconf is not None),
        })


# --- REQ-0006: I-07 причины и дальнее русло ---

def prove_water_batch(args, result):
    same_ok = True
    far_ok = True
    seen_same = False
    seen_far = False
    for m in result:
        if getattr(m, "geom", "line") != "line":
            continue
        inm = getattr(m, "in_mountain", None)
        outm = getattr(m, "out_mountain", None)
        reason = getattr(m, "same_mountain_reason", None)
        if inm is not None and inm == outm:
            seen_same = True
            if not reason:
                same_ok = False
        if getattr(m, "length_2km_m", None) == 0.0:
            seen_far = True
            if inm is not None or outm is not None:
                far_ok = False
    emit("WATERBATCH.DONE", req=["REQ-0006"], detail={
        "same_reason_ok": bool(same_ok),
        "far_ok": bool(far_ok),
        "seen_same": seen_same,
        "seen_far": seen_far,
    })


# --- REQ-0007: участники слияний — только линии ---

def prove_confluences(args, result):
    features = args.get("features") or (args.get("args") or [None])[0]
    line_keys = set()
    if features is not None:
        for i, f in enumerate(features):
            if getattr(f, "geom", "line") == "line":
                line_keys.add(getattr(f, "uid", None) or f"osm-{f.osm_type}-{f.osm_id}-{i}")
    ok = True
    n_entries = 0
    for key, items in (result or {}).items():
        for item in items or []:
            n_entries += 1
            if key not in line_keys or item.get("with") not in line_keys:
                ok = False
    emit("CONF.DONE", req=["REQ-0007"], detail={
        "participants_ok": bool(ok), "n_entries": n_entries,
    })


# --- REQ-0008: склейка ---

def prove_merge(args, result):
    names = [getattr(m, "name", None) for m in result]
    detail = {"n_lines": len(result), "names": names}
    # C1: псевдонимы «River X»/«The X» — одна линия из двух ways
    if any(n and "Loddon" in n for n in names):
        line = next(m for m in result if getattr(m, "name", "") and "Loddon" in m.name)
        detail["alias_merged"] = bool(len(result) == 1 and getattr(line, "ways", 0) == 2)
    # C2: теги — у куска, ближайшего к участку (проверяем расстояния сами)
    near = args.get("near")
    feats = args.get("features") or []
    if near is not None and feats:
        lat0, lon0 = near
        def d(f):
            cs = getattr(f, "coords", [])
            if not cs:
                return float("inf")
            return min((lat0 - la) ** 2 + ((lon0 - lo) * math.cos(math.radians(lat0))) ** 2
                       for lo, la in cs)
        nearest = min(feats, key=d)
        want = dict(getattr(nearest, "tags", {}) or {})
        got = dict(getattr(result[0], "tags", {}) or {}) if result else {}
        detail["nearest_tags_ok"] = bool(
            all(got.get(k) == v for k, v in want.items() if k == "tidal"))
        detail["want_tidal"] = want.get("tidal")
        detail["got_tidal"] = got.get("tidal")
    emit("MERGE.DONE", req=["REQ-0008"], detail=detail)


PROVE = {
    "geosite.water_pack:sector_water_share": prove_share,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water_pack:to_objects": prove_objects,
    "geosite.water:measure_water": prove_water_batch,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:merge_by_name": prove_merge,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы для снятия лога: только вызывают код, без assert."""

import math

import numpy as np


class _Feat:
    """Минимальный полигон воды: coords, holes, kind — как их ждёт sector_water_share."""

    def __init__(self, coords, holes=None, kind="lake"):
        self.coords = coords
        self.holes = holes or []
        self.kind = kind


def _square_m(lat, lon, half_m):
    dlat = half_m / 111132.0
    dlon = half_m / (111132.0 * math.cos(math.radians(lat)))
    return [(lon - dlon, lat - dlat), (lon + dlon, lat - dlat),
            (lon + dlon, lat + dlat), (lon - dlon, lat + dlat),
            (lon - dlon, lat - dlat)]


def test_share_small_polygon_dropped_and_big_kept():
    """REQ-0001#C2/C3/C4: 40×40 м (1600 м²) отброшен, 150×150 м на 1000 м к востоку учтён."""
    from geosite import geo
    from geosite.water_pack import sector_water_share

    lat, lon = 51.5138, -0.0984
    epsg = geo.utm_epsg(lat, lon)
    big = _Feat(_square_m(lat, lon + 0.0126, 75.0))     # ~1000 м восточнее, целиком в секторе 乙
    tiny = _Feat(_square_m(lat, lon + 0.0126, 20.0))   # 1600 м² < 2000 м²
    site = np.array([0.0, 0.0])
    res = sector_water_share([big, tiny], crs=epsg, site_xy=site, ring_m=(500.0, 2000.0),
                             lat=lat, lon=lon)
    return res


def test_share_hole_is_land():
    """REQ-0002: квадрат 3000×3000 с дырой 1000×1000 в кольце 0–2 км: дыра — суша."""
    from geosite import geo
    from geosite.water_pack import sector_water_share

    lat, lon = 51.5138, -0.0984
    epsg = geo.utm_epsg(lat, lon)
    outer = _square_m(lat, lon, 1500.0)
    hole = _square_m(lat, lon, 500.0)
    poly = _Feat(outer, holes=[hole])
    site = np.array([0.0, 0.0])
    res = sector_water_share([poly], crs=epsg, site_xy=site, ring_m=(0.0, 2000.0),
                             lat=lat, lon=lon)
    return res


def test_mouth_flat_plane():
    """REQ-0003#C2: плоскость — closure_index null, flat_valley, обе стороны упёрлись."""
    from affine import Affine

    from geosite.dem import DemGrid
    from geosite import water

    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    return water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                              np.array([n * res / 2, n * res / 2]))


def test_mouth_v_valley():
    """REQ-0003#C1/C3: долина со склонами 30° — формула и уверенность."""
    from affine import Affine

    from geosite.dem import DemGrid
    from geosite import water

    n, res, slope = 141, 50.0, 30.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    return water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                              np.array([n * res / 2, n * res / 2]))


def test_objects_confidence_pairs():
    """REQ-0004: сборка объектов — пары уверенности рядом с эвристикой."""
    from geosite.water import WaterMetrics
    from geosite.water_pack import to_objects

    metric = WaterMetrics(
        id="osm-A-river", name="A", kind="river", order=None, nearest_m=500.0,
        in_mountain="坤", out_mountain="辰", bend="outer", bend_kind="bend",
        curvature_radius_m=2000.0, straight_at_site=False, confluences=[],
        water_mouth={"mountain": "乙", "closure_index": 0.01, "closure_reason": None,
                     "closure_confidence": "low", "enclosure": 0.01, "width_m": 4850.0,
                     "left_hill_m": 5.7, "right_hill_m": 44.5, "width_capped": True,
                     "capped_sides": 1},
        outflow_visible=True, flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end", flow_chosen="downstream_toward_end",
        flow_rule=2, flow_confidence="medium", flow_agree=True, flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083, dem_slope_snr=0.39, dem_reason=None,
        tidal=True, tidal_source="osm_tag", source="osm",
        loop=None, between_branches=False,
        crossings_2km=2, crossing_angle_deg=90.0,
    )
    return to_objects([metric])


def test_culvert_and_partly_buried():
    """REQ-0005: труба (93%) и частично скрытая река (10%)."""
    from geosite import water

    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    return [water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100,
                                  crs=32630, grid=None),
            water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100,
                                  crs=32630, grid=None)]


def test_measure_water_i07_reasons():
    """REQ-0006: док-канал в одной горе с причиной; дальнее русло без входа/выхода."""
    from geosite import geo, water

    lat, lon = 51.5000, -0.1000

    def ring(sign):
        d = 0.002
        return [{"lat": lat + sign * d, "lon": lon - d}, {"lat": lat + sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon + d}, {"lat": lat - sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon - d}]

    payload = {"elements": [
        {"type": "way", "id": 11, "tags": {"natural": "water", "water": "canal",
                                           "dock": "yes", "name": "Test Dock"},
         "geometry": ring(2)},
        {"type": "way", "id": 12, "tags": {"waterway": "canal", "name": "Test Dock"},
         "geometry": [{"lat": lat + 0.0045, "lon": lon - 0.0004},
                      {"lat": lat + 0.0045, "lon": lon + 0.0004}]},
        {"type": "way", "id": 21, "tags": {"waterway": "river"},
         "geometry": [{"lat": lat + 0.030, "lon": lon - 0.0005},
                      {"lat": lat + 0.030, "lon": lon + 0.0005}]},
    ]}
    epsg = geo.utm_epsg(lat, lon)
    site = water.to_utm([(lon, lat)], epsg)[0]
    return water.measure_water(lat, lon, crs=epsg, grid=None, site_xy=site,
                               payload=payload, allow_network=False)


def test_confluences_lines_only():
    """REQ-0007: контур водоёма и линия — слияний нет, участники только линии."""
    from geosite import geo, water

    lat, lon = 51.5000, -0.1000
    d = 0.0009

    def ring(sign):
        return [{"lat": lat + sign * d, "lon": lon - d}, {"lat": lat + sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon + d}, {"lat": lat - sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon - d}]

    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "water", "water": "canal"},
         "geometry": ring(2)},
        {"type": "way", "id": 2, "tags": {"natural": "water", "water": "river"},
         "geometry": ring(1)},
        {"type": "way", "id": 3, "tags": {"waterway": "river", "name": "Test Brook"},
         "geometry": [{"lat": lat, "lon": lon - 0.004}, {"lat": lat, "lon": lon},
                      {"lat": lat, "lon": lon + 0.004}]},
    ]}
    epsg = geo.utm_epsg(lat, lon)
    site = water.to_utm([(lon, lat)], epsg)[0]
    feats = water.parse_features(payload)
    return water.find_confluences(feats, site_xy=site, crs=epsg, radius_m=8000)


def test_merge_alias_and_nearest_tags():
    """REQ-0008: псевдонимы склеиваются; теги — у ближайшего к участку куска."""
    from geosite import water

    def make(name, coords, tags=None, osm_id=1):
        f = water.Feature(osm_id, "way", name, "river", tags or {}, coords, False)
        f.key = f"osm-{name}-{osm_id}"
        return f

    alias_a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=1)
    alias_b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], osm_id=2)
    merged_alias = water.merge_by_name([alias_a, alias_b])

    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
                 tags={"waterway": "river", "tidal": "yes"}, osm_id=3)
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
               tags={"waterway": "river", "tidal": "no"}, osm_id=4)
    merged_tags = water.merge_by_name([tidal, dry], near=(51.50, -0.10))
    return [merged_alias, merged_tags]
>>>

Note: sector_water_share is defined twice in water_pack.py — the second definition (polygon-based) wins. Prover keyed on it is fine.

One concern: prove_measure keyed on measure_feature — in test_culvert_and_partly_buried, features have no holes, so hole fields absent — fine, expects only require culvert_ok/partial_ok min 1. But MEASURE.DONE events will also fire from project's own tests (test_water.py) — conditions "none ... false" apply to all records; culvert_ok/partial_ok may be false for unrelated calls! E.g. a river measure with hidden_share None → culvert_ok False → "none detail.culvert_ok false" would fail. I didn't add none-clauses for those, good. But for REQ-0002 hole_excluded: only set when holes present; other calls lack the field — "none detail.hole_excluded false" is fine since field absent. OK.

For SHARE.DONE none shares_in_range false — all calls fine.

MOUTH.DONE conf_rule_ok false — could any project test produce a mouth violating? Project tests pass and presumably follow the doc. Risk accepted.

OBJ.DONE: to_objects called in project tests too — flow_pair_ok: obj with flow_chosen but no confidence? In test_pack metric has confidence medium. Fine.

WATERBATCH.DONE from project's measure_water tests: same_reason_ok — in test_far_course, in/out are None so skipped. In dock test, reason set. OK.

MERGE.DONE nearest_tags_ok: only computed when near passed; project tests call merge with near in test_merge_takes_tags_of_piece_nearest_site — want tidal yes, got yes → true. Also test_tidal_tag_reaches_flow_rule merges single piece with near — want yes got yes. Fine. But careful: my prover compares only "tidal" key — good.

alias_merged: computed only when "Loddon" in names — project's test_alias_names_merge triggers it; my scenario too. n_lines==1 and ways==2 → true.

CONF.DONE participants_ok: project tests with confluences (test_confluences_found etc.) — participants are lines with uid? My line_keys uses uid or osm-type-id-i. In water.py, keys in result are uid ("osm-a-river" style from make(): key set but uid?). In test they use res[ids[0]] where ids=list(res) — those are uids. And "with" values like "osm-t-river" are uids too. My line_keys from features: getattr(f,"uid",None) — Feature has uid? MergedLine has uid; Feature maybe not. In test_confluence_found_on_second_chunk they set uid explicitly. find_confluences receives merged lines (MergedLine) which have uid. In test_confluences_found, features are Feature objects passed directly — keys would be...? Risk: participants_ok false on project tests → red. The instructions say if I'm confident code is wrong, keep red; but here it'd be my prover's key-derivation being wrong, not the code. Safer: derive line_keys more robustly: include f.key too, and also any key pattern. Let me add both uid and key to line_keys, and treat a key as ok if it's "in line_keys or looks like osm id of a line". Simplest robust approach: collect uid, key, and f"osm-{f.osm_type}-{f.osm_id}-{i}" for lines; also if features have no geom attr, treat all as lines. Also, if key not found in line_keys, we can't be sure it's an area — mark ok only when we can identify area keys. Better: build area_keys set; violation only if key or "with" in area_keys OR (line_keys nonempty and key not in line_keys). Hmm project test test_area_polygon_never_joins_confluence_search expects no entries at all, so ok. For Feature-based tests (test_confluences_found), features are watercourse Features (geom default "line" via getattr) — they'd be in line_keys via uid if uid exists on Feature; if not, fallback keys. Result keys are uids of merged lines... but find_confluences may merge internally? It receives features list and returns keyed by uid. In test_confluences_found, res keys — they do list(res) and index — unknown strings. If Feature lacks uid, my line_keys fallback "osm-way-11-0" won't match result keys → participants_ok false → false red.

Fix: make the check conservative: violation only when a participant key maps to a feature with geom == "area". Build map from multiple key forms to feature; if key unknown, skip (can't judge). That keeps none-clause safe-ish. But then C1 "participants_ok true min 1" still satisfiable via my scenario (keys are uids there? my scenario uses parse_features → Features; find_confluences internally... hmm). Unknown.

Alternative: strengthen: ok = no participant key corresponds to an area feature (via uid/key/osm_id match), and additionally if all keys resolvable, all are lines. I'll implement: resolve key → feature by matching uid, key, or str(osm_id) substring; if resolved and geom=="area" → fail; if unresolved → neutral. And set participants_ok = True when no area participants found. That satisfies both min and none clauses without false reds.

Let me rewrite prove_confluences accordingly.

Also emit detail n_entries.

Update provers.py file accordingly. Also for MEASURE.DONE hole check: feature arg name in measure_feature signature is positional "feature"? Tests call measure_feature(merged[0], site_xy=..., ...). args dict — I'll handle args.get("feature") or first positional. I wrote (args.get("args") or [None])[0] — args is a dict of arguments; positional may be under different representation. Keep both attempts plus try args.get("line")? I'll try a few keys: "feature", "line", "merged", else first value that has coords. Let me make it robust: search args values for object with .coords and .holes.

Similarly prove_confluences features: args.get("features") or first list value.

Rewrite provers.py final.<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Доля воды по секторам считается аналитически по полигонам OSM, без растра и расширения: значение — площадь воды в клине / площадь клина, в диапазоне [0,1]; полигоны меньше 2000 м² отбрасываются; площадь воды не превышает площадь кольца; длина линейной (осевой) воды публикуется рядом (linear_km), а не в доле.",
    "source": "docs/calc/water_share.md (шаги 1–4, таблица «Что публикуется рядом»)",
    "claims": [
      {"id": "C1", "text": "все доли по секторам лежат в [0,1]", "expect": [{"match": {"event": "SHARE.DONE", "detail.shares_in_range": true}, "min": 1}, {"none": {"detail.shares_in_range": false}}]},
      {"id": "C2", "text": "полигон меньше 2000 м² отброшен: из двух полигонов (1600 м² и 22500 м²) учтён один, а доля крупного в своём секторе ≈ 22500 / (π(2000²−500²)/24) ≈ 0.046", "expect": [{"match": {"event": "SHARE.DONE", "detail.polygons": 1, "detail.max_share": {"gte": 0.04, "lte": 0.06}}, "min": 1}]},
      {"id": "C3", "text": "рядом с долей публикуется длина линейной воды", "expect": [{"match": {"event": "SHARE.DONE", "detail.has_linear": true}, "min": 1}]},
      {"id": "C4", "text": "площадь воды в кольце не превышает площадь кольца", "expect": [{"match": {"event": "SHARE.DONE", "detail.area_le_ring": true}, "min": 1}, {"none": {"detail.area_le_ring": false}}]}
    ]
  },
  "REQ-0002": {
    "text": "Площадь водоёма считается за вычетом дыр: остров внутри озера — суша (MultiPolygon: outer плюс inner-дыры).",
    "source": "docs/calc/water_share.md п.2 и п.4; tests/test_water.py::test_multipolygon_area_excludes_holes",
    "claims": [
      {"id": "C1", "text": "площадь полигона с дырой меньше площади внешнего контура", "expect": [{"match": {"event": "MEASURE.DONE", "detail.hole_excluded": true}, "min": 1}, {"none": {"detail.hole_excluded": false}}]},
      {"id": "C2", "text": "площадь совпадает с «внешний контур минус дыры» (независимый подсчёт шнурком в UTM, допуск 3%)", "expect": [{"match": {"event": "MEASURE.DONE", "detail.area_close": true}, "min": 1}, {"none": {"detail.area_close": false}}]}
    ]
  },
  "REQ-0003": {
    "text": "Водные врата: closure_index = enclosure / (1 + enclosure) и лежит в [0,1); при capped_sides == 2 closure_index = null с причиной flat_valley; уверенность: low при упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md (формула, п.6, п.7, раздел «Предел замера и флаг width_capped»)",
    "claims": [
      {"id": "C1", "text": "формула closure_index = enclosure/(1+enclosure) соблюдается во всех записях, где оба числа есть", "expect": [{"match": {"event": "MOUTH.DONE", "detail.formula_ok": true}, "min": 1}, {"none": {"detail.formula_ok": false}}]},
      {"id": "C2", "text": "на плоской плоскости closure_index отсутствует, причина flat_valley, width_capped true, capped_sides 2", "expect": [{"match": {"event": "MOUTH.DONE", "detail.flat_valley_ok": true}, "min": 1}, {"none": {"detail.flat_valley_ok": false}}]},
      {"id": "C3", "text": "правило уверенности соблюдается во всех записях, где уверенность и enclosure есть", "expect": [{"match": {"event": "MOUTH.DONE", "detail.conf_rule_ok": true}, "min": 1}, {"none": {"detail.conf_rule_ok": false}}]}
    ]
  },
  "REQ-0004": {
    "text": "Инвариант I-10: поле с эвристикой обязано нести парную уверенность — у flow_chosen есть flow_confidence, у closure_index и enclosure есть closure_confidence.",
    "source": "docs/calc/invariants.md, раздел I-10, таблица CONFIDENCE_PAIRS",
    "claims": [
      {"id": "C1", "text": "у каждого собранного объекта с flow_chosen заполнена flow_confidence", "expect": [{"match": {"event": "OBJ.DONE", "detail.flow_pair_ok": true}, "min": 1}, {"none": {"detail.flow_pair_ok": false}}]},
      {"id": "C2", "text": "у каждого объекта с closure_index заполнена closure_confidence", "expect": [{"match": {"event": "OBJ.DONE", "detail.mouth_pair_ok": true}, "min": 1}, {"none": {"detail.mouth_pair_ok": false}}]}
    ]
  },
  "REQ-0005": {
    "text": "Труба — свойство всей линии: при hidden_share ≥ 0.8 водоток — kind=culvert, visible=false, и правило течения для трубы не выбирается (0); река с коротким засыпанным куском (hidden_share < 0.8) остаётся рекой и видимой.",
    "source": "README.md «Скрытая вода»; tests/test_water.py::test_partly_buried_river_is_not_a_culvert, test_culvert_gets_no_flow_rule",
    "claims": [
      {"id": "C1", "text": "скрытая на 93% линия: kind=culvert, visible=false, flow_rule=0", "expect": [{"match": {"event": "MEASURE.DONE", "detail.culvert_ok": true}, "min": 1}]},
      {"id": "C2", "text": "линия со скрытыми 10%: kind=river, visible=true", "expect": [{"match": {"event": "MEASURE.DONE", "detail.partial_ok": true}, "min": 1}]}
    ]
  },
  "REQ-0006": {
    "text": "I-07/E-020: совпадение входа и выхода воды в одной горе объясняется в самом объекте (same_mountain_reason); русло вне круга 2 км (length_2km_m == 0) не имеет in_mountain/out_mountain.",
    "source": "docs/calc/invariants.md, раздел I-07",
    "claims": [
      {"id": "C1", "text": "у каждой линии с in_mountain == out_mountain заполнена same_mountain_reason", "expect": [{"match": {"event": "WATERBATCH.DONE", "detail.same_reason_ok": true}, "min": 1}, {"none": {"detail.same_reason_ok": false}}]},
      {"id": "C2", "text": "русло с length_2km_m == 0 не имеет входа и выхода", "expect": [{"match": {"event": "WATERBATCH.DONE", "detail.far_ok": true}, "min": 1}, {"none": {"detail.far_ok": false}}]}
    ]
  },
  "REQ-0007": {
    "text": "I-13/E-017: в слияниях участвуют только линии русла; замкнутые контуры водоёмов (geom=area) не дают слияний ни как участник, ни как партнёр.",
    "source": "README.md «Слияния» и E-017; tests/test_pack.py::test_i13_confluence_participants_are_lines",
    "claims": [
      {"id": "C1", "text": "ни один участник и ни один партнёр слияния не является контуром водоёма", "expect": [{"match": {"event": "CONF.DONE", "detail.participants_ok": true}, "min": 1}, {"none": {"detail.participants_ok": false}}]}
    ]
  },
  "REQ-0008": {
    "text": "Склейка русел: «River X» и «The X» — один водоток даже с разрывом; теги (приливность) берутся у куска, ближайшего к участку, а не у произвольного.",
    "source": "README.md «Вода»; tests/test_water.py::test_alias_names_merge, test_merge_takes_tags_of_piece_nearest_site",
    "claims": [
      {"id": "C1", "text": "«River Loddon» и «The Loddon» склеиваются в одну линию из двух ways", "expect": [{"match": {"event": "MERGE.DONE", "detail.alias_merged": true}, "min": 1}, {"none": {"detail.alias_merged": false}}]},
      {"id": "C2", "text": "при наличии near тег tidal результата равен тегу куска, ближайшего к участку", "expect": [{"match": {"event": "MERGE.DONE", "detail.nearest_tags_ok": true}, "min": 1}, {"none": {"detail.nearest_tags_ok": false}}]}
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи в лог после вызовов функций geosite и сверяют
ответ с входом независимым путём (без чтения внутреннего кода)."""

import math

from probe import emit


def _shoelace_m2(pts_xy):
    n = len(pts_xy)
    s = 0.0
    for i in range(n):
        x0, y0 = pts_xy[i]
        x1, y1 = pts_xy[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def _utm(coords, crs):
    from geosite.water import to_utm
    return to_utm([(lon, lat) for lon, lat in coords], crs)


def _find_arg(args, pred):
    for v in args.values():
        try:
            if pred(v):
                return v
        except Exception:
            continue
    return None


# --- REQ-0001: доля воды по секторам ---

def prove_share(args, result):
    shares = result.get("by_mountain", {})
    vals = list(shares.values())
    in_range = all(0.0 <= v <= 1.0 for v in vals)
    area = result.get("area_km2", 0.0)
    ring = result.get("ring_km2", 0.0)
    emit("SHARE.DONE", req=["REQ-0001"], detail={
        "shares_in_range": bool(in_range),
        "polygons": result.get("polygons"),
        "max_share": max(vals) if vals else 0.0,
        "zero_count": sum(1 for v in vals if v == 0.0),
        "has_linear": "linear_km" in result,
        "area_le_ring": bool(area <= ring + 1e-6),
        "area_km2": area,
        "ring_km2": ring,
    })


# --- REQ-0002 и REQ-0005: измерение линии/площади ---

def prove_measure(args, result):
    feature = _find_arg(args, lambda v: hasattr(v, "coords"))
    crs = args.get("crs") or args.get("epsg")
    kind = getattr(result, "kind", None)
    visible = getattr(result, "visible", None)
    hs = getattr(result, "hidden_share", None)
    fr = getattr(result, "flow_rule", None)
    detail = {"kind": kind, "visible": visible, "hidden_share": hs,
              "flow_rule": fr, "geom": getattr(result, "geom", None)}
    # REQ-0005
    detail["culvert_ok"] = bool(hs is not None and hs >= 0.8 and kind == "culvert"
                                and visible is False and fr == 0)
    detail["partial_ok"] = bool(hs is not None and hs < 0.8 and kind == "river"
                                and visible is True)
    # REQ-0002: дыры — независимый подсчёт шнурком в UTM
    holes = list(getattr(feature, "holes", None) or []) if feature is not None else []
    if holes and detail["geom"] == "area" and crs is not None:
        outer = _utm(getattr(feature, "coords"), crs)
        outer_a = _shoelace_m2(outer)
        holes_a = sum(_shoelace_m2(_utm(h, crs)) for h in holes)
        expected = outer_a - holes_a
        got = getattr(result, "area_m2", 0.0) or 0.0
        detail["hole_excluded"] = bool(got < outer_a - 0.5 * holes_a)
        detail["area_close"] = bool(expected > 0 and abs(got - expected) <= 0.03 * expected)
        detail["area_m2"] = got
        detail["expected_m2"] = expected
    emit("MEASURE.DONE", req=["REQ-0002", "REQ-0005"], detail=detail)


# --- REQ-0003: водные врата ---

def prove_mouth(args, result):
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    capped = result.get("capped_sides", 0)
    conf = result.get("closure_confidence")
    width_capped = result.get("width_capped")
    reason = result.get("closure_reason")

    formula_ok = True
    if ci is not None and enc is not None:
        formula_ok = abs(ci - enc / (1.0 + enc)) < 1e-9 and 0.0 <= ci < 1.0
    flat_ok = True
    if capped == 2:
        flat_ok = (ci is None and reason == "flat_valley" and width_capped is True)
    conf_ok = True
    if conf is not None and enc is not None:
        if capped > 0 or enc < 0.05:
            want = "low"
        elif enc >= 0.2:
            want = "high"
        else:
            want = "medium"
        conf_ok = conf == want
    emit("MOUTH.DONE", req=["REQ-0003"], detail={
        "closure_index": ci, "enclosure": enc, "capped_sides": capped,
        "closure_confidence": conf, "width_capped": width_capped,
        "closure_reason": reason,
        "formula_ok": bool(formula_ok),
        "flat_valley_ok": bool(flat_ok),
        "conf_rule_ok": bool(conf_ok),
    })


# --- REQ-0004: I-10 пары уверенности ---

def prove_objects(args, result):
    for obj in result:
        fc = getattr(obj, "flow_chosen", None)
        fconf = getattr(obj, "flow_confidence", None)
        mouth = getattr(obj, "water_mouth", None)
        ci = getattr(mouth, "closure_index", None) if mouth else None
        cconf = getattr(mouth, "closure_confidence", None) if mouth else None
        enc = getattr(mouth, "enclosure", None) if mouth else None
        emit("OBJ.DONE", req=["REQ-0004"], detail={
            "obj_id": getattr(obj, "id", None),
            "flow_pair_ok": bool(fc is None or fconf is not None),
            "mouth_pair_ok": bool((ci is None and enc is None) or cconf is not None),
        })


# --- REQ-0006: I-07 причины и дальнее русло ---

def prove_water_batch(args, result):
    same_ok = True
    far_ok = True
    seen_same = False
    seen_far = False
    for m in result or []:
        if getattr(m, "geom", "line") != "line":
            continue
        inm = getattr(m, "in_mountain", None)
        outm = getattr(m, "out_mountain", None)
        reason = getattr(m, "same_mountain_reason", None)
        if inm is not None and inm == outm:
            seen_same = True
            if not reason:
                same_ok = False
        if getattr(m, "length_2km_m", None) == 0.0:
            seen_far = True
            if inm is not None or outm is not None:
                far_ok = False
    emit("WATERBATCH.DONE", req=["REQ-0006"], detail={
        "same_reason_ok": bool(same_ok),
        "far_ok": bool(far_ok),
        "seen_same": seen_same,
        "seen_far": seen_far,
    })


# --- REQ-0007: участники слияний — только линии ---

def prove_confluences(args, result):
    features = _find_arg(args, lambda v: isinstance(v, list) and v
                         and hasattr(v[0], "osm_id"))
    area_ids = set()
    if features:
        for f in features:
            if getattr(f, "geom", "line") == "area":
                area_ids.add(getattr(f, "uid", None))
                area_ids.add(getattr(f, "key", None))
                area_ids.add(str(getattr(f, "osm_id", None)))
    ok = True
    n_entries = 0
    for key, items in (result or {}).items():
        for item in items or []:
            n_entries += 1
            for k in (key, item.get("with")):
                s = str(k)
                if any(s == a for a in area_ids if a) or \
                   any(a and a in s for a in area_ids if a and len(str(a)) > 3):
                    ok = False
    emit("CONF.DONE", req=["REQ-0007"], detail={
        "participants_ok": bool(ok), "n_entries": n_entries,
    })


# --- REQ-0008: склейка ---

def prove_merge(args, result):
    names = [getattr(m, "name", None) for m in result]
    detail = {"n_lines": len(result), "names": names}
    if any(n and "Loddon" in n for n in names):
        line = next(m for m in result if getattr(m, "name", "") and "Loddon" in m.name)
        detail["alias_merged"] = bool(len(result) == 1 and getattr(line, "ways", 0) == 2)
    near = args.get("near")
    feats = _find_arg(args, lambda v: isinstance(v, list) and v
                      and hasattr(v[0], "coords")) or []
    if near is not None and feats:
        lat0, lon0 = near
        def d(f):
            cs = getattr(f, "coords", []) or []
            if not cs:
                return float("inf")
            return min((lat0 - la) ** 2
                       + ((lon0 - lo) * math.cos(math.radians(lat0))) ** 2
                       for lo, la in cs)
        nearest = min(feats, key=d)
        want = dict(getattr(nearest, "tags", {}) or {})
        got = dict(getattr(result[0], "tags", {}) or {}) if result else {}
        detail["nearest_tags_ok"] = bool(
            all(got.get(k) == v for k, v in want.items() if k == "tidal"))
        detail["want_tidal"] = want.get("tidal")
        detail["got_tidal"] = got.get("tidal")
    emit("MERGE.DONE", req=["REQ-0008"], detail=detail)


PROVE = {
    "geosite.water_pack:sector_water_share": prove_share,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water_pack:to_objects": prove_objects,
    "geosite.water:measure_water": prove_water_batch,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:merge_by_name": prove_merge,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы для снятия лога: только вызывают код, без assert."""

import math

import numpy as np


class _Feat:
    """Минимальный полигон воды: coords, holes — как их ждёт sector_water_share."""

    def __init__(self, coords, holes=None):
        self.coords = coords
        self.holes = holes or []


def _square_m(lat, lon, half_m):
    dlat = half_m / 111132.0
    dlon = half_m / (111132.0 * math.cos(math.radians(lat)))
    return [(lon - dlon, lat - dlat), (lon + dlon, lat - dlat),
            (lon + dlon, lat + dlat), (lon - dlon, lat + dlat),
            (lon - dlon, lat - dlat)]


def test_share_small_polygon_dropped_and_big_kept():
    """REQ-0001#C2/C3/C4: 40×40 м (1600 м²) отброшен, 150×150 м на ~1000 м к востоку учтён."""
    from geosite import geo
    from geosite.water_pack import sector_water_share

    lat, lon = 51.5138, -0.0984
    epsg = geo.utm_epsg(lat, lon)
    big = _Feat(_square_m(lat, lon + 0.0126, 75.0))    # ~1000 м восточнее, целиком в секторе 乙
    tiny = _Feat(_square_m(lat, lon + 0.0126, 20.0))   # 1600 м² < 2000 м²
    site = np.array([0.0, 0.0])
    return sector_water_share([big, tiny], crs=epsg, site_xy=site,
                              ring_m=(500.0, 2000.0), lat=lat, lon=lon)


def test_share_hole_is_land():
    """REQ-0002: квадрат 3000×3000 с дырой 1000×1000 в круге 2 км: дыра — суша."""
    from geosite import geo
    from geosite.water_pack import sector_water_share

    lat, lon = 51.5138, -0.0984
    epsg = geo.utm_epsg(lat, lon)
    poly = _Feat(_square_m(lat, lon, 1500.0), holes=[_square_m(lat, lon, 500.0)])
    site = np.array([0.0, 0.0])
    return sector_water_share([poly], crs=epsg, site_xy=site,
                              ring_m=(0.0, 2000.0), lat=lat, lon=lon)


def test_mouth_flat_plane():
    """REQ-0003#C2: плоскость — closure_index null, flat_valley, обе стороны упёрлись."""
    from affine import Affine

    from geosite import water
    from geosite.dem import DemGrid

    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    return water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                              np.array([n * res / 2, n * res / 2]))


def test_mouth_v_valley():
    """REQ-0003#C1/C3: долина со склонами 30° — формула и правило уверенности."""
    from affine import Affine

    from geosite import water
    from geosite.dem import DemGrid

    n, res, slope = 141, 50.0, 30.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                "EPSG:32630", res)
    return water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                              np.array([n * res / 2, n * res / 2]))


def test_objects_confidence_pairs():
    """REQ-0004: сборка объектов — пары уверенности рядом с эвристикой."""
    from geosite.water import WaterMetrics
    from geosite.water_pack import to_objects

    metric = WaterMetrics(
        id="osm-A-river", name="A", kind="river", order=None, nearest_m=500.0,
        in_mountain="坤", out_mountain="辰", bend="outer", bend_kind="bend",
        curvature_radius_m=2000.0, straight_at_site=False, confluences=[],
        water_mouth={"mountain": "乙", "closure_index": 0.01, "closure_reason": None,
                     "closure_confidence": "low", "enclosure": 0.01, "width_m": 4850.0,
                     "left_hill_m": 5.7, "right_hill_m": 44.5, "width_capped": True,
                     "capped_sides": 1},
        outflow_visible=True, flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end", flow_chosen="downstream_toward_end",
        flow_rule=2, flow_confidence="medium", flow_agree=True, flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083, dem_slope_snr=0.39, dem_reason=None,
        tidal=True, tidal_source="osm_tag", source="osm",
        loop=None, between_branches=False,
        crossings_2km=2, crossing_angle_deg=90.0,
    )
    return to_objects([metric])


def test_culvert_and_partly_buried():
    """REQ-0005: труба (93% скрыто) и частично скрытая река (10%)."""
    from geosite import water

    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    return [water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100,
                                  crs=32630, grid=None),
            water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100,
                                  crs=32630, grid=None)]


def test_measure_water_i07_reasons():
    """REQ-0006: канал в одной горе с причиной; дальнее русло без входа/выхода."""
    from geosite import geo, water

    lat, lon = 51.5000, -0.1000

    def ring(sign):
        d = 0.002
        return [{"lat": lat + sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon - d}]

    payload = {"elements": [
        {"type": "way", "id": 11,
         "tags": {"natural": "water", "water": "canal", "dock": "yes",
                  "name": "Test Dock"},
         "geometry": ring(2)},
        {"type": "way", "id": 12, "tags": {"waterway": "canal", "name": "Test Dock"},
         "geometry": [{"lat": lat + 0.0045, "lon": lon - 0.0004},
                      {"lat": lat + 0.0045, "lon": lon + 0.0004}]},
        {"type": "way", "id": 21, "tags": {"waterway": "river"},
         "geometry": [{"lat": lat + 0.030, "lon": lon - 0.0005},
                      {"lat": lat + 0.030, "lon": lon + 0.0005}]},
    ]}
    epsg = geo.utm_epsg(lat, lon)
    site = water.to_utm([(lon, lat)], epsg)[0]
    return water.measure_water(lat, lon, crs=epsg, grid=None, site_xy=site,
                               payload=payload, allow_network=False)


def test_confluences_lines_only():
    """REQ-0007: контуры водоёмов и линия — слияний нет, участники только линии."""
    from geosite import geo, water

    lat, lon = 51.5000, -0.1000
    d = 0.0009

    def ring(sign):
        return [{"lat": lat + sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon - d}]

    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "water", "water": "canal"},
         "geometry": ring(2)},
        {"type": "way", "id": 2, "tags": {"natural": "water", "water": "river"},
         "geometry": ring(1)},
        {"type": "way", "id": 3, "tags": {"waterway": "river", "name": "Test Brook"},
         "geometry": [{"lat": lat, "lon": lon - 0.004}, {"lat": lat, "lon": lon},
                      {"lat": lat, "lon": lon + 0.004}]},
    ]}
    epsg = geo.utm_epsg(lat, lon)
    site = water.to_utm([(lon, lat)], epsg)[0]
    feats = water.parse_features(payload)
    return water.find_confluences(feats, site_xy=site, crs=epsg, radius_m=8000)


def test_merge_alias_and_nearest_tags():
    """REQ-0008: псевдонимы склеиваются; теги — у ближайшего к участку куска."""
    from geosite import water

    def make(name, coords, tags=None, osm_id=1):
        f = water.Feature(osm_id, "way", name, "river", tags or {}, coords, False)
        f.key = f"osm-{name}-{osm_id}"
        return f

    alias_a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=1)
    alias_b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], osm_id=2)
    merged_alias = water.merge_by_name([alias_a, alias_b])

    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
                 tags={"waterway": "river", "tidal": "yes"}, osm_id=3)
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
               tags={"waterway": "river", "tidal": "no"}, osm_id=4)
    merged_tags = water.merge_by_name([tidal, dry], near=(51.50, -0.10))
    return [merged_alias, merged_tags]
>>>
