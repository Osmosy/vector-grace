from __future__ import annotations

import json
import math
from types import SimpleNamespace

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.dem import DemGrid


def _site_xy(lat: float, lon: float, epsg: int) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y])


def _from_rel(site_xy: np.ndarray, epsg: int, rel: list[tuple[float, float]]) -> list[tuple[float, float]]:
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    out = []
    for dx, dy in rel:
        lon, lat = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        out.append((float(lon), float(lat)))
    return out


def _feature(name: str, coords: list[tuple[float, float]], kind: str = "river", tags: dict | None = None) -> water.Feature:
    return water.Feature(
        osm_id=1,
        osm_type="way",
        name=name,
        kind=kind,
        tags=tags or {"waterway": kind},
        coords=coords,
        closed=False,
    )


def _flat_grid(site_xy: np.ndarray, epsg: int, n: int = 401, res: float = 50.0) -> DemGrid:
    data = np.full((n, n), 100.0, dtype="float32")
    center = n * res / 2.0
    affine = Affine(
        res, 0, float(site_xy[0]) - center,
        0, -res, float(site_xy[1]) + center,
    )
    return DemGrid(data, affine, f"EPSG:{epsg}", res)


def _ring_with_neck() -> np.ndarray:
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1.0 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    return np.array(pts, dtype=float)


def test_merge_head_attach_probe():
    # Второй кусок примыкает к началу длинного, а не к его хвосту.
    a = _feature("ProbeHead", [(-0.100, 51.500), (-0.090, 51.500)])
    b = _feature("ProbeHead", [(-0.102, 51.500), (-0.100, 51.500)])
    water.merge_by_name(features=[a, b])


def test_loop_outside_through_measure_feature_probe():
    lat, lon = 51.5, 0.0
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _site_xy(lat, lon, epsg)
    ring = _ring_with_neck() - np.array([0.0, -600.0])
    coords = _from_rel(site_xy, epsg, [(float(x), float(y)) for x, y in ring])
    feature = _feature("LoopProbe", coords)
    water.measure_feature(
        feature=feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_line_of_sight_from_site_probe():
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _site_xy(lat, lon, epsg)
    grid = _flat_grid(site_xy, epsg)
    rel = [(0.0, -1000.0 + i * 1000.0) for i in range(11)]
    coords = _from_rel(site_xy, epsg, rel)
    feature = _feature("LOSProbe", coords)
    water.measure_feature(
        feature=feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        meso_radius_m=8000.0,
    )


def test_mouth_profile_curved_probe():
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _site_xy(lat, lon, epsg)
    grid = _flat_grid(site_xy, epsg)
    rel = [
        (0.0, -1000.0), (0.0, 0.0), (0.0, 2000.0), (0.0, 4000.0),
        (0.0, 6000.0), (0.0, 7500.0), (1000.0, 7800.0),
        (2000.0, 7900.0), (3000.0, 7950.0), (4000.0, 8000.0),
    ]
    coords = _from_rel(site_xy, epsg, rel)
    feature = _feature("CurvedMouthProbe", coords)
    water.measure_feature(
        feature=feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        meso_radius_m=8000.0,
    )


def test_measure_water_geometry_and_tidal_alias_probe():
    """Сценарий для сверки water_geometry с id объектов.

    Четыре независимых водотока проходят сквозь круг 2 км (crossings_2km >= 2),
    идут с разными nearest_m и нарочно вставлены в порядке, не совпадающем
    с сортировкой по близости. Плюс пара «River/The Tideprobe» с тегом tidal
    и примыканием (склейка в одну линию).
    """
    lat, lon = 52.1234, 13.5678
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _site_xy(lat, lon, epsg)

    # (name, rel_coords, extra_tags) — порядок: Delta (500), Alpha (300), Beta (400), Tideprobe (600)
    specs = [
        ("Probe Delta", [(-2500.0, -500.0), (0.0, -500.0), (2500.0, -500.0)], {}),
        ("Probe Alpha", [(-2500.0, -300.0), (0.0, -300.0), (2500.0, -300.0)], {}),
        ("Probe Beta", [(-2500.0, -400.0), (0.0, -400.0), (2500.0, -400.0)], {}),
        ("River Tideprobe", [(-2500.0, -600.0), (0.0, -600.0)], {}),
        ("The Tideprobe", [(0.0, -600.0), (2500.0, -600.0)], {"tidal": "yes"}),
    ]

    elements = []
    for idx, (name, rel, extra_tags) in enumerate(specs, start=1):
        coords = _from_rel(site_xy, epsg, rel)
        tags = {"waterway": "river", "name": name}
        tags.update(extra_tags)
        elements.append({
            "type": "way",
            "id": idx,
            "geometry": [{"lon": float(lo), "lat": float(la)} for lo, la in coords],
            "tags": tags,
        })
    payload = {"elements": elements}

    path = water._cache_path(lat, lon, 8000)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    grid = _flat_grid(site_xy, epsg)
    try:
        r = SimpleNamespace(
            lat=lat, lon=lon, display_name="probe", input="probe",
            kind="point", resolved_by="test", alternatives=[], precision="point",
        )
        measured = {"x0": float(site_xy[0]), "y0": float(site_xy[1]), "grid_macro": grid}
        cli._measure_water(r=r, measured=measured, epsg=epsg)
    finally:
        try:
            path.unlink()
        except FileNotFoundError:
            pass

    water.measure_water(
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )


def test_model_facing_probe():
    sectors = []
    for idx, name in enumerate(geo.MOUNTAINS):
        rings = [{"max_rel_elev_m": 0.0} for _ in range(4)]
        if idx == 5:
            rings[2]["max_rel_elev_m"] = 123.0
        sectors.append({"mountain": name, "rings": rings})
    cli._model_facing(measured={"sectors": sectors})
