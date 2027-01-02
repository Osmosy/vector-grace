<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 17852, "completion_tokens": 28499, "total_tokens": 46351, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 13568, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 24587, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03556541, "allowance": 0.02133924, "tokens": {"input": 4284, "output": 28499, "reasoning": 24587, "cache_read": 13568, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модуля water.py по документации и смысловым полям."""

import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import geo, water
from geosite.water import Feature


def _make_feature(name, coords, *, kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, list(coords), False)


def _site_context(lat=51.5, lon=-0.1):
    epsg = geo.utm_epsg(lat, lon)
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(to_utm.transform(lon, lat), dtype=float)
    return lat, lon, epsg, site_xy


def _coords_from_offsets(site_xy, offsets, epsg):
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    xs = [site_xy[0] + dx for dx, _ in offsets]
    ys = [site_xy[1] + dy for _, dy in offsets]
    lons, lats = inv.transform(xs, ys)
    return list(zip(lons, lats))


def test_merge_stitches_contiguous_pieces_on_both_ends():
    # Требование: подряд идущие куски одной реки сшиваются по ближайшим концам,
    # независимо от того, к началу или к концу уже собранной линии примыкает кусок.
    mid = _make_feature(
        "R",
        [(0.0, 0.0), (0.0015, 0.0), (0.003, 0.0)],
        osm_id=1,
    )
    east = _make_feature(
        "R",
        [(0.003, 0.0), (0.006, 0.0)],
        osm_id=2,
    )
    west = _make_feature(
        "R",
        [(-0.003, 0.0), (0.0, 0.0)],
        osm_id=3,
    )

    merged = water.merge_by_name([mid, east, west], max_gap_m=30.0)
    assert len(merged) == 1


def test_merge_ways_count_for_each_resulting_line():
    # Требование: поле ways каждой собранной линии сообщает число вошедших в неё кусков.
    a = _make_feature("R", [(-0.10, 0.0), (-0.099, 0.0)], osm_id=1)
    b = _make_feature("R", [(0.05, 0.0), (0.051, 0.0)], osm_id=2)

    merged = water.merge_by_name([a, b], max_gap_m=30.0)
    assert len(merged) == 2
    assert sorted(m.ways for m in merged) == [1, 1]


def test_merge_preserves_hidden_flag_of_split_piece():
    # Требование: кусок с culvert/covered/underground остаётся скрытой водой;
    # разбиение одноимённой реки на отдельные линии не должно стирать признак у скрытого куска.
    hidden = _make_feature(
        "R",
        [(-0.10, 0.0), (-0.099, 0.0)],
        tags={"tunnel": "culvert"},
        osm_id=1,
    )
    visible = _make_feature(
        "R",
        [(0.10, 0.0), (0.101, 0.0)],
        osm_id=2,
    )

    merged = water.merge_by_name([hidden, visible], max_gap_m=30.0)
    assert {m.hidden for m in merged} == {False, True}


def test_nearest_distance_is_measured_to_segment_not_endpoint():
    # Требование: ближайшее расстояние воды — расстояние до ломаной русла, а не до её вершин.
    lat, lon, epsg, site_xy = _site_context()
    coords = _coords_from_offsets(site_xy, [(-500.0, 400.0), (500.0, 400.0)], epsg)
    feature = _make_feature("R", coords)

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None
    )
    assert metric is not None
    assert metric.nearest_m == pytest.approx(400.0, abs=1.0)


def test_hidden_feature_kind_is_reported_as_culvert():
    # Требование: вода с признаком culvert/covered/underground видна пользователю как kind: culvert.
    lat, lon, epsg, site_xy = _site_context()
    coords = _coords_from_offsets(site_xy, [(-100.0, 0.0), (100.0, 0.0)], epsg)
    feature = _make_feature("R", coords, tags={"tunnel": "culvert"})

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None
    )
    assert metric is not None
    assert metric.kind == "culvert"


def test_straight_section_at_site_when_curvature_is_not_below_five_km():
    # Требование: прямой участок у участка определяется как радиус кривизны больше 5 км
    # (прямая линия имеет бесконечный радиус) и вода находится в пределах 2 км.
    lat, lon, epsg, site_xy = _site_context()
    coords = _coords_from_offsets(
        site_xy,
        [(-1500.0, 300.0), (0.0, 300.0), (1500.0, 300.0)],
        epsg,
    )
    feature = _make_feature("R", coords)

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None
    )
    assert metric is not None
    assert metric.straight_at_site is True


def test_loop_reports_whether_site_is_inside():
    # Требование: измерение излучины сообщает, лежит ли участок внутри найденной петли.
    left = np.column_stack(
        [np.full(41, -200.0), np.linspace(1000.0, -3000.0, 41)]
    )
    bottom = np.column_stack(
        [np.arange(-150.0, 201.0, 50.0), np.full(8, -3000.0)]
    )
    right = np.column_stack(
        [np.full(40, 200.0), np.arange(-2900.0, 1001.0, 100.0)]
    )
    pts = np.vstack([left, bottom, right])

    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["site_inside"] is True


def test_water_mouth_reports_width_banks_and_closure_index():
    # Требование: водные врата содержат ширину долины поперёк течения, высоты бортов
    # и closure_index = 1 - ширина / 4 км.
    class ValleyGrid:
        def point_value(self, x, y):
            return 0.2 * abs(x - 500000.0)

    site_xy = np.array([500000.0, 5000000.0])
    mouth = water._water_mouth(
        ValleyGrid(),
        exit_pt=np.array([0.0, 8000.0]),
        flow_pt=np.array([0.0, 7000.0]),
        site_xy=site_xy,
    )
    assert mouth is not None
    assert mouth["width_m"] == pytest.approx(300.0, abs=0.1)
    assert mouth["left_hill_m"] == pytest.approx(30.0, abs=0.1)
    assert mouth["right_hill_m"] == pytest.approx(30.0, abs=0.1)
    assert mouth["closure_index"] == pytest.approx(0.925, abs=0.01)


def test_entry_exit_uses_circle_intersections():
    # Требование: 來水 / 去水 — азимуты точек входа и выхода русла из круга 2 км.
    # Отрезок может пересекать круг, даже если обе его вершины лежат вне круга.
    lat, lon, epsg, site_xy = _site_context()
    coords = _coords_from_offsets(
        site_xy,
        [(-3000.0, 1500.0), (3000.0, 1500.0)],
        epsg,
    )
    feature = _make_feature("R", coords)

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None
    )
    assert metric is not None

    half_x = math.sqrt(2000.0 ** 2 - 1500.0 ** 2)
    expected_in = geo.mountain_name(
        geo.normalize_deg(math.degrees(math.atan2(-half_x, 1500.0)))
    )
    expected_out = geo.mountain_name(
        geo.normalize_deg(math.degrees(math.atan2(half_x, 1500.0)))
    )
    assert metric.in_mountain == expected_in
    assert metric.out_mountain == expected_out


def test_outflow_visibility_uses_site_as_start():
    # Требование: видимость ухода воды — прямая видимость по рельефу из точки участка
    # с глазом 2 м до точки выхода воды из круга 8 км.
    lat, lon, epsg, site_xy = _site_context()

    class FlatNearSiteGrid:
        def __init__(self, site):
            self.site = site

        def point_value(self, x, y):
            if math.hypot(x - self.site[0], y - self.site[1]) <= 12000.0:
                return 10.0
            return float("nan")

    coords = _coords_from_offsets(site_xy, [(0.0, 100.0), (0.0, 8001.0)], epsg)
    feature = _make_feature("R", coords)
    grid = FlatNearSiteGrid(site_xy)

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=grid
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_flow_convention_share_is_calculated_per_watercourse():
    # Требование: доля кусков, где порядок отрисовки OSM идёт вниз по рельефу,
    # измеряется по каждой воде, а не одной общей долей для всех водотоков.
    lat, lon, epsg, site_xy = _site_context()

    class OppositeFlowGrid:
        def __init__(self, site):
            self.site = site

        def point_value(self, x, y):
            dx = x - self.site[0]
            dy = y - self.site[1]
            if dy > 500.0:
                return 1000.0 - dx
            if dy < -500.0:
                return 1000.0 + dx
            return 1000.0

    def way(osm_id, name, offsets):
        coords = _coords_from_offsets(site_xy, offsets, epsg)
        return {
            "type": "way",
            "id": osm_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": [{"lon": x, "lat": y} for x, y in coords],
        }

    payload = {
        "elements": [
            way(1, "A", [(-500.0, 1000.0), (500.0, 1000.0)]),
            way(2, "B", [(-500.0, -1000.0), (500.0, -1000.0)]),
        ]
    }

    metrics = water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=OppositeFlowGrid(site_xy),
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
    )
    by_name = {m.name: m for m in metrics}
    assert len(by_name) == 2
    assert by_name["A"].flow_ways_share == pytest.approx(1.0, abs=0.01)
    assert by_name["B"].flow_ways_share == pytest.approx(0.0, abs=0.01)


def test_water_mouth_is_perpendicular_to_exit_tangent():
    # Требование: ширина долины в водных вратах измеряется поперёк течения
    # в точке выхода воды, то есть перпендикулярно локальной касательной русла на выходе.
    lat, lon, epsg, site_xy = _site_context()

    class StepValleyGrid:
        def __init__(self, exit_y):
            self.exit_y = exit_y

        def point_value(self, x, y):
            return 25.0 if abs(y - self.exit_y) >= 100.0 else 0.0

    # Последний отрезок русла на выходе горизонтальный, поэтому долина должна
    # измеряться в вертикальном (север-юг) направлении.
    coords = _coords_from_offsets(
        site_xy,
        [
            (0.0, 3000.0),
            (0.0, 1000.0),
            (-60.0, 7999.5),
            (300.0, 7999.5),
        ],
        epsg,
    )
    feature = _make_feature("R", coords)
    grid = StepValleyGrid(site_xy[1] + 7999.5)

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=grid
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.water_mouth["width_m"] < 1000.0
>>>

<<<FILE bugs.json
{
  "test_merge_stitches_contiguous_pieces_on_both_ends": "merge_by_name наращивает цепочку только с хвоста и не проверяет её начало; если самый длинный стартовый кусок находится в середине реки, примыкающий к началу кусок остаётся отдельной линией.",
  "test_merge_ways_count_for_each_resulting_line": "После разрыва группы поле ways у следующих линий считается как len(items) - len(rest) без учёта уже выданных линий, поэтому одиночный кусок после разрыва получает завышенное число ways.",
  "test_merge_preserves_hidden_flag_of_split_piece": "Признак hidden вычисляется через all() по всей группе одинакового имени до разбиения на отдельные линии; при смеси открытого и culvert-кусков скрытая часть теряет hidden.",
  "test_entry_exit_uses_circle_intersections": "_crossings_with_circle пропускает отрезок, у которого обе вершины вне окружности, хотя отрезок проходит через неё; в результате берутся концы ломаной вместо точек входа и выхода из круга 2 км.",
  "test_outflow_visibility_uses_site_as_start": "measure_feature вызывает _line_of_sight с началом np.zeros(2), хотя grid работает в абсолютных UTM-координатах; проверяется линия из (0,0), а не из точки участка, поэтому видимость может стать None.",
  "test_flow_convention_share_is_calculated_per_watercourse": "measure_water считает flow_convention_share один раз по всем features и присваивает одно и то же значение flow_ways_share каждому водотоку, хотя обещана доля по каждой воде.",
  "test_water_mouth_is_perpendicular_to_exit_tangent": "_water_mouth получает flow_pt как ближайшую к участку точку русла, а не локальное направление в точке выхода; перпендикуляр строится к хорде от этой точки, а не к касательной русла на выходе."
}
>>>
