"""Проверка обещаний модуля water, не покрытых прежними тестами."""

import numpy as np
import pytest
from pyproj import Transformer

from geosite import geo, water
from geosite.water import Feature


def _feature(name, coords, *, kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def _site_xy(lat, lon, epsg):
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat), dtype=float)


def _coords_from_utm(xy, epsg):
    tr = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lon, lat = tr.transform(xy[:, 0], xy[:, 1])
    return list(zip(lon, lat))


class _FlatAroundSite:
    """Рельеф 100 м вокруг участка; вне окрестности координаты не определены."""

    def __init__(self, sx, sy):
        self.sx = sx
        self.sy = sy

    def point_value(self, x, y):
        if abs(x - self.sx) > 25000.0 or abs(y - self.sy) > 25000.0:
            return float("nan")
        return 100.0


class _SlopeEastGrid:
    """Высота линейно убывает к востоку: 5 м на 100 м."""

    def __init__(self, sx):
        self.sx = sx

    def point_value(self, x, y):
        return 100.0 - (x - self.sx) * 0.05


def test_merge_ways_count_per_line():
    # Требование: MergedLine.ways — число исходных OSM-кусков, вошедших именно в эту линию.
    a = _feature("R", [(0.0, 0.0), (0.001, 0.0)])
    b = _feature("R", [(1.0, 0.0), (1.001, 0.0)])
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    assert sorted(m.ways for m in merged) == [1, 1]


def test_merge_joins_piece_to_chain_head():
    # Требование: подряд идущие куски одной реки склеиваются по ближайшим концам,
    # если разрыв не больше max_gap_m, независимо от того, к какому концу цепи он примыкает.
    long_piece = _feature("R", [(0.0, 0.0), (0.003, 0.0)])       # около 334 м
    head_piece = _feature("R", [(-0.001, 0.0), (0.0, 0.0)])      # примыкает к началу
    merged = water.merge_by_name([long_piece, head_piece])
    assert len(merged) == 1


def test_merge_hidden_flag_per_separate_line():
    # Требование: culvert/covered/underground-вода остаётся скрытой и получает kind culvert,
    # даже если одноимённый открытый кусок той же реки лежит далеко и не склеивается с ней.
    hidden = _feature("Fleet", [(0.0, 0.0), (0.001, 0.0)],
                      tags={"waterway": "river", "tunnel": "culvert"})
    open_part = _feature("Fleet", [(1.0, 0.0), (1.001, 0.0)],
                         tags={"waterway": "river"})
    merged = water.merge_by_name([hidden, open_part])
    assert len(merged) == 2
    assert sorted(m.hidden for m in merged) == [False, True]


def test_measure_feature_outflow_visibility_from_site():
    # Требование: outflow_visible — прямая видимость по рельефу из точки участка
    # (глаз на высоте 2 м) до точки ухода воды; на ровной местности она должна быть True.
    lat, lon = 51.5138, -0.0984
    epsg = geo.utm_epsg(lat, lon)
    site = _site_xy(lat, lon, epsg)
    relative = np.array([[-10000.0, 0.0], [0.0, 0.0], [10000.0, 0.0]])
    coords = _coords_from_utm(relative + site, epsg)
    feature = _feature("Test river", coords, tags={"waterway": "river"})
    grid = _FlatAroundSite(float(site[0]), float(site[1]))

    metrics = water.measure_feature(
        feature, site_xy=site, lat=lat, lon=lon, epsg=epsg, grid=grid
    )
    assert metrics is not None
    assert metrics.water_mouth is not None
    assert metrics.outflow_visible is True


def test_measure_water_keeps_per_feature_flow_agreement():
    # Требование: flow_agree показывает совпадение направления DEM и порядка OSM
    # для данного водотока, а доля по всем кускам хранится отдельно в flow_ways_share.
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site = _site_xy(lat, lon, epsg)

    def river_coords(y, reverse):
        dx = np.linspace(-1000.0, 1000.0, 8)
        if reverse:
            dx = dx[::-1]
        pts = np.column_stack([site[0] + dx, site[1] + np.full(dx.shape, y)])
        return _coords_from_utm(pts, epsg)

    def element(oid, name, coords):
        return {
            "type": "way",
            "id": oid,
            "tags": {"waterway": "river", "name": name},
            "geometry": [{"lon": float(lo), "lat": float(la)} for lo, la in coords],
        }

    payload = {
        "elements": [
            element(1, "Agree-1", river_coords(-500.0, False)),
            element(2, "Agree-2", river_coords(500.0, False)),
            element(3, "Disagree", river_coords(0.0, True)),
        ]
    }
    grid = _SlopeEastGrid(float(site[0]))
    metrics = water.measure_water(
        lat, lon, epsg=epsg, grid=grid, site_xy=site,
        radius_m=8000, allow_network=False, payload=payload
    )
    disagree = next(m for m in metrics if m.name == "Disagree")
    assert disagree.flow_ways_share == pytest.approx(0.67)
    assert disagree.flow_agree is False


def test_measure_water_confluences_for_long_nearby_lines():
    # Требование: слияния двух разных водотоков в пределах измеряемой воды находятся
    # по пересечению их русел; близость к участку определяется по ломаной, а не только
    # по её вершинам.
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site = _site_xy(lat, lon, epsg)

    vertical = np.array([[1000.0, -5000.0], [1000.0, 5000.0]]) + site
    horizontal = np.array([[-5000.0, 0.0], [5000.0, 0.0]]) + site
    coords_v = _coords_from_utm(vertical, epsg)
    coords_h = _coords_from_utm(horizontal, epsg)

    def element(oid, name, coords):
        return {
            "type": "way",
            "id": oid,
            "tags": {"waterway": "river", "name": name},
            "geometry": [{"lon": float(lo), "lat": float(la)} for lo, la in coords],
        }

    payload = {
        "elements": [
            element(11, "A", coords_v),
            element(22, "B", coords_h),
        ]
    }
    metrics = water.measure_water(
        lat, lon, epsg=epsg, grid=None, site_xy=site,
        radius_m=8000, allow_network=False, payload=payload
    )
    by_name = {m.name: m for m in metrics}
    assert "A" in by_name and "B" in by_name
    assert by_name["A"].confluences
    assert any(c["dist_m"] == pytest.approx(1000.0, abs=5.0)
               for c in by_name["A"].confluences)
