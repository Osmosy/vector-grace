from __future__ import annotations

from types import SimpleNamespace

import numpy as np
from pyproj import Transformer


def _site_utm(lat, lon, epsg):
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return float(x), float(y)


def _relative_utm_to_lonlat(site_xy, points, epsg):
    tr = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    out = []
    for dx, dy in points:
        lon, lat = tr.transform(site_xy[0] + dx, site_xy[1] + dy)
        out.append((float(lon), float(lat)))
    return out


def _way_geometry(latlon_points):
    return [{"lat": float(lat), "lon": float(lon)} for lat, lon in latlon_points]


def test_scenario_coverage_length_inside_circle():
    from geosite import water

    epsg = 32630
    lat, lon = 51.5, -0.1
    site_xy = np.array(_site_utm(lat, lon, epsg))
    coords = _relative_utm_to_lonlat(
        site_xy, [(-3000.0, 0.0), (3000.0, 0.0)], epsg
    )
    water._coverage_m(coords, site_xy, epsg, 2000.0)


def test_scenario_relation_has_many_disjoint_outer_rings():
    from geosite import water

    members = []
    for index in range(12):
        cx = -0.1 + (index % 4) * 0.004
        cy = 51.5 + (index // 4) * 0.004
        ring = [
            (cx, cy),
            (cx + 0.001, cy),
            (cx + 0.001, cy + 0.001),
            (cx, cy + 0.001),
            (cx, cy),
        ]
        members.append({
            "type": "way",
            "role": "outer",
            "geometry": [{"lon": lon, "lat": lat} for lon, lat in ring],
        })

    payload = {
        "elements": [{
            "type": "relation",
            "id": 900123456,
            "tags": {
                "natural": "water",
                "_req_marker": "RELATION_MANY_RINGS",
            },
            "members": members,
        }]
    }
    water.parse_features(payload, lat=51.5, lon=-0.1, radius_m=8000.0)


def test_scenario_trim_river_at_zero_distance():
    from geosite import pack as pack_mod

    item = SimpleNamespace(
        id="river-at-site",
        name="River at site",
        nearest_m=0.0,
        kind="river",
        geom="line",
        confluences=[],
    )
    pack_mod.trim_water([item])


def test_scenario_outflow_visibility_at_nonzero_utm_site():
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import water

    epsg = 32630
    lat, lon = 51.5, -0.1
    sx, sy = _site_utm(lat, lon, epsg)
    site_xy = np.array([sx, sy])

    res = 100.0
    n = 501
    left = sx - n * res / 2.0
    top = sy + n * res / 2.0
    grid = DemGrid(
        np.zeros((n, n), dtype="float32"),
        Affine(res, 0.0, left, 0.0, -res, top),
        f"EPSG:{epsg}",
        res,
    )

    coords = _relative_utm_to_lonlat(
        site_xy, [(-1000.0, 0.0), (9000.0, 0.0)], epsg
    )
    feature = water.Feature(
        1, "way", "OutflowTest", "river",
        {"waterway": "river"}, coords, False, "line"
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )


def test_scenario_clipping_sparse_crossings():
    from geosite import water

    water.clip_runs_near(
        np.array([[-20000.0, 0.0], [0.0, 0.0], [20000.0, 0.0]]),
        12000.0,
    )
    water.clip_near(
        np.array([[-20000.0, 0.0], [20000.0, 0.0]]),
        12000.0,
    )


def test_scenario_confluence_at_five_kilometres():
    from geosite import water

    epsg = 32630
    lat, lon = 51.5, -0.1
    site_xy = np.array(_site_utm(lat, lon, epsg))

    main_coords = _relative_utm_to_lonlat(
        site_xy, [(-1000.0, 0.0), (8000.0, 0.0)], epsg
    )
    trib_coords = _relative_utm_to_lonlat(
        site_xy, [(5000.0, -1000.0), (5000.0, 5000.0)], epsg
    )
    main_ll = [(la, lo) for lo, la in main_coords]
    trib_ll = [(la, lo) for lo, la in trib_coords]

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 910001,
                "tags": {
                    "waterway": "river",
                    "name": "ReqAlpha",
                    "_req_marker": "CONFLUENCE_5KM",
                },
                "geometry": _way_geometry(main_ll),
            },
            {
                "type": "way",
                "id": 910002,
                "tags": {
                    "waterway": "river",
                    "name": "ReqBeta",
                    "_req_marker": "CONFLUENCE_5KM",
                },
                "geometry": _way_geometry(trib_ll),
            },
        ]
    }
    water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )


def test_scenario_online_cli_tidal_network_permission(monkeypatch):
    from geosite import cli, water

    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [
        (
            limit[0] + (site[0] - limit[0]) * k / 6.0,
            limit[1] + (site[1] - limit[1]) * k / 6.0,
        )
        for k in range(1, 6)
    ]
    narrow_geom = _way_geometry(between[3:] + [site])
    wide_geom = _way_geometry([limit] + between + [site])
    tags = {
        "waterway": "river",
        "name": "River Thames",
        "_req_marker": "TIDAL_ALLOW_1",
    }
    narrow = {
        "elements": [{
            "type": "way",
            "id": 920001,
            "tags": dict(tags),
            "geometry": narrow_geom,
        }]
    }
    wide = {
        "elements": [{
            "type": "way",
            "id": 920001,
            "tags": dict(tags),
            "geometry": wide_geom,
        }]
    }

    def fake_fetch(lat, lon, radius_m=8000, *, allow_network=True, retries=3, **kwargs):
        if radius_m > 20000:
            if not allow_network:
                raise FileNotFoundError("wide cache absent")
            return wide
        return narrow

    monkeypatch.setattr(water, "fetch_raw", fake_fetch)
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(cli.landcover, "measure", lambda *a, **k: None)

    epsg = 32630
    x0, y0 = _site_utm(site[0], site[1], epsg)
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    resolved = SimpleNamespace(lat=site[0], lon=site[1], precision="district")
    args = SimpleNamespace(
        offline=False,
        osm_file=None,
        osm_file_wide=None,
        worldcover_file=None,
    )
    cli._measure_water(resolved, measured, epsg, payload=None, args=args)
