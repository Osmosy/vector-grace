"""Сценарные вызовы geosite.water на синтетических данных. Только вызовы, без assert.

Каждый вызов помечается атрибутом .scenario (на feature или payload-словаре),
чтобы provers различали записи разных сценариев.
"""

import math

import numpy as np

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1, scenario=None):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    if scenario is not None:
        f.scenario = scenario
    return f


class Grid:
    """Фейковый DEM: функция высот (x, y в абсолютных UTM-метрах)."""

    def __init__(self, fn):
        self.fn = fn

    def point_value(self, x, y):
        return self.fn(x, y)


def _setup(lat=51.50, lon=-0.10, epsg=32630):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(lon, lat), dtype=float)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    def to_ll(xy):
        return [inv.transform(float(x), float(y)) for x, y in xy]

    return site, to_ll


def test_scenario_merge_three_gapped_pieces():
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.08, 51.50), (-0.079, 51.50)], osm_id=2)
    c = make("R", [(-0.06, 51.50), (-0.059, 51.50)], osm_id=3)
    water.merge_by_name([a, b, c])


def test_scenario_merge_piece_continues_chain_start():
    # b примыкает к НАЧАЛУ цепочки a
    a = make("R", [(-0.099, 51.50), (-0.10, 51.50)], osm_id=1)
    b = make("R", [(-0.098, 51.50), (-0.0991, 51.50)], osm_id=2)
    water.merge_by_name([a, b])


def test_scenario_direction_up_swaps_flow():
    site, to_ll = _setup()
    # река с запада на восток через участок
    xs = np.linspace(-2500, 2500, 60)
    xy = [(site[0] + dx, site[1]) for dx in xs]
    water.measure_feature(make("R", to_ll(xy), osm_id=10, scenario="dir_plain"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    water.measure_feature(make("R", to_ll(xy), tags={"direction": "up"}, osm_id=11,
                              scenario="dir_up"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_outflow_visibility_from_site():
    site, to_ll = _setup()
    sx, sy = float(site[0]), float(site[1])

    def relief(x, y):
        if abs(x - sx) < 100:
            return 10.0
        if 1800 < (y - sy) < 2200:
            return 120.0          # хребет в 2 км к северу от УЧАСТКА
        return 10.0

    grid = Grid(relief)
    ys = np.linspace(0, 9000, 100)
    north = [(sx, sy + d) for d in ys]      # выход на север — сквозь хребет
    south = [(sx, sy - d) for d in ys]      # выход на юг — хребет не мешает
    water.measure_feature(make("River", to_ll(north), osm_id=20, scenario="vis_north"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=grid)
    water.measure_feature(make("River", to_ll(south), osm_id=21, scenario="vis_south"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=grid)


def test_scenario_bend_inner_outer_straight():
    site, to_ll = _setup()
    # дуга радиуса 1000 м с центром в участке: участок внутри изгиба
    arc = [(site[0] + 1000 * math.cos(math.radians(a)), site[1] + 1000 * math.sin(math.radians(a)))
           for a in np.linspace(-60, 60, 120)]
    water.measure_feature(make("Arc", to_ll(arc), osm_id=30, scenario="bend_inner"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    # дуга радиуса 1000 м, центр в 3.5 км от участка: участок снаружи
    far = site + np.array([3500.0, 0.0])
    arc2 = [(far[0] + 1000 * math.cos(math.radians(a)), far[1] + 1000 * math.sin(math.radians(a)))
            for a in np.linspace(120, 240, 120)]
    water.measure_feature(make("Arc", to_ll(arc2), osm_id=31, scenario="bend_outer"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    # прямая линия в 333 м к югу от участка
    xs = np.linspace(-2000, 2000, 40)
    straight = [(site[0] + dx, site[1] - 333.0) for dx in xs]
    water.measure_feature(make("Straight", to_ll(straight), osm_id=32, scenario="bend_straight"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_confluence_and_same_river_chains():
    site, to_ll = _setup()
    # река A по оси X через участок; река B по оси Y, смещённой на 500 м восточнее:
    # пересечение в ~500 м от участка, гора — восток (卯)
    xs = np.linspace(-3000, 3000, 60)
    a = make("A", to_ll([(site[0] + dx, site[1]) for dx in xs]), osm_id=40, scenario="cross")
    ys = np.linspace(-3000, 3000, 60)
    b = make("B", to_ll([(site[0] + 500.0, site[1] + dy) for dy in ys]), osm_id=41, scenario="cross")
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    # две цепочки ОДНОЙ реки: слияния между ними быть не должно
    a1 = make("A", to_ll([(site[0] + dx, site[1]) for dx in xs[:30]]), osm_id=42,
              scenario="same_river")
    a2 = make("A", to_ll([(site[0] + dx, site[1]) for dx in xs[30:]]), osm_id=43,
              scenario="same_river")
    water.find_confluences([a1, a2], site_xy=site, epsg=32630, radius_m=8000)


def test_scenario_partially_hidden_river():
    site, to_ll = _setup()
    xs = np.linspace(-1500, 1500, 30)
    xy = [(site[0] + dx, site[1]) for dx in xs]
    water.measure_feature(make("H", to_ll(xy), tags={"tunnel": "culvert"}, osm_id=50,
                              scenario="culvert_full"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    # смешанная: один culvert-кусок, один открытый
    h1 = make("H2", to_ll([(site[0] + dx, site[1]) for dx in xs[:15]]),
              tags={"tunnel": "culvert"}, osm_id=51, scenario="culvert_mixed")
    h2 = make("H2", to_ll([(site[0] + dx, site[1]) for dx in xs[15:]]), osm_id=52,
              scenario="culvert_mixed")
    for m in water.merge_by_name([h1, h2]):
        m.mixed_hidden = True
        m.scenario = "culvert_mixed"
        water.measure_feature(m, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_loop_omega_around_site():
    site, to_ll = _setup()
    # омега-петля: русло подходит с юга, огибает участок по кругу R=1500 м
    # почти полностью и возвращается в ~300 м от точки входа; участок внутри петли
    pts = [(site[0], site[1] - 4000.0), (site[0], site[1] - 1500.0)]
    # круг от -90° до 250°: выход в точке (site+300, site-1409), разрыв ~300 м
    for a in np.linspace(-90.0, 250.0, 160):
        pts.append((site[0] + 1500 * math.cos(math.radians(a)),
                    site[1] + 1500 * math.sin(math.radians(a))))
    pts.append((site[0] + 300.0, site[1] - 1409.0))
    water.measure_feature(make("Loop", to_ll(pts), osm_id=60, scenario="loop_omega"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    # прямое русло: петли нет
    xs = np.linspace(-5000, 5000, 120)
    water.measure_feature(make("Long", to_ll([(site[0] + dx, site[1]) for dx in xs]),
                              osm_id=61, scenario="loop_straight"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)


def test_scenario_water_mouth_narrow_and_open():
    site, to_ll = _setup()
    sx, sy = float(site[0]), float(site[1])

    def valley(x, y):
        # долина вдоль Y: борта на |x-sx|>400 подняты на 40 м над дном
        if abs(x - sx) > 400:
            return 50.0
        return 10.0

    ys = np.linspace(0, 9000, 100)
    water.measure_feature(make("V", to_ll([(sx, sy + d) for d in ys]), osm_id=70,
                              scenario="mouth_valley"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=Grid(valley))
    water.measure_feature(make("V", to_ll([(sx, sy + d) for d in ys]), osm_id=71,
                              scenario="mouth_plain"),
                          site_xy=site, lat=51.50, lon=-0.10, epsg=32630,
                          grid=Grid(lambda x, y: 10.0))


def _payload_for(elements, scenario):
    p = {"elements": elements}
    p.scenario = scenario
    return p


def test_scenario_nearest_order_and_far_drop():
    site, to_ll = _setup()
    xs = np.linspace(-3000, 3000, 40)
    near = to_ll([(site[0] + dx, site[1]) for dx in xs])                 # через участок
    mid = to_ll([(site[0] + dx, site[1] - 333.0) for dx in xs])          # ~333 м
    water.measure_water(51.50, -0.10, epsg=32630, grid=None, site_xy=site,
                        payload=_payload_for([
                            {"type": "way", "id": 80, "tags": {"waterway": "river", "name": "N"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in near]},
                            {"type": "way", "id": 81, "tags": {"waterway": "river", "name": "M"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in mid]},
                        ], "two_rivers"))


def test_scenario_only_far_river_dropped():
    site, to_ll = _setup()
    xs = np.linspace(-3000, 3000, 40)
    very_far = to_ll([(site[0] + dx, site[1] - 9400.0) for dx in xs])    # ~9.4 км
    water.measure_water(51.50, -0.10, epsg=32630, grid=None, site_xy=site,
                        payload=_payload_for([
                            {"type": "way", "id": 82, "tags": {"waterway": "river", "name": "F"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in very_far]},
                        ], "only_far"))


def test_scenario_flow_share_mixed_directions():
    site, to_ll = _setup()
    sx, sy = float(site[0]), float(site[1])

    def slope(x, y):
        return 100.0 - (y - sy) / 1000.0 * 10.0   # падение к северу

    grid = Grid(slope)
    feats = []
    spans = [(-1000, -500), (0, 500), (2000, 1500)]   # третий — вверх по рельефу
    for i, (y0, y1) in enumerate(spans):
        pts = [(sx, sy + d) for d in np.linspace(y0, y1, 8)]
        feats.append(make("S", to_ll(pts), kind="stream", osm_id=90 + i, scenario="flowshare"))
    water.flow_convention_share(feats, grid, 32630)
    water.measure_water(51.50, -0.10, epsg=32630, grid=grid, site_xy=site,
                        payload=_payload_for([
                            {"type": "way", "id": 90 + i,
                             "tags": {"waterway": "stream", "name": "S"},
                             "geometry": [{"lon": c[0], "lat": c[1]} for c in f.coords]}
                            for i, f in enumerate(feats)], "flowshare"))
