from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.dem import DemGrid

LAT = 51.5
LON = -0.1
CRS = 32630


def _crs_str(crs: int) -> str:
    return f"EPSG:{crs}"


def _site_xy(lat: float, lon: float, crs: int) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", _crs_str(crs), always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y], dtype=float)


def _local_to_lonlat(lat: float, lon: float, crs: int,
                     local_points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    sx, sy = _site_xy(lat, lon, crs)
    inv = Transformer.from_crs(_crs_str(crs), "EPSG:4326", always_xy=True)
    out = []
    for x, y in local_points:
        lo, la = inv.transform(sx + x, sy + y)
        out.append((float(lo), float(la)))
    return out


def test_probe_query_kinds_geometry_and_auxiliary():
    water._query(LAT, LON, 8000)

    water._kind_of({"natural": "water", "water": "river", "_probe": "area_river"})
    water._kind_of({"waterway": "river", "_probe": "river"})

    water._geom_of({"natural": "water", "_probe": "natural_water"}, True)
    water._geom_of({"waterway": "river", "_probe": "closed_river"}, True)
    water._geom_of({"waterway": "river", "area": "no", "_probe": "area_no"}, True)

    water.loop_confidence(4.0, 240.0, 0.10)
    water.loop_confidence(3.1, 200.0, 0.055)
    water.loop_confidence(3.5, 220.0, 0.065)

    water.truncated({"remark": "runtime error", "_probe": "remark"})
    water.truncated({"elements": [], "_probe": "clean"})

    water.merge_payloads([
        {
            "elements": [{"type": "way", "id": 1}],
            "remark": "timeout",
        },
        {
            "elements": [{"type": "way", "id": 1}, {"type": "way", "id": 2}],
        },
    ])

    sectors = []
    for name in geo.MOUNTAINS:
        sectors.append({
            "mountain": name,
            "rings": [
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": 120.0 if name == "午" else 5.0},
            ],
        })
    cli._model_facing({"sectors": sectors})

    empty_sectors = []
    for name in geo.MOUNTAINS:
        empty_sectors.append({
            "mountain": name,
            "rings": [
                {"max_rel_elev_m": None},
                {"max_rel_elev_m": None},
                {"max_rel_elev_m": None},
            ],
        })
    cli._model_facing({"sectors": empty_sectors})


def test_probe_sparse_segments_and_coast():
    sxy = _site_xy(LAT, LON, CRS)

    coords_cov = _local_to_lonlat(LAT, LON, CRS, [(-10000.0, 1000.0), (10000.0, 1000.0)])
    water._coverage_m(coords_cov, sxy, CRS, 2000.0)

    pts = np.array([[-15000.0, 0.0], [0.0, 0.0], [15000.0, 0.0]], dtype=float)
    water.clip_runs_near(pts, 12000.0)

    coast_line = _local_to_lonlat(LAT, LON, CRS, [(-12000.0, 500.0), (12000.0, 500.0)])
    payload = {
        "elements": [{
            "type": "way",
            "id": 880001,
            "geometry": [
                {"lon": coast_line[0][0], "lat": coast_line[0][1]},
                {"lon": coast_line[1][0], "lat": coast_line[1][1]},
            ],
        }]
    }
    water.clip_coast(payload, LAT, LON, max_m=9000.0)
    water._coast_distance_m([coast_line], [(LON, LAT)])


def test_probe_relations_area_holes_and_feature_contracts():
    sxy = _site_xy(LAT, LON, CRS)

    members = []
    for i in range(12):
        cx = (i - 5.5) * 120.0
        corners = [
            (cx - 30.0, -30.0),
            (cx + 30.0, -30.0),
            (cx + 30.0, 30.0),
            (cx - 30.0, 30.0),
            (cx - 30.0, -30.0),
        ]
        ll = _local_to_lonlat(LAT, LON, CRS, corners)
        geom = [{"lon": lo, "lat": la} for lo, la in ll]
        members.append({
            "type": "way",
            "ref": 900000 + i,
            "role": "outer",
            "geometry": geom,
        })
    relation = {
        "type": "relation",
        "id": 990001,
        "tags": {"natural": "water"},
        "members": members,
    }
    water._assemble_relation(relation, lat=LAT, lon=LON, radius_m=8000.0)

    outer_local = [
        (-500.0, -500.0),
        (500.0, -500.0),
        (500.0, 500.0),
        (-500.0, 500.0),
        (-500.0, -500.0),
    ]
    hole_local = [
        (-100.0, -100.0),
        (100.0, -100.0),
        (100.0, 100.0),
        (-100.0, 100.0),
        (-100.0, -100.0),
    ]
    outer_ll = _local_to_lonlat(LAT, LON, CRS, outer_local)
    hole_ll = _local_to_lonlat(LAT, LON, CRS, hole_local)
    pond = water.Feature(
        osm_id=880010,
        osm_type="way",
        name="Probe Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=outer_ll,
        closed=True,
        geom="area",
        holes=[hole_ll],
        source="probe",
    )
    water.measure_feature(
        pond, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    outside_ll = _local_to_lonlat(LAT, LON, CRS, [(5000.0, 0.0), (0.0, 5000.0)])
    outside = water.Feature(
        osm_id=880011,
        osm_type="way",
        name="Probe Outside",
        kind="river",
        tags={"waterway": "river"},
        coords=outside_ll,
        closed=False,
        geom="line",
        source="probe",
    )
    water.measure_feature(
        outside, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    line_ll = _local_to_lonlat(LAT, LON, CRS, [(-1000.0, 0.0), (1000.0, 0.0)])

    tidal_feature = water.Feature(
        osm_id=880012,
        osm_type="way",
        name="Probe Tidal River",
        kind="river",
        tags={"waterway": "river", "tidal": "yes"},
        coords=line_ll,
        closed=False,
        geom="line",
        source="probe",
    )
    water.measure_feature(
        tidal_feature, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    hidden = water.Feature(
        osm_id=880013,
        osm_type="way",
        name="Probe Hidden River",
        kind="river",
        tags={"waterway": "river"},
        coords=line_ll,
        closed=False,
        geom="line",
        source="probe",
        hidden_share=0.9,
    )
    water.measure_feature(
        hidden, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    visible = water.Feature(
        osm_id=880014,
        osm_type="way",
        name="Probe Surface River",
        kind="river",
        tags={"waterway": "river"},
        coords=line_ll,
        closed=False,
        geom="line",
        source="probe",
        hidden_share=0.3,
    )
    water.measure_feature(
        visible, site_xy=sxy, lat=LAT, lon=LON, crs=CRS, grid=None,
        in_radius_m=2000.0, meso_radius_m=8000.0,
    )


def _flat_grid(n: int, res: float) -> DemGrid:
    data = np.zeros((n, n), dtype="float32")
    return DemGrid(
        data,
        Affine(res, 0.0, 0.0, 0.0, -res, n * res),
        f"EPSG:{CRS}",
        float(res),
    )


def test_probe_water_mouth_full_and_grid_edge():
    res = 50.0

    n_big = 161
    center_big = n_big * res / 2.0
    big = _flat_grid(n_big, res)
    water._water_mouth(
        big,
        np.array([0.0, 0.0]),
        np.array([-100.0, 0.0]),
        np.array([center_big, center_big]),
        offset_deg=0.0,
    )

    n_small = 41
    center_small = n_small * res / 2.0
    small = _flat_grid(n_small, res)
    water._water_mouth(
        small,
        np.array([0.0, 0.0]),
        np.array([-100.0, 0.0]),
        np.array([center_small, center_small]),
        offset_deg=0.0,
    )


def test_probe_fetch_raw_keeps_remark(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "osm")
    water.CACHE_DIR.mkdir(parents=True, exist_ok=True)

    base = {
        "version": 0.6,
        "generator": "probe",
        "remark": "runtime error: query timed out",
        "elements": [
            {"type": "way", "id": 770001, "tags": {"waterway": "river"}},
        ],
    }
    cache_path = water._cache_path(LAT, LON, 8000)
    cache_path.write_text(json.dumps(base), encoding="utf-8")

    extra = {
        "type": "relation",
        "id": 770002,
        "tags": {"waterway": "river"},
        "members": [],
    }
    monkeypatch.setattr(
        water,
        "relation_ways",
        lambda *a, **k: [extra],
    )

    water.fetch_raw(LAT, LON, 8000, allow_network=False)
