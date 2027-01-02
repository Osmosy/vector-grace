from __future__ import annotations

import json
import urllib.error

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature, MergedLine


def test_probe_water_queries():
    water._query(51.5, -0.1, 8000)
    water._query_bbox(51.0, -0.2, 51.2, -0.1)


class _ProbeResponse:
    def __init__(self, payload: dict):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_probe_overpass_partial_empty(monkeypatch):
    def fake_urlopen(req, timeout=None, *a, **k):
        data = getattr(req, "data", b"") or b""
        if b"PROBE_NONEMPTY" in data:
            return _ProbeResponse({"elements": [{"type": "node", "id": 1}]})
        if b"PROBE_PARTIAL_EMPTY" in data:
            url = getattr(req, "full_url", "")
            if url == water.MIRRORS[0]:
                return _ProbeResponse({"elements": []})
            raise urllib.error.URLError("mirror down")
        raise urllib.error.URLError("unexpected probe query")

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda _s: None)

    try:
        water._ask("PROBE_NONEMPTY", retries=1)
    except Exception:
        pass

    try:
        water._ask("PROBE_PARTIAL_EMPTY", retries=1)
    except Exception:
        pass


def test_probe_circle_chord_and_clips():
    chord = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)
    water._crossings_with_circle(chord, 2345.0)
    water.clip_near(chord, 2346.0)
    water.clip_runs_near(chord, 2347.0)


def test_probe_coverage_long_chord():
    epsg = 32631
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(0.0, 0.0))
    water._coverage_m([(-0.2, 0.0), (0.2, 0.0)], site_xy, epsg, 2023.0)


def test_probe_waterbody_holes():
    outer = np.array(
        [[-100.0, -100.0], [100.0, -100.0], [100.0, 100.0], [-100.0, 100.0], [-100.0, -100.0]],
        dtype=float,
    )
    inner = np.array(
        [[-20.0, -20.0], [20.0, -20.0], [20.0, 20.0], [-20.0, 20.0], [-20.0, -20.0]],
        dtype=float,
    )
    feature = Feature(
        osm_id=9001,
        osm_type="way",
        name="PROBE_HOLE_POND",
        kind="lake",
        tags={},
        coords=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (0.0, 0.0)],
        closed=True,
        geom="area",
        holes=[[(-0.001, -0.001), (0.001, -0.001), (0.001, 0.001), (-0.001, 0.001)]],
    )
    water._measure_waterbody(
        feature,
        pts=outer,
        nearest_seg=0,
        nearest_m=100.0,
        hole_pts=[inner],
        offset_deg=0.0,
    )

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32631", always_xy=True)
    site_xy = np.array(tr.transform(0.0, 0.0))
    outer_ll = [
        (-0.01, -0.01),
        (0.01, -0.01),
        (0.01, 0.01),
        (-0.01, 0.01),
        (-0.01, -0.01),
    ]
    inner_ll = [
        (-0.001, -0.001),
        (0.001, -0.001),
        (0.001, 0.001),
        (-0.001, 0.001),
        (-0.001, -0.001),
    ]
    area = MergedLine(
        key="probe-lake",
        name="PROBE_LAKE",
        kind="lake",
        coords=outer_ll,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="probe-lake#0",
        geom="area",
        holes=[inner_ll],
    )
    line = MergedLine(
        key="probe-river",
        name="PROBE_RIVER",
        kind="river",
        coords=[(0.02, 0.0), (0.0, 0.0)],
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="probe-river#0",
        geom="line",
    )
    water.find_waterbody_links(
        [area, line],
        site_xy=site_xy,
        crs=32631,
        radius_m=8000.0,
    )


def test_probe_visible_river_outside_two_km_circle():
    epsg = 32631
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(fwd.transform(0.0, 0.0))

    p1 = inv.transform(site_xy[0] + 3000.0, site_xy[1] - 500.0)
    p2 = inv.transform(site_xy[0] + 3000.0, site_xy[1] + 500.0)

    feature = MergedLine(
        key="probe-outside",
        name="PROBE_OUTSIDE",
        kind="river",
        coords=[p1, p2],
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="probe-outside#0",
        geom="line",
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=0.0,
        lon=0.0,
        crs=epsg,
        grid=None,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )
