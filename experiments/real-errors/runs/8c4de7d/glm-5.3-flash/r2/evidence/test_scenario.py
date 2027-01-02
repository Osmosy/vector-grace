"""Сценарии-входы: только вызывают код, без assert. Лог снимает probe."""

import math

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _merged(features):
    """measure_feature принимает MergedLine (у Feature нет hidden_share)."""
    return water.merge_by_name(features)


def test_scenario_loop_outside_site():
    """REQ-0001: петля ratio ≥ 3, участок снаружи кольца — bend_kind не 'loop'."""
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    water._detect_loop(ring - np.array([0.0, -600.0]))   # участок под перешейком, снаружи


def test_scenario_loop_inside_site():
    """REQ-0001: тот же контур, участок внутри кольца."""
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    water._detect_loop(ring - np.array([0.0, 1200.0]))   # участок в центре кольца


def test_scenario_meander_min_gap():
    """REQ-0002: русло с двумя шейками — маленький разрыв с малым ratio и большой с большим."""
    pts = [[-15000.0, 0.0]]
    pts += [[x, 0.0] for x in np.linspace(-15000, -13000, 21)]
    pts += [[-12900.0, 300.0], [-12800.0, 0.0]]
    pts += [[x, 200.0 * math.sin((x + 12800) / 1500)] for x in np.linspace(-12800, -3000, 40)]
    pts += [[x, 0.0] for x in np.linspace(-3000, -1400, 9)]
    pts += [[x, 0.0] for x in np.linspace(100, 1500, 8)]
    pts += [[x, 0.0] for x in np.linspace(1500, 6000, 20)]
    water._detect_loop(np.array(pts))


def test_scenario_mouth_capped_one_side():
    """REQ-0003: правый борт найден на 1 км, левый упёрся в предел 3 км."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.where(xx > 0, np.minimum(xx / 1000.0, 1.0) * 30.0, np.abs(xx) / 350.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0], 0, -res, ys[-1]), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_steep_v_valley():
    """REQ-0004 C1: V-долина 30°, enclosure высокий, уверенность high."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(30.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0], 0, -res, ys[-1]), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_low_enclosure():
    """REQ-0004 C2: борта поднимаются на 25 м к 2.5 км: enclosure ≈ 0.01 → low."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.minimum(np.abs(xx) / 2500.0, 1.0) * 25.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0], 0, -res, ys[-1]), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_medium_enclosure():
    """REQ-0004 C3: борт 25 м на 200 м: enclosure = 25/200 = 0.125 → medium."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.minimum(np.abs(xx) / 200.0, 1.0) * 25.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0], 0, -res, ys[-1]), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_hidden_share_visible():
    """REQ-0005: река на 90% в трубе — visible false."""
    covered = make("Culverted Brook", [(-0.10, 51.50), (-0.0982, 51.50)],
                   tags={"tunnel": "culvert"}, osm_id=101)
    open_part = make("Culverted Brook", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=102)
    merged = _merged([covered, open_part])
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.099,
                          epsg=32630, grid=None)


def test_scenario_tidal_null_no_data():
    """REQ-0007: без тега tidal и без записи в таблице — tidal null."""
    river = make("Unknown Brook", [(-0.101, 51.50), (-0.099, 51.50)], osm_id=201)
    merged = _merged([river])
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.100,
                          epsg=32630, grid=None)


def test_scenario_merge_head_piece():
    """REQ-0006: кусок примыкает к НАЧАЛУ самой длинной линии — должен склеиться в одну."""
    head = make("R", [(-0.1010, 51.50), (-0.1000, 51.50)], osm_id=301)
    main = make("R", [(-0.1000, 51.50), (-0.0980, 51.50)], osm_id=302)
    tail = make("R", [(-0.0979, 51.50), (-0.0970, 51.50)], osm_id=303)
    water.merge_by_name([main, head, tail])


def _grid_around(lon, lat, epsg, half_km=12.0, res=50.0, zfn=None):
    """Сетка DEM в АБСОЛЮТНЫХ координатах UTM вокруг точки (как grid_macro в реальном
    прогоне): measure_feature передаёт в grid абсолютные координаты (pts + site_xy).
    zfn(dxl, dyl) → высоты относительно участка."""
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    sx, sy = tr.transform(lon, lat)
    n = int(2 * half_km * 1000 / res)
    xs = sx - half_km * 1000 + (np.arange(n) + 0.5) * res
    ys = sy - half_km * 1000 + (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = zfn(xx - sx, yy - sy)
    # стандартная north-up матрица: x = c + a*col, y = f - res*row, f — верхний край
    g = DemGrid(z.astype("float32"), Affine(res, 0, xs[0] - res / 2, 0, -res, ys[-1] + res / 2),
                f"EPSG:{epsg}", res)
    return g, np.array([sx, sy])


def test_scenario_flow_rules():
    """REQ-0009: правило 3 при согласии, правило 4 при конфликте OSM и рельефа.
    Рельеф: подъём 10 м/км к северу. Русло вдоль оси Y, много точек (нужно ≥6 в окне)."""
    lats = np.linspace(51.495, 51.505, 21)   # ~1.1 км русла
    up = make("Conf River", [(0.0, float(la)) for la in lats], osm_id=401)          # к северу
    down = make("Agree River", [(0.0002, float(la)) for la in lats[::-1]], osm_id=402)  # к югу

    def zfn(dxl, dyl):
        return np.zeros_like(dxl) + 100.0 + np.clip(dyl, -12000, 12000) / 1000.0 * 10.0

    g, site = _grid_around(0.0001, 51.50, 32630, zfn=zfn)
    for line in _merged([up, down]):
        water.measure_feature(line, site_xy=site, lat=51.50, lon=0.0001,
                              epsg=32630, grid=g)


def test_scenario_outflow_blocked():
    """REQ-0010: холм 60 м на пути взгляда к выходу воды в 8 км — outflow_visible false.
    Русло длиннее 8 км, чтобы был выход из круга meso; сетка — абсолютные UTM-координаты,
    как grid_macro в реальном прогоне."""
    lats = np.linspace(51.49, 51.59, 60)   # ~11 км русла на север
    river = make("Blocked River", [(0.0, float(la)) for la in lats], osm_id=501)

    def zfn(dxl, dyl):
        hill = 60.0 * np.exp(-((dxl - 0.0) ** 2 + (dyl - 4000.0) ** 2) / (2 * 300.0 ** 2))
        return np.zeros_like(dxl) + 100.0 + hill

    g, site = _grid_around(0.0, 51.50, 32630, half_km=12.0, zfn=zfn)
    for line in _merged([river]):
        water.measure_feature(line, site_xy=site, lat=51.50, lon=0.0,
                              epsg=32630, grid=g)
