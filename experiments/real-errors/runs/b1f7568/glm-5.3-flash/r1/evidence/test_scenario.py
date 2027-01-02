"""Свои входы: только вызовы кода, без assert. Детали пишет provers.py."""

from __future__ import annotations

import numpy as np
import pytest

from geosite import geo, water


M_PER_DEG_LAT = 111132.0
M_PER_DEG_LON = 69813.0   # на широте 51°


def test_mountain_bounds_all():
    for m in geo.MOUNTAINS:
        geo.mountain_bounds(m)


def test_loop_confidence_bands():
    water.loop_confidence(ratio=3.0, turn_deg=180.0, area_k=0.05)      # worst 0 → low
    water.loop_confidence(ratio=3.4, turn_deg=200.0, area_k=0.06)      # worst ~0.133 → medium
    water.loop_confidence(ratio=6.0, turn_deg=360.0, area_k=0.5)       # worst ≥ 0.3 → high
    water.loop_confidence(ratio=3.05, turn_deg=185.0, area_k=0.052)    # Темза Сити → low


def _grid(z):
    from affine import Affine
    from geosite.dem import DemGrid
    n = z.shape[0]
    res = 50.0
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _center(g):
    return np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])


def test_mouth_v_valley_30():
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, _ = np.meshgrid(xs, xs)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g))


def test_mouth_flat_valley():
    n = 141
    g = _grid(np.full((n, n), 100.0))
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g))


def test_mouth_one_side_capped():
    # левый борт крутой (подъём найден в пределах 3 км), правый — плоский до предела
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, _ = np.meshgrid(xs, xs)
    z = 100.0 + np.where(xx < 0, np.abs(xx) * np.tan(np.radians(30.0)), 0.0)
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g))


def test_mouth_enclosure_bands():
    n = 141
    xs = (np.arange(n) + 0.5) * 50.0 - n * 25.0
    xx, _ = np.meshgrid(xs, xs)
    # пологие борта: подъём 20 м на ~1.8 км, enclosure < 0.05 → low
    z = 100.0 + np.abs(xx) * 0.011
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g))
    # крутые борта: enclosure ≥ 0.2 → high
    z = 100.0 + np.abs(xx) * np.tan(np.radians(45.0))
    g = _grid(z)
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(g))


def _feature(osm_id, name, coords, kind="river", tags=None, hidden_share=0.0):
    f = water.Feature(osm_id, "way", name, kind, tags or {"waterway": "river"}, coords, False)
    f.key = f"osm-{name.lower()}-{kind}"
    f.hidden_share = hidden_share
    return f


def test_same_mountain_outside_circle():
    # русло в 2.1–2.4 км к востоку: в круг 2 км не заходит, вход и выход — гора 卯
    coords = [(0.03, 51.0), (0.035, 51.0)]
    f = _feature(3, "Far", coords)
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    water.measure_feature(f, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)


def test_same_mountain_short_piece():
    # хорда у верха круга 2 км: длина внутри ~400 м < 500, вход и выход — гора 子
    lat = 51.0 + 1990.0 / M_PER_DEG_LAT
    coords = [(-0.03, lat), (0.03, lat)]
    f = _feature(2, "Short", coords)
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    water.measure_feature(f, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)


def test_same_mountain_tangent():
    # русло заходит в круг 2 км у азимута +5° (гора 子), идёт через центр и выходит
    # у азимута −5° (тоже 子): угол между входом и выходом ~10° < 30°, длина внутри > 500 м
    dlon = lambda m: m / M_PER_DEG_LON
    dlat = lambda m: m / M_PER_DEG_LAT
    coords = [
        (-dlon(3000), 51.0 + dlat(4000)),        # снаружи, северо-запад
        (dlon(174), 51.0 + dlat(1992)),          # вход в круг, азимут ~+5° (子)
        (0.0, 51.0 + dlat(1000)),
        (0.0, 51.0),                             # под участком
        (0.0, 51.0 + dlat(1000)),
        (-dlon(174), 51.0 + dlat(1992)),         # выход из круга, азимут ~−5° (子)
        (dlon(3000), 51.0 + dlat(4000)),         # снаружи, северо-восток
    ]
    f = _feature(4, "Tan", coords)
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    water.measure_feature(f, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)


def test_culvert_rules():
    coords = [(-0.100 + 0.0004 * i, 51.5004) for i in range(8)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    buried = water.MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                              hidden_share=0.95, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    mixed = water.MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1, tags={"waterway": "river", "tunnel": "culvert"})
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    canal = water.MergedLine("osm-canal", "Canal", "canal", coords, 1, False, 0.0,
                             tags={"waterway": "canal"})
    water.measure_feature(canal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)
    tidal = water.MergedLine("osm-tidal", "T", "river", coords, 1, False, 0.0,
                             tags={"waterway": "river", "tidal": "yes"})
    water.measure_feature(tidal, site_xy=site, lat=51.500, lon=-0.100, epsg=32630, grid=None)


def test_merge_alias_and_kind():
    a = water.Feature(11, "way", "River Loddon", "river", {"waterway": "river"},
                      [(0.000, 51.0), (0.0005, 51.0)], False)
    a.key = "osm-a-river"
    b = water.Feature(12, "way", "The Loddon", "stream", {"waterway": "stream"},
                      [(0.0006, 51.0), (0.001, 51.0)], False)
    b.key = "osm-b-river"
    water.merge_by_name([a, b])
    big = water.Feature(13, "way", "Волга", "stream", {"waterway": "stream"},
                        [(0.000 + i * 0.001, 51.5) for i in range(30)], False)
    big.key = "osm-big-river"
    part = water.Feature(14, "way", "Волга", "river", {"waterway": "river"},
                         [(0.035, 51.5), (0.040, 51.5)], False)
    part.key = "osm-part-river"
    water.merge_by_name([big, part])
    c1 = water.Feature(15, "way", "R", "river", {"waterway": "river"},
                       [(0.0, 51.0), (0.001, 51.0)], False)
    c2 = water.Feature(16, "way", "R", "river", {"waterway": "river"},
                       [(0.03, 51.0), (0.031, 51.0)], False)
    c1.key = c2.key = "osm-c-river"
    water.merge_by_name([c1, c2])


def test_one_entry_main_channel():
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)], 5, False, 0.0,
                            uid="a", tags={})
    stub = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.00020, 51.0002), (-0.00020, 51.0010)], 1, False, 0.0,
                            uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630,
                              _inputs=[m_stub, m_main])


def test_tidal_no_wide_payload():
    coords = [(0.030, 51.0), (0.035, 51.0)]
    f = _feature(21, "River Known", coords)
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    metric = water.measure_feature(f, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    metric.tidal = None
    metric.tidal_source = None
    water._resolve_tidal_by_reach([metric], 51.0, 0.0, epsg=32630, site_xy=site,
                                  radius_m=8000, wide_payload=None, allow_network=False)


def test_confluence_cases():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)

    def make(name, coords, osm_id, kind="river"):
        f = water.Feature(osm_id, "way", name, kind, {"waterway": "river"}, coords, False)
        f.key = f"osm-{name.lower()}-{kind}"
        return f

    # куски одной реки — слияния нет
    site = np.array(tr.transform(0.0, 51.0))
    n1 = make("R", [(0.000, 51.002), (0.010, 51.002)], 1)
    n2 = make("R", [(0.000, 50.998), (0.010, 50.998)], 2)
    n1.uid, n2.uid = "r-n", "r-s"
    water.find_confluences([n1, n2], site_xy=site, epsg=32630, radius_m=8000)

    # пересечение разных рек
    site = np.array(tr.transform(-0.0975, 51.50))
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], 11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], 22)
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)

    # зигзаг: два пересечения
    site = np.array(tr.transform(-0.10, 51.50))
    a = make("A", [(-0.11, 51.50), (-0.09, 51.50)], 31)
    b = make("B", [(-0.105, 51.494), (-0.095, 51.506), (-0.093, 51.494)], 32)
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)


def test_axis_model():
    from geosite.cli import _model_facing
    sectors = []
    for name in geo.MOUNTAINS:
        rings = [{"max_rel_elev_m": 120.0 if name == "午" else 5.0}] * 3
        sectors.append({"mountain": name, "rings": rings})
    _model_facing({"sectors": sectors})


def test_trim_water_thresholds():
    from geosite.pack import trim_water
    from geosite.water import WaterMetrics

    def metric(name, kind, nearest, coords, confs=None):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=None, confluences=confs or [],
            water_mouth=None, outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
            flow_agree=None, flow_chosen=None, flow_rule=None, flow_confidence=None,
            dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
            tidal=None, tidal_source=None, source="osm",
            coords=coords)

    objs = [
        metric("NearRiver", "river", 2900.0, [(0.0, 51.0), (0.001, 51.0)]),
        metric("FarRiver", "river", 3100.0, [(0.03, 51.0), (0.031, 51.0)]),
        metric("MidDock", "dock", 1800.0, [(0.0, 51.0), (0.001, 51.0)]),
        metric("MidStream", "stream", 1500.0, [(0.0, 51.0), (0.001, 51.0)]),
    ]
    trim_water(objs)
