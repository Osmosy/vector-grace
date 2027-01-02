from __future__ import annotations

import json
import urllib.error

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import geo, water, water_pack
from geosite.dem import DemGrid
from geosite.water import Feature, MergedLine, WaterMetrics


def _metric(**overrides):
    data = {
        "id": "osm-scenario",
        "name": "Scenario Water",
        "kind": "river",
        "order": None,
        "nearest_m": 100.0,
        "in_mountain": "子",
        "out_mountain": "午",
        "bend": None,
        "bend_kind": None,
        "curvature_radius_m": None,
        "straight_at_site": False,
        "confluences": [],
        "water_mouth": None,
        "outflow_visible": None,
        "flow_dem_dir": None,
        "flow_osm_dir": None,
        "flow_agree": None,
        "flow_chosen": None,
        "flow_rule": None,
        "flow_confidence": None,
        "dem_slope_m_per_km": None,
        "dem_slope_snr": None,
        "dem_reason": None,
        "tidal": None,
        "tidal_source": None,
        "source": "openstreetmap",
    }
    data.update(overrides)
    return WaterMetrics(**data)


def _site(lat, lon):
    epsg = geo.utm_epsg(lat, lon)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return epsg, np.array([x, y], dtype=float)


def _to_lonlat(epsg, site_xy, rel_points):
    tr = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    out = []
    for x, y in rel_points:
        lon, lat = tr.transform(site_xy[0] + x, site_xy[1] + y)
        out.append((lon, lat))
    return out


def _closed_square_geometry():
    return [
        {"lon": 0.0, "lat": 0.0},
        {"lon": 0.01, "lat": 0.0},
        {"lon": 0.01, "lat": 0.01},
        {"lon": 0.0, "lat": 0.01},
        {"lon": 0.0, "lat": 0.0},
    ]


def test_scenario_to_objects_fields():
    metric = _metric(
        name="Scenario Outgoing",
        bend="inner",
        bend_kind="loop",
        confluences=[
            {
                "with": "Scenario Partner",
                "dist_m": 123.0,
                "mountain": "子",
                "kind": "canal_junction",
            }
        ],
        water_mouth={
            "mountain": "乙",
            "width_m": 1200.0,
            "left_hill_m": 80.0,
            "right_hill_m": 90.0,
            "width_capped": False,
            "capped_sides": 0,
            "enclosure": 0.14,
            "closure_index": 0.123,
            "closure_reason": None,
            "closure_confidence": "medium",
        },
        flow_chosen="downstream_toward_end",
        flow_rule=3,
        flow_confidence="high",
        dem_slope_m_per_km=-1.25,
        dem_slope_snr=4.5,
        dem_reason="no_dem_values",
    )
    water_pack.to_objects([metric])


def test_scenario_outflow_visibility_with_grid():
    lat, lon = 51.5, -0.1
    epsg, site_xy = _site(lat, lon)
    rel_points = [(float(x), 300.0) for x in np.linspace(-9000.0, 9000.0, 41)]
    coords = _to_lonlat(epsg, site_xy, rel_points)

    feature = MergedLine(
        key="osm-scenario-sight-river",
        name="Scenario Sight River",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="scenario-sight",
        tags={"waterway": "river"},
        geom="line",
    )

    n, resolution = 301, 100.0
    side = n * resolution
    left = float(site_xy[0]) - side / 2.0
    top = float(site_xy[1]) + side / 2.0
    data = np.full((n, n), 100.0, dtype="float32")
    grid = DemGrid(
        data,
        Affine(resolution, 0.0, left, 0.0, -resolution, top),
        f"EPSG:{epsg}",
        resolution,
    )

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )


def test_scenario_circle_secant():
    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)


def test_scenario_closed_line_not_polygon():
    coords = [
        (0.0, 0.0),
        (0.01, 0.0),
        (0.01, 0.01),
        (0.0, 0.01),
        (0.0, 0.0),
    ]
    feature = Feature(
        osm_id=9001,
        osm_type="way",
        name="Scenario Closed Line",
        kind="river",
        tags={"waterway": "river", "area": "no"},
        coords=coords,
        closed=True,
        geom="line",
    )
    water_pack.polygon_features([feature])


def test_scenario_osm_polygon_parsing_and_query():
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 9101,
                "tags": {"landuse": "reservoir"},
                "geometry": _closed_square_geometry(),
            },
            {
                "type": "way",
                "id": 9102,
                "tags": {"landuse": "basin"},
                "geometry": _closed_square_geometry(),
            },
            {
                "type": "way",
                "id": 9103,
                "tags": {"waterway": "riverbank"},
                "geometry": _closed_square_geometry(),
            },
            {
                "type": "way",
                "id": 9104,
                "tags": {"natural": "water", "water": "pond"},
                "geometry": _closed_square_geometry(),
            },
        ]
    }
    water.parse_features(payload)
    water._query(0.0, 0.0, 8000)


def test_scenario_linear_water_boundary():
    lat, lon = 0.0, 0.0
    epsg, site_xy = _site(lat, lon)
    coords = _to_lonlat(epsg, site_xy, [(1500.0, 0.0), (3500.0, 0.0)])
    feature = Feature(
        osm_id=9201,
        osm_type="way",
        name="Scenario Linear Cross",
        kind="river",
        tags={"waterway": "river"},
        coords=coords,
        closed=False,
        geom="line",
    )
    water_pack.linear_water_by_sector(
        [feature],
        epsg=epsg,
        site_xy=site_xy,
        ring_m=(500.0, 2000.0),
    )


def test_scenario_confluence_far_from_site():
    lat, lon = 0.0, 0.0
    epsg, site_xy = _site(lat, lon)
    main_coords = _to_lonlat(epsg, site_xy, [(4000.0, 0.0), (6000.0, 0.0)])
    trib_coords = _to_lonlat(epsg, site_xy, [(5000.0, -2000.0), (5000.0, 2000.0)])

    def way(osm_id, name, coords):
        return {
            "type": "way",
            "id": osm_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": [
                {"lon": lo, "lat": la} for la, lo in [(lat0, lon0) for lon0, lat0 in coords]
            ],
        }

    payload = {
        "elements": [
            way(9301, "Scenario Main", main_coords),
            way(9302, "Scenario Trib", trib_coords),
        ]
    }
    water.measure_water(
        lat,
        lon,
        epsg=epsg,
        grid=None,
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
    )


def test_scenario_ask_partial_empty(monkeypatch):
    class Response:
        def __init__(self, payload):
            self._body = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def fake_urlopen(request, timeout=None):
        url = getattr(request, "full_url", str(request))
        if "mail.ru" in url or "overpass-api.de" in url:
            raise urllib.error.URLError("scenario mirror failure")
        return Response({"elements": []})

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *args: None)

    try:
        water._ask("SCENARIO_PARTIAL_EMPTY", retries=1)
    except RuntimeError:
        pass


def test_scenario_sector_water_share_one_pond():
    lat, lon = 0.0, 0.0
    epsg, site_xy = _site(lat, lon)
    ring = [
        (900.0, -100.0),
        (1100.0, -100.0),
        (1100.0, 100.0),
        (900.0, 100.0),
        (900.0, -100.0),
    ]
    coords = _to_lonlat(epsg, site_xy, ring)
    feature = Feature(
        osm_id=9401,
        osm_type="way",
        name="Scenario Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=coords,
        closed=True,
        geom="area",
    )
    water_pack.sector_water_share(
        [feature],
        epsg=epsg,
        site_xy=site_xy,
        ring_m=(500.0, 2000.0),
    )
