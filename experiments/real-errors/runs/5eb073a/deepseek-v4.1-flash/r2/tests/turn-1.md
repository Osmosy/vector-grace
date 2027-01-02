<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 78832, "completion_tokens": 46912, "total_tokens": 125744, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 42770}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03993437, "allowance": 0.02396062, "tokens": {"input": 78576, "output": 46912, "reasoning": 42770, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import geo, water
from geosite.water import Feature


def _utm_site(lat: float, lon: float, epsg: int) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y], dtype=float)


def _lonlat_coords(points_utm, epsg: int) -> list[tuple[float, float]]:
    tr = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    out: list[tuple[float, float]] = []
    for x, y in points_utm:
        lon, lat = tr.transform(float(x), float(y))
        out.append((lon, lat))
    return out


def _make_feature(
    coords,
    *,
    name: str = "Test River",
    kind: str = "river",
    osm_id: int = 1,
    tags: dict | None = None,
    geom: str = "line",
    holes: list | None = None,
    closed: bool = False,
) -> Feature:
    return Feature(
        osm_id=osm_id,
        osm_type="way",
        name=name,
        kind=kind,
        tags=dict(tags or {}),
        coords=list(coords),
        closed=closed,
        geom=geom,
        holes=list(holes or []),
    )


def test_coast_distance_uses_segment_not_vertices():
    # Требование: приливность определяется по расстоянию до береговой линии; вода ближе 1 км
    # к берегу должна иметь расстояние до берега меньше 1 км, а не до отдельных узлов линии.
    coast = [[(-0.2, 51.5), (0.0, 51.5)]]
    water_points = [(-0.1, 51.499)]  # примерно 111 м к югу от середины отрезка берега

    dist = water._coast_distance_m(coast, water_points)

    assert dist is not None
    assert dist < 1000.0, (
        f"до отрезка берега около 111 м, а измерено {dist:.0f} м: "
        "учитываются только вершины, а не геометрия береговой линии"
    )


def test_crossings_circle_counts_segment_through_circle():
    # Требование: пересечения русла с кругом 2 км задают вход и выход воды. Отрезок,
    # проходящий через круг, обязан дать две точки пересечения, даже если оба его конца снаружи.
    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)

    crosses = water._crossings_with_circle(pts, 2000.0)

    assert len(crosses) == 2, (
        f"отрезок от -3 до +3 км проходит через круг радиусом 2 км, "
        f"но найдено пересечений: {len(crosses)}"
    )
    xs = sorted(float(p[0]) for p in crosses)
    assert abs(xs[0] + 2000.0) < 1.0
    assert abs(xs[1] - 2000.0) < 1.0


def test_clip_near_keeps_segment_crossing_window():
    # Требование: русло перед измерением режется окном вокруг участка; часть линии,
    # проходящая через окно, должна сохраняться, даже если её вершины лежат за границей окна.
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)

    pieces = water.clip_near(pts, 12000.0)

    assert len(pieces) == 1, (
        f"отрезок пересекает окно 12 км, но после обрезки получено частей: {len(pieces)}"
    )
    first, last = pieces[0][0], pieces[0][-1]
    assert abs(float(np.hypot(*first)) - 12000.0) < 5.0
    assert abs(float(np.hypot(*last)) - 12000.0) < 5.0


def test_length_2km_is_actual_inside_length():
    # Требование: length_2km_m — длина русла внутри круга 2 км (основание I-07),
    # а не сумма отрезков, у которых внутри круга оказалась середина.
    epsg = 32631
    site_xy = _utm_site(0.0, 3.0, epsg)

    # Одна прямая: от -5 км до +0.6 км. Внутри круга 2 км лежит участок от -2 до +0.6 км,
    # то есть 2.6 км. Середина всего отрезка — в -2.2 км, вне круга.
    coords = _lonlat_coords(
        [
            site_xy + np.array([-5000.0, 0.0]),
            site_xy + np.array([600.0, 0.0]),
        ],
        epsg,
    )

    length_m = water._coverage_m(coords, site_xy, epsg, 2000.0)

    assert 2300.0 <= length_m <= 2900.0, (
        f"внутри круга 2 км должно быть около 2600 м русла, получено {length_m:.1f} м"
    )


def test_nearest_azimuth_uses_projected_nearest_point():
    # Требование: ближайшая точка воды и её гора/азимут определяются по ближайшей точке
    # ломаной русла, а не по началу ближайшего отрезка.
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _utm_site(lat, lon, epsg)

    # Горизонтальный отрезок южнее участка. Ближайшая точка — (0, -1000), юг.
    coords = _lonlat_coords(
        [
            site_xy + np.array([-1000.0, -1000.0]),
            site_xy + np.array([1000.0, -1000.0]),
        ],
        epsg,
    )
    feature = _make_feature(coords, name="Straight River", osm_id=11)

    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        crs=epsg,
        grid=None,
    )

    assert metric is not None
    convergence = geo.convergence_deg(lat, lon, epsg)
    expected = geo.azimuth_xy(0.0, -1000.0, convergence)
    delta = abs(((metric.nearest_azimuth_deg - expected + 180.0) % 360.0) - 180.0)

    assert delta < 2.0, (
        f"ближайшая точка лежит на юге (ожидался азимут {expected:.1f}°), "
        f"а записан {metric.nearest_azimuth_deg:.1f}°: взят конец отрезка, а не проекция"
    )


def test_waterbody_site_inside_respects_island_hole():
    # Требование: остров внутри озера — суша; участок внутри дыры мультиполигона
    # не должен считаться находящимся внутри водоёма.
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _utm_site(lat, lon, epsg)

    outer_rel = [
        (-1000.0, -1000.0),
        (1000.0, -1000.0),
        (1000.0, 1000.0),
        (-1000.0, 1000.0),
        (-1000.0, -1000.0),
    ]
    hole_rel = [
        (-100.0, -100.0),
        (100.0, -100.0),
        (100.0, 100.0),
        (-100.0, 100.0),
        (-100.0, -100.0),
    ]
    outer = _lonlat_coords([site_xy + np.array(p) for p in outer_rel], epsg)
    hole = _lonlat_coords([site_xy + np.array(p) for p in hole_rel], epsg)

    lake = _make_feature(
        outer,
        name="Lake with Island",
        kind="lake",
        osm_id=21,
        geom="area",
        holes=[hole],
        closed=True,
    )

    metric = water.measure_feature(
        lake,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        crs=epsg,
        grid=None,
    )

    assert metric is not None
    assert metric.site_inside is False, (
        "участок находится внутри острова-дыры, то есть на суше, "
        "но site_inside выставлен в True"
    )


def test_waterbody_links_does_not_count_entering_island_hole():
    # Требование: русло входит в водоём только концом внутри водной площади;
    # конец на острове внутри дыры водоёма входом в воду не является.
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _utm_site(lat, lon, epsg)

    outer_rel = [
        (-1000.0, -1000.0),
        (1000.0, -1000.0),
        (1000.0, 1000.0),
        (-1000.0, 1000.0),
        (-1000.0, -1000.0),
    ]
    hole_rel = [
        (-400.0, -400.0),
        (400.0, -400.0),
        (400.0, 400.0),
        (-400.0, 400.0),
        (-400.0, -400.0),
    ]
    outer = _lonlat_coords([site_xy + np.array(p) for p in outer_rel], epsg)
    hole = _lonlat_coords([site_xy + np.array(p) for p in hole_rel], epsg)

    pond = _make_feature(
        outer,
        name="Pond",
        kind="lake",
        osm_id=31,
        geom="area",
        holes=[hole],
        closed=True,
    )
    stream_coords = _lonlat_coords(
        [
            site_xy + np.array([-1500.0, 0.0]),
            site_xy + np.array([0.0, 0.0]),
        ],
        epsg,
    )
    stream = _make_feature(
        stream_coords,
        name="Stream",
        kind="river",
        osm_id=32,
        geom="line",
    )

    links = water.find_waterbody_links(
        [pond, stream],
        site_xy=site_xy,
        crs=epsg,
        radius_m=8000.0,
    )

    assert not any(links.values()), (
        "конец русла лежит на острове-дыре, а не в воде, "
        f"но засчитан вход в водоём: {links}"
    )


def test_tidal_does_not_fall_back_to_farther_tagged_piece():
    # Требование: приливность и теги берутся у куска реки, ближайшего к участку;
    # если ближайший кусок без тега, более дальний кусок с tidal=yes не должен решать за него.
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _utm_site(lat, lon, epsg)
    name = "Zz Unknown Synthetic River 98765"

    near_way = {
        "type": "way",
        "id": 1,
        "tags": {"waterway": "river", "name": name},
        "geometry": [
            {"lon": -0.1000, "lat": 51.5},
            {"lon": -0.0990, "lat": 51.5},
        ],
    }
    far_way = {
        "type": "way",
        "id": 2,
        "tags": {"waterway": "river", "name": name, "tidal": "yes"},
        "geometry": [
            {"lon": -0.0990, "lat": 51.5},
            {"lon": -0.0600, "lat": 51.5},
        ],
    }
    payload = {"elements": [near_way, far_way]}

    metrics = water.measure_water(
        lat,
        lon,
        crs=epsg,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )
    river = next(m for m in metrics if m.name == name)

    assert river.tidal is None, (
        f"ближайший кусок реки без тега tidal, но получено tidal={river.tidal!r}: "
        "использован тег более дальнего куска"
    )


def test_outflow_visibility_starts_from_site_not_grid_origin():
    # Требование: видимость ухода воды считается по прямой видимости из точки участка
    # с глазом 2 м до точки выхода воды. На плоской местности выход должен быть виден.
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _utm_site(lat, lon, epsg)

    # Линия начинается внутри участка и уходит за круг 8 км на восток.
    coords = _lonlat_coords(
        [
            site_xy + np.array([-1000.0, 0.0]),
            site_xy + np.array([10000.0, 0.0]),
        ],
        epsg,
    )
    feature = _make_feature(coords, name="Outflow Test River", osm_id=41)

    class FlatGrid:
        def point_value(self, x, y):
            # Настоящая UTM-сетка вокруг участка не содержит начало координат (0, 0):
            # для неё это вне сетки, как и вернул бы DemGrid.
            if abs(float(x)) < 1e-6 and abs(float(y)) < 1e-6:
                return float("nan")
            return 100.0

    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        crs=epsg,
        grid=FlatGrid(),
    )

    assert metric is not None
    assert metric.water_mouth is not None, "на ровной местности водные врата должны быть рассчитаны"
    assert metric.outflow_visible is True, (
        f"на плоской местности выход воды должен быть виден, получено {metric.outflow_visible!r}: "
        "прямая видимости начинается из (0, 0), а не из координат участка"
    )
<<<FILE bugs.json
{
  "test_coast_distance_uses_segment_not_vertices": "_coast_distance_m измеряет расстояние только до выбранных вершин линии берега, а не до её отрезков: берег в ~100 м между двумя далёкими узлами считается удалённым на ~7 км, поэтому приливность по берегу не определяется.",
  "test_crossings_circle_counts_segment_through_circle": "_crossings_with_circle пропускает отрезок, оба конца которого находятся вне окружности, даже если отрезок проходит через круг: вместо двух пересечений возвращается ноль.",
  "test_clip_near_keeps_segment_crossing_window": "clip_near не сохраняет часть отрезка, пересекающего окно, если обе его вершины лежат вне окна: такой участок русла полностью выбрасывается.",
  "test_length_2km_is_actual_inside_length": "_coverage_m (и поле length_2km_m) относит отрезок целиком только по его середине: 2600 м русла внутри круга 2 км при середине снаружи дают 0.",
  "test_nearest_azimuth_uses_projected_nearest_point": "measure_feature берёт для nearest_azimuth_deg/nearest_mountain начало ближайшего отрезка, а не проекцию участка на отрезок; азимут ближайшей точки воды может отличаться на десятки градусов.",
  "test_waterbody_site_inside_respects_island_hole": "_measure_waterbody считает site_inside только по внешнему кольцу и игнорирует дыры мультиполигона: участок на острове внутри озера получает site_inside=True.",
  "test_waterbody_links_does_not_count_entering_island_hole": "find_waterbody_links строит Polygon без дыр, поэтому конец русла на острове внутри водоёма ошибочно считается входом в воду.",
  "test_tidal_does_not_fall_back_to_farther_tagged_piece": "_resolve_tidal_by_tags выбирает ближайший кусок с тегом tidal среди всех кусков, даже если более близкий к участку кусок тега не имеет; это противоречит правилу брать теги у ближайшего куска.",
  "test_outflow_visibility_starts_from_site_not_grid_origin": "measure_feature передаёт в _line_of_sight начало (0, 0) вместо абсолютных координат участка site_xy; в обычной UTM-сетке это вне сетки, и outflow_visible становится None вместо результата видимости."
}
>>>
