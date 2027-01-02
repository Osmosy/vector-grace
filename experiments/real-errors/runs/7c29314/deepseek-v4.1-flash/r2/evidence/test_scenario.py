from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer
from urllib.error import URLError

from geosite import water
from geosite.dem import DemGrid


def _feature(name, coords, kind="river", osm_id=1, tags=None):
    return water.Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def test_merge_probe_cases():
    items = [
        _feature("ProbeJoin", [(-0.100, 51.5), (-0.098, 51.5), (-0.096, 51.5)], osm_id=1),
        _feature("ProbeJoin", [(-0.096, 51.5), (-0.094, 51.5)], osm_id=2),

        _feature("ProbePrepend", [(-0.095, 51.5), (-0.092, 51.5), (-0.089, 51.5)], osm_id=3),
        _feature("ProbePrepend", [(-0.096, 51.5), (-0.095, 51.5)], osm_id=4),

        _feature("ProbeSplit", [(-0.100, 51.5), (-0.099, 51.5)], osm_id=5),
        _feature("ProbeSplit", [(-0.090, 51.5), (-0.089, 51.5)], osm_id=6),

        _feature("ProbeKind", [(-0.120, 51.5), (-0.118, 51.5), (-0.116, 51.5)],
                 kind="stream", osm_id=7),
        _feature("ProbeKind", [(-0.116, 51.5), (-0.114, 51.5)],
                 kind="river", osm_id=8),
    ]
    water.merge_by_name(items)


def test_circle_and_clip_chord_probes():
    water._crossings_with_circle(np.array([[-10000.0, 0.0], [10000.0, 0.0]]), 2000.0)
    water.clip_near(np.array([[-20000.0, 0.0], [20000.0, 0.0]]), 12000.0)


def _site_and_helpers():
    lat, lon, epsg = 0.0, 3.0, 32630
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(fwd.transform(lon, lat))
    return lat, lon, epsg, inv, site_xy


def _line(inv, site_xy, name, offsets, kind="river", tags=None):
    coords = []
    for dx, dy in offsets:
        lo, la = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        coords.append((lo, la))
    return water.MergedLine(
        name, name, kind, coords, 1, False, uid=name + "#0", tags=tags or {}
    )


def test_confluence_probes():
    _lat, _lon, epsg, inv, site_xy = _site_and_helpers()

    a = _line(inv, site_xy, "ProbeConfA", [(-1000.0, 0.0), (1000.0, 0.0)])
    b = _line(inv, site_xy, "ProbeConfB", [(0.0, -1000.0), (0.0, 1000.0)])
    water.find_confluences([a, b], site_xy=site_xy, epsg=epsg,
                           radius_m=8000.0, clip_m=8000.0)

    drop_a = _line(inv, site_xy, "ProbeDropA", [
        (-4000.0, 1000.0),
        (0.0, 1000.0),
        (4000.0, 1000.0),
        (9000.0, 1000.0),
        (9000.0, -3000.0),
        (3000.0, -3000.0),
        (3500.0, -3000.0),
    ])
    drop_b = _line(inv, site_xy, "ProbeDropTrib", [
        (3250.0, -3500.0),
        (3250.0, -2500.0),
    ])
    water.find_confluences([drop_a, drop_b], site_xy=site_xy, epsg=epsg,
                           radius_m=8000.0, clip_m=5000.0)


def test_far_confluence_in_measure_water():
    lat, lon, epsg, inv, site_xy = _site_and_helpers()

    def way(el_id, name, offsets):
        geom = []
        for dx, dy in offsets:
            lo, la = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
            geom.append({"lon": lo, "lat": la})
        return {
            "type": "way",
            "id": el_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": geom,
        }

    payload = {"elements": [
        way(101, "ProbeFarConfA", [(4000.0, 1000.0), (6000.0, 1000.0)]),
        way(102, "ProbeFarConfB", [(5000.0, -1500.0), (5000.0, 1500.0)]),
    ]}

    water.measure_water(
        lat, lon, epsg=epsg, grid=None, site_xy=site_xy,
        radius_m=8000, allow_network=False, payload=payload
    )


def test_flow_reverse_probe():
    lat, lon, epsg, inv, site_xy = _site_and_helpers()
    rev = _line(
        inv, site_xy, "ProbeReverseOneway",
        [(-1000.0, 0.0), (1000.0, 0.0)],
        tags={"waterway": "river", "oneway": "-1"},
    )
    water.measure_feature(rev, site_xy=site_xy, lat=lat, lon=lon,
                          epsg=epsg, grid=None)


def test_visibility_probe():
    epsg = 32630
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    # Сетка покрывает и (0,0), и участок, и точку выхода.
    n, res = 400, 100.0
    data = np.full((n, n), 100.0, dtype="float32")
    # Искусственная высота на пути луча из ошибочно взятых координат (0,0).
    data[300:330, 85:115] = 50000.0
    grid = DemGrid(
        data,
        Affine(res, 0, -5000.0, 0, -res, 35000.0),
        f"EPSG:{epsg}",
        res,
    )

    site_abs = np.array([20000.0, 20000.0])
    lon0, lat0 = inv.transform(site_abs[0], site_abs[1])

    coords = []
    for dx in (-1000.0, 4000.0, 9000.0):
        lo, la = inv.transform(site_abs[0] + dx, site_abs[1])
        coords.append((lo, la))

    feature = water.MergedLine(
        "ProbeVisibility", "ProbeVisibility", "river",
        coords, 1, False, uid="ProbeVisibility#0",
        tags={"waterway": "river"},
    )

    water.measure_feature(
        feature, site_xy=site_abs, lat=lat0, lon=lon0,
        epsg=epsg, grid=grid
    )

    water._line_of_sight(
        grid,
        np.array([20000.0, 20000.0]),
        np.array([28000.0, 20000.0]),
    )


def test_hidden_normal_probe():
    water.is_hidden({"waterway": "river", "_probe": "HiddenNormal"})


def test_ask_empty_mirror_probe(monkeypatch):
    class _Resp:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return b'{"elements":[]}'

    def fake_urlopen(req, *args, **kwargs):
        url = getattr(req, "full_url", "")
        if "maps.mail.ru" in url:
            return _Resp()
        raise URLError("mirror unavailable")

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_a, **_k: None)

    try:
        water._ask("ASK_EMPTY_PROBE", retries=1)
    except Exception:
        pass

    water.is_hidden({"_probe": "AskTestSeen"})
