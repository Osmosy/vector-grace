"""Сценарные вызовы geosite.islands.islands: только вызывают код, без assert."""

from geosite import islands as isl
from geosite.water import Feature

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _band(x0, y0, x1, y1):
    lon0, lon1 = x0 / M_PER_DEG_LON, x1 / M_PER_DEG_LON
    lat0, lat1 = y0 / M_PER_DEG_LAT, y1 / M_PER_DEG_LAT
    return Feature(osm_id=1, osm_type="way", name=None, kind="lake", coords=[
        (lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0),
    ], closed=True, geom="area")


def _frame(gap_right=False):
    out = [_band(-900, 500, 900, 900), _band(-900, -900, 900, -500),
           _band(-900, -900, -500, 900)]
    if not gap_right:
        out.append(_band(500, -900, 900, 900))
    return out


def test_scenario_ring_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_peninsula():
    isl.islands(_frame(gap_right=True), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_two_islands():
    water = _frame()
    water.append(_band(-40, -900, 40, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_narrow_canal():
    water = _frame()
    water.append(_band(-6, -900, 6, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0, cell_m=10.0)


def test_scenario_wide_channel():
    water = _frame()
    water.append(_band(-200, -900, 200, 900))  # канал ~400 м
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_elongated_island():
    water = [_band(-1700, 150, 1700, 900), _band(-1700, -900, 1700, -150),
             _band(-1700, -900, -1500, 900), _band(1500, -900, 1700, 900)]
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_no_water():
    isl.islands([], lat=0.0, lon=0.0, crs=32631, radius_m=1000.0)


def test_scenario_named_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0,
                names={"0.0,0.0": "Тестовый"})
