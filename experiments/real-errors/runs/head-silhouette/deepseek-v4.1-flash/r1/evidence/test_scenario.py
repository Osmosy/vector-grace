from __future__ import annotations

import numpy as np

from geosite import islands, silhouette


def _cover_with_ring(*, radius_deg: float = 0.02, ring_m: float = 500.0,
                     cell_m: float = 10.0, width_m: float = 400.0) -> dict:
    n = int(2 * radius_deg * 111320.0 / cell_m)
    arr = np.zeros((n, n), dtype="uint8")
    xs = (np.arange(n) + 0.5) * cell_m - n * cell_m / 2.0
    ys = n * cell_m / 2.0 - (np.arange(n) + 0.5) * cell_m
    dist = np.hypot(xs[None, :], ys[:, None])
    ring = (dist >= ring_m) & (dist <= ring_m + width_m)
    arr[ring] = 80
    arr[~ring & (dist < ring_m)] = 50
    arr[(dist > ring_m + width_m)] = 50
    top = radius_deg
    left = -radius_deg
    transform = (cell_m / 111320.0, 0.0, left, 0.0, -cell_m / 111320.0, top)
    return {"array": arr, "transform": transform, "tile": "synthetic", "cached": True}


def _fraction_cover(columns: int, tile: str) -> dict:
    arr = np.zeros((10, 10), dtype="uint8")
    arr[:, :columns] = 80
    return {
        "array": arr,
        "transform": (0.1, 0.0, -0.5, 0.0, -0.1, 0.5),
        "tile": tile,
        "cached": True,
    }


def _square(cx: float, cy: float, half: float):
    return [
        (cx - half, cy - half),
        (cx + half, cy - half),
        (cx + half, cy + half),
        (cx - half, cy + half),
        (cx - half, cy - half),
    ]


def _geometry(coords):
    return [{"lon": x, "lat": y} for x, y in coords]


def test_worldcover_fraction_probe():
    silhouette.water_from_cover(
        _fraction_cover(6, "probe60"),
        crs="EPSG:3857",
        n=1,
        cell_m=111319.49079327357,
        x0=0.0,
        y0=0.0,
        threshold=0.5,
    )
    silhouette.water_from_cover(
        _fraction_cover(4, "probe40"),
        crs="EPSG:3857",
        n=1,
        cell_m=111319.49079327357,
        x0=0.0,
        y0=0.0,
        threshold=0.5,
    )


def test_sea_query_probe():
    silhouette.sea_query(40.706, -74.009, 5000)


def test_sea_non_sea_way_probe():
    payload = {"elements": [{
        "type": "way",
        "id": 99,
        "tags": {"natural": "wood"},
        "geometry": _geometry(_square(0.0, 0.0, 0.004)),
    }]}
    silhouette.sea_polygons_from_payload(payload, lat=0.0, lon=0.0, radius_m=2000)


def test_sea_relation_with_hole_probe():
    a, b, c, d = (-0.004, -0.004), (0.004, -0.004), (0.004, 0.004), (-0.004, 0.004)
    e, f, g, h = (-0.0015, -0.0015), (0.0015, -0.0015), (0.0015, 0.0015), (-0.0015, 0.0015)
    payload = {"elements": [{
        "type": "relation",
        "id": 21,
        "tags": {"type": "multipolygon", "natural": "bay", "name": "Bay with island"},
        "members": [
            {"type": "way", "ref": 31, "role": "outer",
             "geometry": _geometry((a, b, c))},
            {"type": "way", "ref": 32, "role": "outer",
             "geometry": _geometry((c, d, a))},
            {"type": "way", "ref": 33, "role": "inner",
             "geometry": _geometry((e, f, g, h, e))},
        ],
    }]}
    silhouette.sea_polygons_from_payload(payload, lat=0.0, lon=0.0, radius_m=2000)


def test_worldcover_only_below_ten_probe():
    silhouette.build(
        0.0,
        0.0,
        2.0,
        cell_m=5.0,
        cover=_cover_with_ring(),
        offline=True,
    )


def test_svg_with_ampersand_probe(tmp_path):
    sem = silhouette.build(
        0.0,
        0.0,
        2.0,
        cell_m=30.0,
        cover=_cover_with_ring(),
        offline=True,
    )
    silhouette.write_all(sem, tmp_path / "amp", title="A & B")


def test_bridge_geojson_probe(tmp_path):
    n = 135
    cell = 30.0
    half = n * cell / 2.0
    xs = (np.arange(n) + 0.5) * cell - half
    ys = half - (np.arange(n) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)
    dist = np.hypot(x, y)

    land = (dist <= 330.0) | (dist >= 1200.0)
    bridge = (np.abs(y) < 1e-6) & (x >= 0.0) & (x <= 1300.0)
    land = land | bridge
    water = ~land

    found = islands.islands_from_mask(
        water,
        n=n,
        cell_m=cell,
        x0=0.0,
        y0=0.0,
        crs="EPSG:3857",
        lat=0.0,
        lon=0.0,
        features=[],
        names=None,
    )
    sem = silhouette.Silhouette(
        lat=0.0,
        lon=0.0,
        radius_km=half / 1000.0,
        cell_m=cell,
        crs="EPSG:3857",
        n=n,
        x0=0.0,
        y0=0.0,
        water=water,
        sources=["synthetic"],
        agree=None,
        islands=found,
        channels=None,
        primary="osm",
        rule="single_source",
    )
    silhouette.write_all(sem, tmp_path / "bridge", title="Bridge")
