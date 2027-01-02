from __future__ import annotations

import json
import urllib.error


def test_probe_crossings_and_clip_segment_through_circle():
    import numpy as np
    from geosite import water

    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)
    water.clip_near(pts, 2000.0)


def test_probe_coverage_segment_crosses_circle():
    import numpy as np
    from pyproj import Transformer
    from geosite import water

    lat, lon = 51.5, -0.1
    forward = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inverse = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    x0, y0 = forward.transform(lon, lat)
    coords = []
    for dx in (-100.0, 3000.0):
        lo, la = inverse.transform(x0 + dx, y0)
        coords.append((float(lo), float(la)))
    water._coverage_m(coords, np.array([x0, y0]), 32630, 2000.0)


def test_probe_relation_with_many_outer_rings():
    from geosite import water

    members = []
    for i in range(10):
        lon0 = -0.015 + i * 0.003
        lat0 = 0.0
        ring = [
            (lon0, lat0),
            (lon0 + 0.001, lat0),
            (lon0 + 0.001, lat0 + 0.001),
            (lon0, lat0 + 0.001),
            (lon0, lat0),
        ]
        geometry = [{"lon": float(lo), "lat": float(la)} for lo, la in ring]
        members.append({"type": "way", "role": "outer", "geometry": geometry})
    el = {
        "type": "relation",
        "id": 999001,
        "tags": {"natural": "water", "name": "PROBE_REL"},
        "members": members,
    }
    water._assemble_relation(el, lat=0.0, lon=0.0, radius_m=10000.0)


def test_probe_hidden_share_is_per_disconnected_line():
    from geosite import water
    from geosite.water import Feature

    lat = 51.5
    buried = Feature(
        999010,
        "way",
        "PROBE_HIDDEN_SPLIT",
        "river",
        {"waterway": "river", "tunnel": "culvert"},
        [(-0.100, lat), (-0.080, lat)],
        False,
        "line",
    )
    open_part = Feature(
        999011,
        "way",
        "PROBE_HIDDEN_SPLIT",
        "river",
        {"waterway": "river"},
        [(-0.050, lat), (-0.048, lat)],
        False,
        "line",
    )
    water.merge_by_name([buried, open_part], max_gap_m=150.0, near=None)


def test_probe_ask_empty_from_one_mirror(monkeypatch):
    from geosite import water

    class Response:
        def __init__(self, payload: bytes):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return self.payload

    def fake_urlopen(req, timeout=None):
        url = getattr(req, "full_url", "")
        if "err1" in url or "err2" in url:
            raise urllib.error.URLError("offline")
        return Response(json.dumps({"elements": []}).encode("utf-8"))

    monkeypatch.setattr(water, "MIRRORS", ["https://err1", "https://empty", "https://err2"])
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_: None)

    try:
        water._ask("PROBE_PARTIAL_EMPTY", retries=1, timeout=1)
    except RuntimeError:
        pass


def test_probe_line_of_sight_starts_at_site():
    import numpy as np
    from affine import Affine
    from pyproj import Transformer
    from geosite import water
    from geosite.dem import DemGrid
    from geosite.water import Feature

    lat, lon = 51.5, -0.1
    forward = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inverse = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    x0, y0 = forward.transform(lon, lat)

    n = 501
    res = 50.0
    xmin = x0 - 12500.0
    ymax = y0 + 12500.0
    data = np.full((n, n), 100.0, dtype="float32")
    grid = DemGrid(data, Affine(res, 0.0, xmin, 0.0, -res, ymax), "EPSG:32630", res)

    xs = np.arange(x0 - 9000.0, x0 + 9000.0 + 1.0, 100.0)
    ys = np.full_like(xs, y0)
    lons, lats = inverse.transform(xs, ys)
    coords = [(float(lo), float(la)) for lo, la in zip(lons, lats)]

    feature = Feature(
        999012,
        "way",
        "PROBE_LOS",
        "river",
        {"waterway": "river"},
        coords,
        False,
        "line",
    )
    water.measure_feature(
        feature,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        crs=32630,
        grid=grid,
    )
