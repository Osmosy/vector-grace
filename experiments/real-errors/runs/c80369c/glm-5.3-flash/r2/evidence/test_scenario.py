"""Сценарные вызовы geosite.water на синтетических данных; только вызовы, без assert."""
import math

import numpy as np

from geosite import water
from geosite.water import Feature, MergedLine


def _feat(name, coords, kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def _site_xy(lat, lon, epsg):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def _deg(dx_m, dy_m, lat=51.5):
    return (dx_m / (111320.0 * math.cos(math.radians(lat))), dy_m / 111320.0)


def _make_payload(features):
    els = []
    for i, (name, coords, kind, tags) in enumerate(features):
        els.append({
            "type": "way", "id": 1000 + i,
            "tags": {"name": name, "waterway": kind, **(tags or {})},
            "geometry": [{"lon": c[0], "lat": c[1]} for c in coords],
        })
    return {"elements": els}


def test_scenario_near_far_straight_arc_hidden_ns_loop():
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _site_xy(lat, lon, epsg)

    dlon, _ = _deg(500.0, 0.0, lat)
    near = [(lon + dlon, lat - 0.02), (lon + dlon, lat + 0.02)]

    dlon_far, _ = _deg(9000.0, 0.0, lat)
    far = [(lon + dlon_far, lat - 0.01), (lon + dlon_far, lat + 0.01)]

    dlon_s, _ = _deg(300.0, 0.0, lat)
    straight = [(lon + dlon_s, lat - 0.015), (lon + dlon_s, lat + 0.015)]

    arc = []
    for ang in np.linspace(-80.0, 80.0, 41):
        dx_m, dy_m = 1000.0 * math.cos(math.radians(ang)), 1000.0 * math.sin(math.radians(ang))
        adlon, adlat = _deg(dx_m, dy_m, lat)
        arc.append((lon + adlon, lat + adlat))

    dlon_h, _ = _deg(400.0, 0.0, lat)
    hidden = [(lon + dlon_h, lat - 0.01), (lon + dlon_h, lat + 0.01)]

    ns = [(lon, lat - 0.03), (lon, lat + 0.03)]

    loop = []
    for ang in np.linspace(0.0, 2 * math.pi, 73):
        adlon, adlat = _deg(1000.0 * math.cos(ang), 1000.0 * math.sin(ang), lat)
        loop.append((lon + adlon, lat + adlat))
    loop.append(loop[0])

    payload = _make_payload([
        ("River Near", near, "river", None),
        ("River Far", far, "river", None),
        ("River Straight", straight, "river", None),
        ("River Arc", arc, "river", None),
        ("Hidden River", hidden, "river", {"tunnel": "culvert"}),
        ("River NS", ns, "river", None),
        ("River Loop", loop, "river", None),
    ])
    water.measure_water(lat, lon, epsg=epsg, grid=None, site_xy=site_xy,
                        payload=payload, allow_network=False)


def test_scenario_confluences():
    lat, lon, epsg = 51.5, -0.1, 32630
    site_xy = _site_xy(lat, lon, epsg)
    dlon, _ = _deg(1000.0, 0.0, lat)
    _, dlat = _deg(0.0, 1000.0, lat)
    a = [(lon + dlon - 0.004, lat), (lon + dlon + 0.004, lat)]
    b = [(lon + dlon, lat - dlat), (lon + dlon, lat + dlat)]
    payload = _make_payload([("River A", a, "river", None), ("River B", b, "river", None)])
    water.measure_water(lat, lon, epsg=epsg, grid=None, site_xy=site_xy,
                        payload=payload, allow_network=False)


def _valley_dem():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_water_mouth_v_valley():
    g = _valley_dem()
    center = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_water_mouth_flat():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                       np.array([n * res / 2, n * res / 2]))


def test_scenario_outflow_visibility():
    """REQ-0008: участок в центре сетки, русло проходит через участок с запада на
    восток и уходит за круг 8 км (точка выхода воды существует). Вариант «Blocked»:
    узкая гора (гауссов холм 60 м, σ=150 м) в 1.5 км ВОСТОЧНЕЕ УЧАСТКА на линии
    участок→выход — она перекрывает луч взгляда ИЗ УЧАСТКА, но не луч из угла сетки.
    Вариант «Open»: та же геометрия без холма."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    res = 50.0
    n = 361                       # 18050 м, центр сетки = участок, запас за круг 8 км
    xs = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, xs)
    site_xy = np.array([n * res / 2, n * res / 2])
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    # русло вдоль оси X через участок: от -9 км до +9 км относительно участка
    rel = [(dx, 0.0) for dx in range(-9000, 9001, 250)]
    coords = [tr.transform(*(site_xy + np.array([dx, dy]))) for dx, dy in rel]
    for ridge, name in ((True, "River Blocked"), (False, "River Open")):
        z = np.full((n, n), 10.0, dtype="float32")
        if ridge:
            # холм в 1.5 км восточнее участка, точно на линии участок→выход;
            # узкий по обеим осям, чтобы диагональный луч из угла сетки его не задевал
            hx = site_xy[0] + 1500.0
            hy = site_xy[1]
            z = (10.0 + 60.0 * np.exp(-(((xx - hx) ** 2) + ((yy - hy) ** 2)) / (2 * 150.0 ** 2))).astype("float32")
        g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
        line = MergedLine(f"osm-{name}-river", name, "river", coords, len(rel), False)
        water.measure_feature(line, site_xy=site_xy, lat=51.5, lon=-0.1,
                              epsg=32630, grid=g)


def test_scenario_merge_contiguous_and_far():
    a1 = _feat("River A", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    a2 = _feat("River A", [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=2)
    water.merge_by_name([a1, a2])
    f1 = _feat("River Far", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=3)
    f2 = _feat("River Far", [(-0.05, 51.50), (-0.049, 51.50)], osm_id=4)
    water.merge_by_name([f1, f2])


def _slope_dem():
    """Сетка с уклоном вниз на восток, 10 м/км."""
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 201
    xs = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, xs)
    z = (100.0 - (xx - n * res / 2) * 0.01).astype("float32")
    return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_flow_share_with_dem_downstream():
    """Только река, нарисованная по течению (запад→восток): все куски совпали → 1.0."""
    from pyproj import Transformer
    g = _slope_dem()
    n = g.data.shape[0]
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    down = [tr.transform(1000.0, n * 25.0), tr.transform(3000.0, n * 25.0)]
    feats = [_feat("Down River", down, "river", osm_id=1)]
    water.flow_convention_share(feats, g, 32630)


def test_scenario_flow_share_with_dem_upstream():
    """Только река, нарисованная против течения (восток→запад): ни один кусок не совпал → 0.0."""
    from pyproj import Transformer
    g = _slope_dem()
    n = g.data.shape[0]
    tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    up = [tr.transform(3000.0, n * 25.0 - 200.0), tr.transform(1000.0, n * 25.0 - 200.0)]
    feats = [_feat("Up River", up, "river", osm_id=2)]
    water.flow_convention_share(feats, g, 32630)


def test_scenario_flow_share_no_dem():
    feats = [_feat("Down River", [(-0.10, 51.5), (-0.09, 51.5)], "river", osm_id=1)]
    water.flow_convention_share(feats, None, 32630)
