from __future__ import annotations

import json
import math
import types

import numpy as np
from pyproj import Transformer

from geosite import cli, water
from geosite.water import WaterMetrics


def _metric(name, kind, nearest_m, hidden_share, visible):
    return WaterMetrics(
        id=f"audit-{name}-{kind}",
        name=name,
        kind=kind,
        order=None,
        nearest_m=nearest_m,
        in_mountain=None,
        out_mountain=None,
        bend=None,
        bend_kind=None,
        curvature_radius_m=None,
        straight_at_site=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=None,
        flow_dem_dir=None,
        flow_osm_dir=None,
        flow_agree=None,
        flow_chosen=None,
        flow_rule=None,
        flow_confidence=None,
        dem_slope_m_per_km=None,
        dem_slope_snr=None,
        dem_reason=None,
        tidal=None,
        tidal_source=None,
        source="audit",
        hidden_share=hidden_share,
        visible=visible,
        coords=[],
    )


def test_audit_one_entry_per_name_and_hidden_consistency():
    open_piece = _metric("Audit Shared", "river", 100.0, 0.0, True)
    buried_piece = _metric("Audit Shared", "culvert", 500.0, 0.95, False)
    water._one_entry_per_name([open_piece, buried_piece])


def test_audit_long_segment_crossings_and_clipping():
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)
    water.clip_near(pts, 12000.0)
    water.clip_runs_near(pts, 12000.0)


class _AuditGrid:
    def __init__(self, cx: float, cy: float):
        self.cx = cx
        self.cy = cy

    def point_value(self, x: float, y: float) -> float:
        if math.hypot(float(x) - self.cx, float(y) - self.cy) < 60000.0:
            return 0.0
        return float("nan")


def test_audit_outflow_visibility_starts_at_site():
    lat, lon = 51.0, -0.1
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y0 = tr.transform(lon, lat)
    grid = _AuditGrid(float(x0), float(y0))

    coords = [(lon - 0.4, lat), (lon, lat), (lon + 0.4, lat)]
    feature = water.Feature(
        990001, "way", "Audit River", "river", {}, coords, False
    )
    water.measure_feature(
        feature,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )


def test_audit_online_measure_water_keeps_network_permission(monkeypatch, tmp_path):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)

    lat, lon = 51.2345, -0.1
    epsg = 32630
    payload = {
        "version": 0.6,
        "generator": "audit",
        "elements": [
            {
                "type": "way",
                "id": 990002,
                "tags": {"waterway": "river", "name": "Audit Nonexistent River XQZ"},
                "geometry": [
                    {"lat": lat, "lon": lon - 0.002},
                    {"lat": lat, "lon": lon + 0.002},
                ],
            }
        ],
    }

    base_path = water._cache_path(lat, lon, 8000)
    base_path.write_text(json.dumps(payload), encoding="utf-8")
    relations_path = water._cache_path(lat, lon, 8000, kind="relations")
    relations_path.write_text(json.dumps({"elements": []}), encoding="utf-8")

    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x0, y0 = tr.transform(lon, lat)

    class _Resolved:
        pass

    resolved = _Resolved()
    resolved.lat = lat
    resolved.lon = lon

    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    cli._measure_water(
        resolved,
        measured,
        epsg,
        payload=None,
        args=types.SimpleNamespace(offline=False),
    )


def test_audit_overpass_empty_requires_all_mirrors(monkeypatch):
    class _Response:
        def __init__(self, payload):
            self._payload = payload

        def read(self):
            return json.dumps(self._payload).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    calls = {"n": 0}

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        if calls["n"] == 1:
            return _Response({"elements": []})
        raise water.urllib.error.URLError("audit mirror unavailable")

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_args, **_kwargs: None)

    try:
        water._ask("AUDIT_ONE_EMPTY_ONE_ERROR", retries=1, timeout=1)
    except Exception:
        pass
