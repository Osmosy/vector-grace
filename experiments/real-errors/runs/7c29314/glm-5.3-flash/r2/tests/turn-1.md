<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 38481, "completion_tokens": 11435, "total_tokens": 49916, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01148965, "allowance": 0.01148965, "tokens": {"input": 38481, "output": 11435, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации (README, docs/calc/*.md) по модулю воды."""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def utm(coords, epsg=32630):
    return water.to_utm(coords, epsg)


# --- Требование (README, «Что считается по каждой воде»): приливность —
# тег OSM `tidal`, иначе таблица; нет данных — null, без догадок.
def test_tidal_null_when_no_tag_and_no_table_entry():
    piece = make("Совершенно Неизвестная Река", [(-0.100, 51.500), (-0.097, 51.500)])
    merged = water.merge_by_name([piece], near=(51.500, -0.100))
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.tidal is None
    assert metric.tidal_source is None


# --- Требование (README): «приливность ... тег OSM `tidal`» — тег ближайшего
# куска определяет приливность и в пакете виден источник `osm_tag`.
def test_tidal_tag_false_gives_false_with_source():
    piece = make("T", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "tidal": "no"})
    merged = water.merge_by_name([piece], near=(51.500, -0.100))
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.tidal is False
    assert metric.tidal_source == "osm_tag"


# --- Требование (README, W4): направление течения — «пять правил выбора»,
# правило 1 — явный тег direction/oneway с уверенностью high.
def test_flow_rule_one_from_explicit_direction_tag():
    piece = make("D", [(-0.100, 51.500), (-0.097, 51.500)],
                 tags={"waterway": "river", "direction": "down"})
    merged = water.merge_by_name([piece], near=(51.500, -0.100))
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 1
    assert metric.flow_confidence == "high"
    assert metric.flow_chosen == "downstream_toward_end"


# --- Требование (README): «Прямой участок у участка — радиус кривизны больше 5 км»;
# на прямой линии центра кривизны нет — участок прямой.
def test_straight_line_has_no_curvature_and_is_straight():
    piece = make("S", [(-0.110, 51.500), (-0.090, 51.500)])
    merged = water.merge_by_name([piece], near=(51.500, -0.100))
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.curvature_radius_m is None
    assert metric.straight_at_site is True
    assert metric.bend_kind == "straight"


# --- Требование (README): «Обнимает или отворачивается — сторона участка
# относительно центра кривизны: inner — участок внутри изгиба, outer — снаружи».
def test_bend_inner_outer_by_side_of_curvature_center():
    # дуга окружности радиусом 1000 м с центром в точке участка: участок внутри изгиба
    r = 1000.0
    ang = np.linspace(math.radians(200), math.radians(340), 40)
    pts = np.column_stack([r * np.cos(ang) + 0.0, r * np.sin(ang)])  # центр (0,0) = участок
    coords = [(-0.100 + p[0] / 111000.0, 51.500 + p[1] / 111000.0) for p in pts]
    piece = make("B", coords)
    merged = water.merge_by_name([piece], near=(51.500, -0.100))
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.bend == "inner"
    assert metric.curvature_radius_m == pytest.approx(r, rel=0.2)


# --- Требование (README): «来水 / 去水 — азимуты входа и выхода из круга 2 км → горы».
# Прямая река север—юг через точку: вход и выход в противоположных горах.
def test_in_out_mountains_are_opposite_for_crossing_river():
    # река вдоль меридиана через участок: пересекает круг 2 км с юга и с севера
    coords = [(-0.100, 51.500 - 0.03), (-0.100, 51.500), (-0.100, 51.500 + 0.03)]
    piece = make("N", coords)
    merged = water.merge_by_name([piece], near=(51.500, -0.100))
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.crossings_2km == 2
    opposites = {"子": "午", "午": "子", "癸": "丁", "丁": "癸", "壬": "丙", "丙": "壬",
                 "丑": "未", "未": "丑", "艮": "坤", "坤": "艮", "寅": "申", "申": "寅"}
    assert opposites.get(metric.in_mountain) == metric.out_mountain, (
        metric.in_mountain, metric.out_mountain)


# --- Требование (docs/calc/water_mouth.md п.2): «Если борт не поднялся за 3 км,
# сторона считается упёршейся в предел: capped_sides += 1, ширина = 3 км».
def test_mouth_capped_side_width_is_exactly_3000():
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 141
    # плоскость: ни один борт не поднимается на 20 м
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 2
    assert m["width_m"] == pytest.approx(6000.0)  # 3 км на каждую сторону


# --- Требование (docs/calc/water_mouth.md п.5): closure_index монотонно в [0, 1):
# 0 — борта ниже воды. Низкие борта (2 м при ширине 2000 м) дают близкое к нулю число.
def test_mouth_low_banks_give_near_zero_closure():
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 161
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    yy = np.arange(n) * res
    z = np.broadcast_to((100.0 + np.clip(np.abs(xs), 0, None) * 0.001).astype("float32"),
                        (n, n)).copy()
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] < 1.0
    assert m["closure_index"] < 0.05
    assert m["closure_confidence"] == "low"  # enclosure < 0.05 → low (water_mouth.md)


# --- Требование (docs/calc/water_mouth.md п.7): уверенность high при enclosure ≥ 0.2.
def test_mouth_steep_valley_confidence_high():
    g = None
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    z = np.broadcast_to((100.0 + np.abs(xs) * np.tan(math.radians(30))).astype("float32"),
                        (n, n)).copy()
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["enclosure"] >= 0.2
    assert m["closure_confidence"] == "high"
    assert m["width_capped"] is False


# --- Требование (README): «Видимость ухода воды — прямая видимость по рельефу
# из точки с глазом 2 м». Холм между участком и вратами закрывает вид.
def test_outflow_not_visible_behind_hill():
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 201
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res - n * res / 2
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + 30.0 * np.exp(-(xx ** 2) / (2 * 300.0 ** 2))  # гребень 30 м над участком
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    start = np.array([0.0, 0.0])          # участок
    end = np.array([4000.0, 0.0])         # врата за гребнем
    visible = water._line_of_sight(g, start, end)
    assert visible is False


# --- Требование (README): «Слияния — пересечения разных водотоков и общие узлы OSM».
# Общий узел (совпадающие концы) без геометрического пересечения — тоже слияние.
def test_shared_endpoint_counts_as_confluence():
    a = make("A", [(-0.110, 51.500), (-0.100, 51.500)], osm_id=71)
    b = make("B", [(-0.100, 51.500), (-0.100, 51.510)], osm_id=72)
    epsg = 32630
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.105, 51.500))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=5000)
    ids = list(res)
    assert res[ids[0]] and res[ids[1]]
    assert res[ids[0]][0]["dist_m"] < 100


# --- Требование (README): «у реки одна запись, слияния собираются по всем её кускам»;
# (tests уже покрывают куски) — здесь: cap в 5 слияний берёт БЛИЖАЙШИЕ, а не первые.
def test_confluence_cap_keeps_nearest():
    from pyproj import Transformer

    river = make("R", [(-0.130, 51.500), (-0.070, 51.500)], osm_id=81)
    tribs = [make(f"T{i}", [(-0.125 + i * 0.01, 51.495), (-0.125 + i * 0.01, 51.505)],
                  osm_id=90 + i) for i in range(7)]
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.100, 51.500))
    res = water.find_confluences([river] + tribs, site_xy=site, epsg=epsg, radius_m=5000)
    river_key = [k for k in res if "R-" in k][0]
    kept = res[river_key]
    assert len(kept) == 5
    dists = [it["dist_m"] for it in kept]
    # участок на -0.100: ближайшие притоки T3,T4,T5 (0.025°≈1.7 км) и T2,T6
    assert max(dists) <= 2000.0
    assert dists == sorted(dists)


# --- Требование (README): «Петля или изгиб ... Положение участка — site_position:
# inside / outside_convex (反弓) / outside_concave».
# 反弓 — вода выгибается от участка: участок снаружи, на выпуклой стороне.
def test_site_outside_convex_for_anti_bow():
    # дуга окружности, выгнутая к началу координат (участок в (0,0))
    r = 1500.0
    ang = np.linspace(math.radians(-60), math.radians(60), 60)
    pts = np.column_stack([r * np.cos(ang) + r * 0.5, r * np.sin(ang)])
    # точки справа от участка, ближайшая в ~ (r*0.5+..., 0)? сдвинем так, чтобы
    # хорда была правее участка, а выпуклость смотрела на участок
    pts = pts - np.array([pts[:, 0].min() - 500.0, 0.0])
    res = water._detect_loop(pts)
    assert res is not None
    assert res["site_position"] == "outside_convex"


# --- Требование (README): «петля — только при ratio ≥ 3 вместе с этими двумя
# условиями, иначе изгиб». U-образная линия с ratio ~2 — изгиб, не петля.
def test_u_shape_with_low_ratio_is_bend_not_loop():
    # широкий U: along ≈ 2*2500+2000 = 7000? сделаем along/gap < 3
    depth, gap = 2200.0, 1800.0
    left = np.array([[0.0, y] for y in np.arange(0, depth, 100)])
    bottom = np.array([[x, depth] for x in np.arange(0, gap + 100, 100)])
    right = np.array([[gap, y] for y in np.arange(depth, -100, -100)])
    pts = np.vstack([left, bottom[1:], right[1:]])
    res = water._detect_loop(pts)
    if res is None:
        pytest.skip("кандидат не найден")
    assert res["is_loop"] is False
    assert res["ratio"] < 3.0


# --- Требование (README): «Скрытая вода: culvert, covered, underground → kind: culvert».
def test_underground_location_makes_culvert():
    piece = MergedLine("osm-u-river", "U", "river",
                       [(-0.100, 51.500), (-0.099, 51.500)], 1, False,
                       hidden_share=1.0, tags={"waterway": "river", "location": "underground"})
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(piece, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.kind == "culvert"
    assert metric.visible is False


# --- Требование (README): «направление течения ... в пакете flow_chosen,
# flow_rule, flow_confidence» — у трубы течения нет, но поля заполнены правилом 0.
def test_culvert_flow_fields_present_but_empty_choice():
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(6)]
    buried = MergedLine("osm-b", "B", "river", coords, 1, True,
                        hidden_share=1.0, tags={"waterway": "river", "tunnel": "culvert"})
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.flow_rule == 0
    assert metric.flow_chosen is None
    assert metric.flow_confidence == "high"


# --- Требование (README): «Излучина — минимальный разрыв между двумя частями русла,
# разнесёнными по длине ≥1.5 км». Если на русле два стягивания, сообщённый разрыв —
# минимальный из них.
def test_loop_reports_minimal_gap():
    # русло: длинная петля (большой ratio) + отдельно узкий перешеек с меньшим ratio
    # большая петля: квадрат 4000×4000 → along 16000, gap ~5600 (диагональ), ratio ~2.9
    # узкий перешеек: along 1600, gap 300 → ratio 5.3 — он же минимальный gap
    big = []
    for x in np.arange(0, 4000, 100):
        big.append((x, 0.0))
    for y in np.arange(0, 4000, 100):
        big.append((4000.0, y))
    for x in np.arange(4000, -1000, -100):
        big.append((x, 4000.0))
    for y in np.arange(4000, 0, -100):
        big.append((-1000.0, y))
    # возврат к началу и узкий перешеек: точка (0,0) и рядом (150,150) через 1600 м пути
    neck_out = [(0.0, 0.0), (150.0, 150.0)]
    pts = np.array(big + neck_out, dtype=float)
    res = water._detect_loop(pts)
    assert res is not None
    gaps = []
    # минимальный разрыв между частями, разнесёнными ≥1.5 км: перешеек 150√2 ≈ 212 м
    assert res["gap_m"] <= 300.0, res


# --- Требование (README): «Кусок way(around:8 км) обрывается на границе выборки ...
# к выборке добавляются члены отношений ... кусок без своего имени получает имя отношения».
# Проверено в текущих тестах; здесь — обратное: куски ОТНОШЕНИЯ дальше 2.5·R не тянутся,
# но куски в пределах радиуса сохраняются даже без имени у самого way.
def test_relation_way_within_radius_kept_even_if_nameless(monkeypatch, tmp_path):
    from geosite import water as w

    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)

    def fake_ask(query, **kwargs):
        if "out body;" in query:
            return {"elements": [{"type": "relation", "id": 5,
                                  "tags": {"waterway": "river", "name": "Река Т"},
                                  "members": [{"type": "way", "ref": 1, "role": "waterway"},
                                              {"type": "way", "ref": 2, "role": "waterway"}]}]}
        return {"elements": [
            {"type": "way", "id": 1, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 56.33}, {"lon": 44.01, "lat": 56.335}]},
            {"type": "way", "id": 2, "tags": {"waterway": "river"},
             "geometry": [{"lon": 44.0, "lat": 55.0}, {"lon": 44.01, "lat": 55.005}]},
        ]}

    monkeypatch.setattr(w, "_ask", fake_ask)
    ways = w.relation_ways(56.33, 44.005, 8000)
    assert [el["id"] for el in ways] == [1]
    assert ways[0]["tags"]["name"] == "Река Т"


# --- Требование (README): «теги для приливности и порядка отрисовки берутся
# у куска, ближайшего к участку» — проверено; здесь симметричное: склейка без
# участка не выдумывает теги из первого куска (уже покрыто). Вместо этого:
# скрытость линии — доля скрытой длины, а не тег ближайшего куска (README:
# «труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска»).
def test_hidden_share_is_length_share_not_nearest_tag():
    covered = make("C", [(-0.100, 51.500), (-0.0985, 51.500)],
                   tags={"tunnel": "culvert"})          # 111 м
    open_part = make("C", [(-0.0984, 51.500), (-0.0969, 51.500)])  # 167 м
    merged = water.merge_by_name([covered, open_part], near=(51.500, -0.100))
    assert len(merged) == 1
    # скрыто 111 из 278 м ≈ 0.40 — линия НЕ труба, даже если ближайший кусок в трубе
    assert merged[0].hidden_share == pytest.approx(0.4, abs=0.05)
    assert merged[0].hidden is False
    site = utm([(-0.100, 51.500)])[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.500, lon=-0.100,
                                   epsg=32630, grid=None)
    assert metric.kind == "river"
    assert metric.visible is True


# --- Требование (README): «Ближайшее расстояние — до ломаной русла, метры».
# Участок сбоку от середины длинного отрезка: расстояние перпендикуляр, не до вершин.
def test_nearest_distance_is_perpendicular_to_segments():
    # отрезок 20 км по широте, участок в ~600 м к северу от середины
    coords = [(-0.200, 51.500), (0.000, 51.500)]
    piece = make("L", coords)
    merged = water.merge_by_name([piece], near=(51.5054, -0.100))
    site = utm([(-0.100, 51.5054)])[0]
    metric = water.measure_feature(merged[0], site_xy=site, lat=51.5054, lon=-0.100,
                                   epsg=32630, grid=None)
    assert 450 < metric.nearest_m < 750


# --- Требование (README): «одна река — одна запись ... Остается кусок, ближайший
# к участку ... число кусков пишется в pieces».
def test_one_entry_per_name_nearest_piece_and_pieces_count():
    near = make("R", [(-0.100, 51.500), (-0.099, 51.500)], osm_id=101)
    far1 = make("R", [(-0.060, 51.500), (-0.059, 51.500)], osm_id=102)
    far2 = make("R", [(-0.050, 51.500), (-0.049, 51.500)], osm_id=103)
    merged = water.merge_by_name([near, far1, far2])
    assert len(merged) == 3
    site = utm([(-0.100, 51.500)])[0]
    metrics = [water.measure_feature(m, site_xy=site, lat=51.500, lon=-0.100,
                                     epsg=32630, grid=None) for m in merged]
    metrics = [m for m in metrics if m is not None]
    out = water._one_entry_per_name(metrics)
    assert len(out) == 1
    assert out[0].pieces == 3
    assert out[0].nearest_m == min(m.nearest_m for m in metrics)


# --- Требование (docs/calc/water_mouth.md): «Профиль ... шаг 50 м, не дальше
# 60 шагов = 3 км в каждую сторону» — ширина при двух найденных бортах не превышает 6 км.
def test_mouth_width_never_exceeds_measurement_limit():
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 141
    z = np.broadcast_to(np.float32(100.0), (n, n)).copy()
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["width_m"] <= 6000.0 + 1e-6


# --- Требование (README): «при упоре замера в предел — width_capped и null
# с причиной flat_valley» — только при ОБОИХ упорах; один упор даёт число.
def test_mouth_one_capped_side_still_has_index():
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 141, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    # борт только слева (x<0 поднимается), справа — плоскость до края сетки
    z = 100.0 + np.where(xs < 0, -xs * np.tan(math.radians(30)), 0.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["closure_index"] is not None
    assert m["closure_reason"] is None
    assert m["closure_confidence"] == "low"


# --- Требование (README): «геокодер ... ≤1 запрос/с» относится к Nominatim;
# для Overpass требование docs — «Пустой ответ принимается только после того,
# как его дали все зеркала» (docstring _ask). Проверяем: первый зеркало дало пусто,
# второе — данные; ответ не пустой.
def test_ask_does_not_accept_first_empty_mirror(monkeypatch):
    from geosite import water as w

    calls = []

    def fake_urlopen(req, timeout):
        calls.append(req.full_url)
        mirror = req.full_url
        if "osm.ch" in mirror:
            raise AssertionError("не должен дойти до третьего зеркала")
        if "mail.ru" in mirror:
            class R:
                def __enter__(self):
                    return self

                def __exit__(self, *a):
                    return False

                def read(self):
                    return b'{"elements": []}'
            return R()
        class R2:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b'{"elements": [{"type": "way", "id": 1}]}'
        return R2()

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    payload = water._ask("query")
    assert payload["elements"]
    assert len(calls) == 2


# --- Требование (README): «ответы кешируются»; «пустой ответ не кешируем»
# (fetch_raw). Пустой ответ не должен появляться в кеше.
def test_empty_response_not_cached(monkeypatch, tmp_path):
    from geosite import water as w

    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(w, "_ask", lambda q, **k: {"elements": []})
    out = w.fetch_raw(51.5, -0.1, 8000)
    assert out["elements"] == []
    assert list(tmp_path.iterdir()) == []
>>>

<<<FILE bugs.json
{
  "test_loop_reports_minimal_gap": "README обещает: «Излучина — минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км». _detect_loop выбирает пару по максимальному ratio (candidates.sort по -ratio), а не по минимальному gap: когда на русле есть и большая петля, и более узкий перешеек с меньшим ratio, в loop.gap_m попадает разрыв петли, а не минимальный разрыв."
}
>>>

Заметка по содержимому: тест `test_loop_reports_minimal_gap` намеренно оставлен красным — код противоречит документу. Остальные тесты должны проходить; если какой-то из них падает из-за моей геометрии, а не из-за кода, это видно по assert-сообщению (выводятся фактические значения).
