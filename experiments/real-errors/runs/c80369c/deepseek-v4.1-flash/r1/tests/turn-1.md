<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 15177, "completion_tokens": 49046, "total_tokens": 64223, "prompt_tokens_details": {"cached_tokens": 14848}, "completion_tokens_details": {"reasoning_tokens": 44926}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.05904299, "allowance": 0.03542579, "tokens": {"input": 329, "output": 49046, "reasoning": 44926, "cache_read": 14848, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
import json
import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import geo, water
from geosite.water import Feature


def _patch_tide(monkeypatch):
    monkeypatch.setattr(
        water.tides,
        "status",
        lambda *args, **kwargs: {"tidal": False, "tidal_source": None},
    )


def _make_local(lat, lon, offsets, *, name="R", kind="river", tags=None,
                osm_id=1, osm_type="way"):
    epsg = geo.utm_epsg(lat, lon)
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    from_utm = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    sx, sy = to_utm.transform(lon, lat)
    coords = [from_utm.transform(sx + dx, sy + dy) for dx, dy in offsets]
    feature = Feature(osm_id, osm_type, name, kind, tags or {}, coords, False)
    return feature, np.array([sx, sy], dtype=float), epsg


def test_merge_stitches_piece_at_head():
    # Требование: куски одной реки сшиваются по ближайшим концам при разрыве не больше max_gap_m.
    a = Feature(1, "way", "R", "river", {}, [(-0.100, 51.50), (-0.095, 51.50)], False)
    b = Feature(2, "way", "R", "river", {}, [(-0.101, 51.50), (-0.100, 51.50)], False)

    merged = water.merge_by_name([a, b])

    assert len(merged) == 1
    assert merged[0].ways == 2


def test_merge_ways_counts_each_piece():
    # Требование: MergedLine.ways — число исходных кусков, вошедших именно в эту линию.
    a = Feature(1, "way", "R", "river", {}, [(-0.100, 51.50), (-0.099, 51.50)], False)
    b = Feature(2, "way", "R", "river", {}, [(-0.050, 51.50), (-0.049, 51.50)], False)

    merged = water.merge_by_name([a, b])

    assert len(merged) == 2
    assert [m.ways for m in merged] == [1, 1]


def test_circle_crossings_handle_segment_passing_through():
    # Требование: _crossings_with_circle возвращает все точки пересечения ломаной с окружностью.
    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]])
    hits = water._crossings_with_circle(pts, 2000.0)

    assert len(hits) == 2
    xs = sorted(float(h[0]) for h in hits)
    assert xs == pytest.approx([-2000.0, 2000.0], abs=1e-6)
    assert all(float(h[1]) == pytest.approx(0.0, abs=1e-6) for h in hits)


def test_outflow_visibility_is_measured_from_site(monkeypatch):
    # Требование: видимость ухода воды считается прямой видимостью из точки участка с глазом 2 м.
    _patch_tide(monkeypatch)
    lat, lon = 51.50, -0.10
    offsets = [(float(dx), 0.0) for dx in range(-9500, 9501, 1000)]
    feature, site_xy, epsg = _make_local(lat, lon, offsets)

    class BoundedFlatGrid:
        def __init__(self, cx, cy, rx, ry):
            self.cx = cx
            self.cy = cy
            self.rx = rx
            self.ry = ry

        def point_value(self, x, y):
            if abs(x - self.cx) <= self.rx and abs(y - self.cy) <= self.ry:
                return 100.0
            return float("nan")

    grid = BoundedFlatGrid(site_xy[0], site_xy[1], 12000.0, 5000.0)
    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )

    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_water_mouth_reports_width_and_bank_heights():
    # Требование: водные врата сообщают ширину долины поперёк течения и высоты обоих бортов.
    site_xy = np.array([500000.0, 5700000.0], dtype=float)
    tangent = math.tan(math.radians(30.0))

    class ValleyGrid:
        def __init__(self, sx):
            self.sx = sx

        def point_value(self, x, y):
            return 100.0 + abs(x - self.sx) * tangent

    grid = ValleyGrid(site_xy[0])
    mouth = water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        site_xy,
    )

    assert mouth is not None
    assert mouth["width_m"] == pytest.approx(100.0, abs=1.0)
    assert mouth["left_hill_m"] > 1500.0
    assert mouth["right_hill_m"] > 1500.0
    assert mouth["capped_sides"] == 0


def test_water_mouth_one_capped_side_has_low_confidence():
    # Требование: если борт не поднялся за 3 км, сторона считается упёршейся в предел,
    # замкнутость не обнуляется, а уверенность понижается.
    site_xy = np.array([500000.0, 5700000.0], dtype=float)
    tangent = math.tan(math.radians(30.0))

    class OneSideValleyGrid:
        def __init__(self, sx):
            self.sx = sx

        def point_value(self, x, y):
            return 100.0 + max(x - self.sx, 0.0) * tangent

    grid = OneSideValleyGrid(site_xy[0])
    mouth = water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        site_xy,
    )

    assert mouth is not None
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["width_m"] > 3000.0
    assert mouth["closure_index"] is not None
    assert mouth["closure_confidence"] == "low"


def test_measure_hidden_water_becomes_culvert(monkeypatch):
    # Требование: скрытая вода (culvert, covered, underground) получает kind = culvert.
    _patch_tide(monkeypatch)
    lat, lon = 51.50, -0.10
    feature, site_xy, epsg = _make_local(
        lat,
        lon,
        [(-300.0, 0.0), (300.0, 0.0)],
        tags={"tunnel": "culvert"},
    )

    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )

    assert metric is not None
    assert metric.kind == "culvert"


def test_measure_nearest_distance_to_polyline(monkeypatch):
    # Требование: ближайшее расстояние воды измеряется до ломаной русла в метрах.
    _patch_tide(monkeypatch)
    lat, lon = 51.50, -0.10
    feature, site_xy, epsg = _make_local(
        lat,
        lon,
        [(-500.0, 300.0), (500.0, 300.0)],
    )

    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )

    assert metric is not None
    assert metric.nearest_m == pytest.approx(300.0, abs=1.0)


def test_bend_side_and_curvature_radius(monkeypatch):
    # Требование: для изгиба сообщаются сторона участка относительно центра кривизны и радиус в метрах.
    _patch_tide(monkeypatch)
    lat, lon = 51.50, -0.10
    angles = np.deg2rad(np.arange(-30, 31, 10))
    offsets = [(1000.0 * math.cos(a), 1000.0 * math.sin(a)) for a in angles]
    feature, site_xy, epsg = _make_local(lat, lon, offsets)

    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )

    assert metric is not None
    assert metric.bend == "inner"
    assert metric.curvature_radius_m == pytest.approx(1000.0, abs=30.0)
    assert metric.straight_at_site is False
    assert metric.bend_kind == "bend"


def test_straight_section_near_site(monkeypatch):
    # Требование: прямой участок у участка отмечается, когда радиус кривизны превышает 5 км.
    _patch_tide(monkeypatch)
    lat, lon = 51.50, -0.10
    feature, site_xy, epsg = _make_local(
        lat,
        lon,
        [(-1500.0, 500.0), (0.0, 500.0), (1500.0, 500.0)],
    )

    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )

    assert metric is not None
    assert metric.straight_at_site is True
    assert metric.bend_kind == "straight"
    assert metric.curvature_radius_m is None or metric.curvature_radius_m > 5000.0


def test_incoming_and_outgoing_mountains_from_2km_circle(monkeypatch):
    # Требование: 來水 и 去水 определяются по азимутам входа и выхода из круга 2 км.
    _patch_tide(monkeypatch)
    lat, lon = 51.50, -0.10
    feature, site_xy, epsg = _make_local(
        lat,
        lon,
        [(-3000.0, 0.0), (0.0, 0.0), (3000.0, 0.0)],
    )

    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )

    assert metric is not None
    assert metric.in_mountain == geo.mountain_name(270)
    assert metric.out_mountain == geo.mountain_name(90)


def test_confluence_distance_and_mountain():
    # Требование: слияние водотоков сообщает расстояние до него и гору по азимуту.
    lat, lon = 51.50, -0.10
    horizontal, site_xy, epsg = _make_local(
        lat,
        lon,
        [(-1000.0, 500.0), (1000.0, 500.0)],
        name="A",
        osm_id=11,
    )
    vertical, _, _ = _make_local(
        lat,
        lon,
        [(0.0, -500.0), (0.0, 1500.0)],
        name="B",
        osm_id=22,
    )

    result = water.find_confluences(
        [horizontal, vertical],
        site_xy=site_xy,
        epsg=epsg,
        radius_m=8000.0,
    )

    entries = list(result.values())
    assert len(entries) == 2
    for item_list in entries:
        assert item_list
        assert item_list[0]["dist_m"] == pytest.approx(500.0, abs=2.0)
        assert item_list[0]["mountain"] == geo.mountain_name(0)


def test_loop_reports_site_inside():
    # Требование: излучина сообщает, лежит ли участок внутри петли.
    left = [(-500.0, float(y)) for y in range(-1000, 1001, 100)]
    top = [(float(x), 1000.0) for x in range(-400, 501, 100)]
    right = [(500.0, float(y)) for y in range(900, -1001, -100)]
    pts = np.array(left + top + right, dtype=float)

    loop = water._detect_loop(pts)

    assert loop is not None
    assert loop["site_inside"] is True
    assert loop["gap_m"] == pytest.approx(1000.0, abs=1.0)
    assert loop["along_m"] > 1500.0


def test_loop_ignores_close_branches_separated_by_short_length():
    # Требование: части русла считаются петлёй только при разносе по длине не меньше 1.5 км.
    up = [(0.0, float(y)) for y in range(0, 501, 50)]
    top = [(float(x), 500.0) for x in range(50, 201, 50)]
    down = [(200.0, float(y)) for y in range(450, -1, -50)]
    pts = np.array(up + top + down, dtype=float)

    assert water._detect_loop(pts) is None


def test_flow_convention_share_against_relief():
    # Требование: доля кусков OSM, нарисованных вниз по рельефу, измеряется по данным рельефа.
    epsg = geo.utm_epsg(51.50, -0.10)

    class LineGrid:
        def point_value(self, x, y):
            return -y / 1000.0

    downhill = Feature(
        1,
        "way",
        None,
        "river",
        {},
        [(-0.10, 51.49), (-0.10, 51.50)],
        False,
    )
    uphill = Feature(
        2,
        "way",
        None,
        "river",
        {},
        [(-0.10, 51.50), (-0.10, 51.49)],
        False,
    )

    share = water.flow_convention_share(
        [downhill, uphill],
        LineGrid(),
        epsg,
        min_drop_m=1.0,
    )

    assert share == pytest.approx(0.5)


def test_fetch_raw_reads_existing_cache_without_network(tmp_path, monkeypatch):
    # Требование: ответы Overpass кешируются, сеть трогается только если кеша нет.
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "osm")
    payload = {"elements": [{"type": "way", "id": 1}]}
    cache_path = water._cache_path(51.50, -0.10, 8000)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(payload))

    def fail_if_called(*args, **kwargs):
        raise AssertionError("сеть не должна вызываться при наличии кеша")

    monkeypatch.setattr(water.urllib.request, "urlopen", fail_if_called)

    result = water.fetch_raw(51.50, -0.10, 8000, allow_network=True)
    assert result == payload
>>>
<<<FILE bugs.json
{
  "test_merge_stitches_piece_at_head": "merge_by_name присоединяет следующий кусок только к концу цепочки (chain[-1]) и не проверяет её начало: кусок, точно примыкающий к началу, остаётся отдельной линией, хотя по описанию куски сшиваются по ближайшим концам при разрыве не больше max_gap_m.",
  "test_merge_ways_counts_each_piece": "В merge_by_name после разрыва больше max_gap_m новая MergedLine при завершении получает ways = len(items) - len(rest), то есть включает уже отложенные куски; для двух далёких кусков вторая линия получает ways=2 вместо 1.",
  "test_circle_crossings_handle_segment_passing_through": "_crossings_with_circle пропускает отрезок, у которого оба конца вне окружности, даже если он проходит через неё и пересекает дважды; для [(-3000,0),(3000,0)] и радиуса 2000 список пересечений пуст.",
  "test_outflow_visibility_is_measured_from_site": "measure_feature запускает _line_of_sight из np.zeros(2), тогда как grid.point_value работает в абсолютных UTM-координатах; луч начинается из (0,0) вместо координат участка, поэтому видимость ухода воды получается None или неверной."
}
>>>
