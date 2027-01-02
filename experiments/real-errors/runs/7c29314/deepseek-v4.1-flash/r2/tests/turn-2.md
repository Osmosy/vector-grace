<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 46737, "completion_tokens": 18632, "total_tokens": 65369, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 40704, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 12884, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01220626, "allowance": 0.00732376, "tokens": {"input": 6033, "output": 18632, "reasoning": 12884, "cache_read": 40704, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модуля измерения воды.

Тесты полностью офлайн: сети не требуют, друг от друга не зависят.
"""

from __future__ import annotations

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics


def _feature(name, coords, *, kind="river", osm_id=1, tags=None, key=None):
    feature = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    if key is not None:
        feature.key = key
    return feature


def _site_xy(lat=0.0, lon=0.0, epsg=32631):
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat), dtype=float)


def _coords_from_offsets(offsets, site_xy, epsg=32631):
    """Переводит локальные сдвиги в UTM от участка обратно в (lon, lat)."""
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    coords = []
    for dx, dy in offsets:
        lon, lat = inv.transform(site_xy[0] + dx, site_xy[1] + dy)
        coords.append((lon, lat))
    return coords


def _way_element(osm_id, name, offsets, site_xy, epsg=32631, kind="river"):
    coords = _coords_from_offsets(offsets, site_xy, epsg)
    return {
        "type": "way",
        "id": osm_id,
        "tags": {"waterway": kind, "name": name},
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
    }


def _metric(name, kind="river", nearest_m=100.0):
    return WaterMetrics(
        id=f"osm-{name}-{kind}", name=name, kind=kind, order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None,
        dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
        tidal=None, tidal_source=None, source="osm",
    )


def test_merge_continues_chain_when_longest_piece_is_on_the_right():
    # Требование: подряд идущие куски одной реки склеиваются по ближайшим концам независимо
    # от того, какой кусок оказался длиннее и с какого конца начата цепочка.
    left = _feature(
        "R",
        [(-0.004, 0.0), (-0.003, 0.0)],
        osm_id=1,
    )
    right = _feature(
        "R",
        [(-0.0029, 0.0), (-0.002, 0.0), (-0.001, 0.0), (0.0, 0.0), (0.001, 0.0)],
        osm_id=2,
    )
    merged = water.merge_by_name([left, right])
    assert len(merged) == 1
    assert merged[0].ways == 2


def test_merge_preserves_none_name_for_anonymous_water():
    # Требование: у безымянного водотока имя остаётся пустым (None), а не подменяется
    # служебным идентификатором OSM.
    anonymous = _feature(
        None,
        [(-0.10, 0.0), (-0.099, 0.0)],
        kind="stream",
        osm_id=7,
        tags={"waterway": "stream"},
    )
    merged = water.merge_by_name([anonymous])
    assert len(merged) == 1
    assert merged[0].name is None


def test_merge_reports_ways_count_for_each_disconnected_line():
    # Требование: поле ways каждой склеенной линии — число way, входящих именно в неё.
    a = _feature("R", [(-0.10, 0.0), (-0.099, 0.0)], osm_id=1)
    b = _feature("R", [(-0.05, 0.0), (-0.049, 0.0)], osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    assert sorted(m.ways for m in merged) == [1, 1]


def test_nearest_water_distance_is_measured_to_segment_not_vertices():
    # Требование: ближайшее расстояние до воды — до ломаной русла, а не до её вершин.
    site_xy = _site_xy()
    coords = _coords_from_offsets([(-10000.0, 0.0), (10000.0, 0.0)], site_xy)
    line = MergedLine(
        "osm-long-river", "LongRiver", "river", coords, 1, False, 0.0, tags={},
    )
    metric = water.measure_feature(
        line, site_xy=site_xy, lat=0.0, lon=0.0, epsg=32631, grid=None,
    )
    assert metric is not None
    assert metric.nearest_m < 1.0


def test_circle_crossings_for_chord_with_both_endpoints_outside():
    # Требование: ломаная, пересекающая круг 2 км, имеет две точки пересечения с кругом,
    # даже если обе её вершины лежат за пределами круга.
    pts = np.array([[-10000.0, 0.0], [10000.0, 0.0]])
    crossings = water._crossings_with_circle(pts, 2000.0)
    assert len(crossings) == 2
    xs = sorted(float(p[0]) for p in crossings)
    assert xs[0] == pytest.approx(-2000.0, abs=1.0)
    assert xs[1] == pytest.approx(2000.0, abs=1.0)


def test_clip_near_keeps_chord_crossing_window():
    # Требование: при нарезке ломаной окном сохраняется кусок внутри круга, даже если
    # обе вершины исходного отрезка лежат вне окна.
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]])
    pieces = water.clip_near(pts, 12000.0)
    assert len(pieces) == 1
    xs = [float(pieces[0][0, 0]), float(pieces[0][-1, 0])]
    assert sorted(xs) == [
        pytest.approx(-12000.0, abs=1.0),
        pytest.approx(12000.0, abs=1.0),
    ]


def test_clip_runs_keeps_chord_crossing_window():
    # Требование: диапазоны исходных вершин для участка внутри окна должны сохранять
    # отрезок, пересекающий окно целиком, несмотря на отсутствие вершин внутри круга.
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]])
    assert water.clip_runs_near(pts, 12000.0) == [(0, 1)]


class _BankGrid:
    """Профиль с первым подъёмом выше 20 м и более высоким бортом дальше по профилю."""

    def point_value(self, x, y):
        if abs(x - 5000.0) < 1e-6:
            return 100.0
        if x < 5000.0:
            d = 5000.0 - x
            if d < 300.0:
                return 100.0 + 19.0 * d / 300.0
            if d <= 1000.0:
                return 100.0 + 25.0 + 35.0 * (d - 300.0) / 700.0
            return 160.0 - 10.0 * (d - 1000.0) / 2000.0
        d = x - 5000.0
        if d < 400.0:
            return 100.0 + 19.0 * d / 400.0
        if d <= 800.0:
            return 100.0 + 22.0 + 28.0 * (d - 400.0) / 400.0
        return 150.0 - 10.0 * (d - 800.0) / 2000.0


def test_water_mouth_uses_max_bank_height_and_formula():
    # Требование: высота борта — максимум превышения по всему профилю; enclosure =
    # mean(left,right)/(width/2), closure_index = enclosure/(1+enclosure),
    # уверенность medium при 0.05 <= enclosure < 0.2 без упора в предел.
    grid = _BankGrid()
    mouth = water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        np.array([5000.0, 5000.0]),
    )
    assert mouth is not None
    assert mouth["width_m"] == pytest.approx(700.0)
    assert mouth["left_hill_m"] == pytest.approx(60.0)
    assert mouth["right_hill_m"] == pytest.approx(50.0)
    assert mouth["enclosure"] == pytest.approx(55.0 / 350.0, abs=1e-3)
    assert mouth["closure_index"] == pytest.approx(55.0 / 405.0, abs=1e-3)
    assert mouth["closure_confidence"] == "medium"
    assert mouth["width_capped"] is False


class _WideLowBankGrid:
    """Оба борта находятся в пределах 3 км, но склоны очень пологие."""

    def point_value(self, x, y):
        if abs(x - 5000.0) < 1e-6:
            return 100.0
        d = abs(x - 5000.0)
        if d < 2950.0:
            return 100.0 + 19.0 * d / 3000.0
        return 126.0


def test_water_mouth_low_confidence_when_enclosure_below_0_05():
    # Требование: при enclosure < 0.05 уверенность closure_confidence понижается до low,
    # даже если ни одна сторона не упёрлась в предел 3 км.
    grid = _WideLowBankGrid()
    mouth = water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        np.array([5000.0, 5000.0]),
    )
    assert mouth is not None
    assert mouth["width_capped"] is False
    assert mouth["capped_sides"] == 0
    assert mouth["closure_index"] is not None
    assert mouth["closure_index"] < 0.02
    assert mouth["closure_confidence"] == "low"


def test_outflow_visibility_starts_from_site_not_utm_origin():
    # Требование: видимость ухода воды измеряется прямой видимостью из участка с глазом 2 м,
    # а не из начала координат проекции UTM.
    site_xy = _site_xy()
    offsets = [(float(x), 0.0) for x in range(-10500, 10501, 1000)]
    coords = _coords_from_offsets(offsets, site_xy)
    feature = MergedLine(
        "osm-visibility-river", "VisibilityRiver", "river", coords, 1, False,
        hidden_share=0.0, tags={},
    )

    barrier_end_x = float(site_xy[0]) - 1000.0

    class _OriginBarrierGrid:
        def point_value(self, x, y):
            # Рельеф высок только далеко к западу от участка, между началом UTM и участком.
            return 1000.0 if x < barrier_end_x else 0.0

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=0.0, lon=0.0, epsg=32631,
        grid=_OriginBarrierGrid(),
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_find_confluences_keeps_all_window_pieces():
    # Требование: слияния ищутся по всем кускам линии внутри окна; если река выходит из
    # окна и возвращается, более короткий вернувшийся кусок нельзя выбрасывать.
    site_xy = _site_xy()
    a_offsets = [
        (-3000.0, 0.0), (3000.0, 0.0), (10000.0, 0.0),
        (0.0, 3000.0), (0.0, 4000.0),
    ]
    b_offsets = [(-500.0, 3500.0), (500.0, 3500.0)]
    a_coords = _coords_from_offsets(a_offsets, site_xy)
    b_coords = _coords_from_offsets(b_offsets, site_xy)

    a = _feature("A", a_coords, kind="river", osm_id=1, key="osm-A-river")
    b = _feature("B", b_coords, kind="river", osm_id=2, key="osm-B-river")

    result = water.find_confluences(
        [a, b], site_xy=site_xy, epsg=32631, radius_m=5000.0, clip_m=5000.0,
    )
    hits = result.get("osm-A-river", [])
    assert any(item["with"] == "osm-B-river" for item in hits)


def test_dedupe_confluences_keeps_distinct_points_with_same_distance():
    # Требование: два разных пересечения одной пары рек остаются двумя слияниями, даже если
    # они находятся на одинаковом расстоянии от участка.
    site_xy = _site_xy()
    payload = {
        "version": 0.6,
        "elements": [
            _way_element(1, "TestA", [(-2500.0, 0.0), (2500.0, 0.0)], site_xy),
            _way_element(
                2, "TestB",
                [(-1000.0, -500.0), (-1000.0, 500.0),
                 (1000.0, 500.0), (1000.0, -500.0)],
                site_xy,
            ),
        ],
    }
    metrics = water.measure_water(
        0.0, 0.0, epsg=32631, grid=None, site_xy=site_xy,
        payload=payload, allow_network=False,
    )
    test_a = next(m for m in metrics if m.name == "TestA")
    assert len(test_a.confluences) == 2


def test_measure_water_finds_confluence_beyond_3km_in_8km_radius():
    # Требование: слияния в пределах радиуса пакета 8 км не должны теряться только потому,
    # что ближайшие вершины рек находятся дальше 3 км от участка.
    site_xy = _site_xy()
    payload = {
        "version": 0.6,
        "elements": [
            _way_element(
                1, "UpperTest",
                [(-5000.0, 4500.0), (5000.0, 4500.0)], site_xy,
            ),
            _way_element(
                2, "LowerTest",
                [(0.0, 3200.0), (0.0, 5200.0)], site_xy,
            ),
        ],
    }
    metrics = water.measure_water(
        0.0, 0.0, epsg=32631, grid=None, site_xy=site_xy,
        payload=payload, allow_network=False,
    )
    upper = next(m for m in metrics if m.name == "UpperTest")
    assert len(upper.confluences) == 1


def test_flow_agree_is_per_river_even_when_global_osm_share_high():
    # Требование: flow_agree отражает согласие направления рельефа и направления OSM для
    # данного водотока, а не глобальную долю согласных кусков вокруг участка.
    site_xy = _site_xy()
    payload = {
        "version": 0.6,
        "elements": [
            _way_element(
                1, "TestFlowA",
                [(float(-1500 + 500 * i), 0.0) for i in range(7)], site_xy,
            ),
            _way_element(
                2, "TestFlowB", [(-1000.0, 1000.0), (1000.0, 1000.0)], site_xy,
            ),
            _way_element(
                3, "TestFlowC", [(-1000.0, -1000.0), (1000.0, -1000.0)], site_xy,
            ),
        ],
    }

    class _FlowGrid:
        def __init__(self, sx, sy):
            self.sx = sx
            self.sy = sy

        def point_value(self, x, y):
            rx = x - self.sx
            ry = y - self.sy
            if abs(ry) < 200.0:
                return 0.01 * rx          # у TestFlowA высота растёт к концу way
            return -0.01 * rx             # у TestFlowB/C падает к концу way

    grid = _FlowGrid(float(site_xy[0]), float(site_xy[1]))
    metrics = water.measure_water(
        0.0, 0.0, epsg=32631, grid=grid, site_xy=site_xy,
        payload=payload, allow_network=False,
    )
    flow_a = next(m for m in metrics if m.name == "TestFlowA")
    assert flow_a.flow_dem_dir is not None
    assert flow_a.flow_osm_dir is not None
    assert flow_a.flow_dem_dir != flow_a.flow_osm_dir
    assert flow_a.flow_agree is False


def test_one_entry_per_name_respects_kind():
    # Требование: записи одной воды группируются по нормализованному имени И типу;
    # река и канал с одинаковым именем остаются разными объектами.
    metrics = [
        _metric("X", kind="river", nearest_m=100.0),
        _metric("X", kind="canal", nearest_m=200.0),
    ]
    kept = water._one_entry_per_name(metrics)
    assert len(kept) == 2


def test_detect_loop_wide_neck_by_ratio_formula():
    # Требование: петля определяется формулой ratio=along/gap >= 3 вместе с поворотом
    # >= 180° и площадью >= 0.05·gap²; верхнего ограничения на gap в документации нет.
    left = np.column_stack([
        np.full(51, -1500.0), np.linspace(0.0, 5000.0, 51),
    ])
    top = np.column_stack([
        np.linspace(-1500.0, 1500.0, 31), np.full(31, 5000.0),
    ])
    right = np.column_stack([
        np.full(51, 1500.0), np.linspace(5000.0, 0.0, 51),
    ])
    pts = np.vstack([left, top[1:], right[1:]])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["is_loop"] is True


def test_detect_loop_sparse_polyline():
    # Требование: геометрия петли не требует заранее заданного числа вершин; корректная
    # петля по формуле должна обнаруживаться и на ломаной из нескольких узлов.
    pts = np.array([
        [-1500.0, 0.0],
        [-1500.0, 2500.0],
        [-1500.0, 5000.0],
        [0.0, 5000.0],
        [1500.0, 5000.0],
        [1500.0, 2500.0],
        [1500.0, 0.0],
    ])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["is_loop"] is True
<<<FILE bugs.json
{
  "test_merge_continues_chain_when_longest_piece_is_on_the_right": "merge_by_name наращивает цепочку только с хвоста; если самый длинный кусок лежит справа, примыкающий слева кусок не присоединяется и получаются две линии.",
  "test_merge_preserves_none_name_for_anonymous_water": "Для анонимного куска MergedLine.name подменяется служебным ключом '#<osm_id>' вместо None.",
  "test_merge_reports_ways_count_for_each_disconnected_line": "После разрыва цепочки счётчик ways следующей линии учитывает уже отброшенные куски (получается 2 вместо 1).",
  "test_circle_crossings_for_chord_with_both_endpoints_outside": "_crossings_with_circle пропускает отрезок, у которого оба конца вне окружности, даже если отрезок пересекает круг.",
  "test_clip_near_keeps_chord_crossing_window": "clip_near не проверяет пересечение отрезка с окном, если обе вершины вне окна, и возвращает пустой список.",
  "test_clip_runs_keeps_chord_crossing_window": "clip_runs_near смотрит только флаг нахождения вершин в окне и теряет отрезок, пересекающий окно целиком.",
  "test_outflow_visibility_starts_from_site_not_utm_origin": "В measure_feature _line_of_sight вызывается из (0, 0) UTM вместо site_xy; видимость считается от начала координат проекции, а не от участка.",
  "test_find_confluences_keeps_all_window_pieces": "find_confluences при нескольких кусках линии в окне оставляет только самый длинный кусок; слияния на остальных кусках теряются.",
  "test_dedupe_confluences_keeps_distinct_points_with_same_distance": "_dedupe_confluences схлопывает записи по расстоянию от участка, а не по координатам; два разных слияния на одинаковой дистанции считаются одним.",
  "test_measure_water_finds_confluence_beyond_3km_in_8km_radius": "measure_water отбирает для слияний только линии с вершиной ближе 3 км, поэтому слияния в кольце 3–8 км не считаются, хотя find_confluences получает radius_m=8 км.",
  "test_flow_agree_is_per_river_even_when_global_osm_share_high": "measure_water перезаписывает попарное согласие flow_dem_dir и flow_osm_dir глобальной долей flow_convention_share.",
  "test_one_entry_per_name_respects_kind": "_one_entry_per_name группирует только по нормализованному имени и игнорирует kind, хотя описание требует группировку по имени и типу.",
  "test_detect_loop_wide_neck_by_ratio_formula": "_detect_loop вводит недокументированный предел gap <= 2000 м; петля с gap=3 км, ratio>3, поворотом 180° и достаточной площадью не находится.",
  "test_detect_loop_sparse_polyline": "_detect_loop и measure_feature требуют не менее 20 точек; корректная петля из семи вершин по документированной формуле не обнаруживается."
}
>>>
