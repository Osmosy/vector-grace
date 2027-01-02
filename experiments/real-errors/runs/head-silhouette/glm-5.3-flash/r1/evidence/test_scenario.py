"""Сценарные вызовы силуэта: только вызывают код, без assert. Все записи пишет provers.py."""
from __future__ import annotations

import numpy as np
import pytest

from geosite import silhouette


def _cover_with_ring(*, radius_deg: float = 0.02, ring_m: float = 500.0, cell_m: float = 10.0,
                     width_m: float = 400.0) -> dict:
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


def _square(cx: float, cy: float, half: float) -> list[tuple[float, float]]:
    return [(cx - half, cy - half), (cx + half, cy - half),
            (cx + half, cy + half), (cx - half, cy + half), (cx - half, cy - half)]


def test_scenario_build_radii(tmp_path):
    for radius in (2.0, 5.0, 10.0, 25.0, 50.0):
        silhouette.build(0.0, 0.0, radius, cover=_cover_with_ring(), offline=True)


def test_scenario_bad_radius():
    # радиус вне набора: силуэт не должен построиться. Запись о неуспехе не нужна —
    # требование проверяется отсутствием SIL.BUILD с ok=true для 15 км (none-условие)
    # и совпадением набора RADII_KM с документированным (SIL.RADII от prove_build).
    try:
        silhouette.build(0.0, 0.0, 15.0, cover=_cover_with_ring(), offline=True)
    except Exception:
        pass


def test_scenario_single_source(tmp_path):
    sem = silhouette.build(0.0, 0.0, 10.0, cover=_cover_with_ring(), offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Синтетика")


def test_scenario_two_sources_cell10(tmp_path):
    from geosite.water import Feature
    lake = Feature(1, "way", "Озеро", "lake", {}, _square(0.0, 0.0, 0.01), True, "area")
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=10.0, cover=_cover_with_ring(),
                           features=[lake], offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Два источника")


def test_scenario_two_sources_cell5(tmp_path):
    from geosite.water import Feature
    lake = Feature(1, "way", "Озеро", "lake", {}, _square(0.0, 0.0, 0.01), True, "area")
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=5.0, cover=_cover_with_ring(),
                           features=[lake], offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Мелкий шаг")


def test_scenario_cover_only_cell5(tmp_path):
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=5.0, cover=_cover_with_ring(), offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Только покров")


def test_scenario_osm_only(tmp_path):
    from geosite.water import Feature
    outer, inner = _square(0.0, 0.0, 0.01), _square(0.0, 0.0, 0.003)
    lake = Feature(1, "way", "Озеро с островом", "lake", {}, outer, True, "area", holes=[inner])
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=30.0, features=[lake], offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Только OSM")


def test_scenario_sea_way_and_relation(tmp_path):
    outer = _square(0.0, 0.0, 0.004)
    way_payload = {"elements": [{
        "type": "way", "id": 10, "tags": {"natural": "bay", "name": "Test Bay"},
        "geometry": [{"lon": x, "lat": y} for x, y in outer]}]}
    silhouette.sea_polygons_from_payload(way_payload, lat=0.0, lon=0.0, radius_m=2000)

    a, b, c, d = (-0.004, -0.004), (0.004, -0.004), (0.004, 0.004), (-0.004, 0.004)
    relation = {"elements": [{
        "type": "relation", "id": 20,
        "tags": {"type": "multipolygon", "natural": "bay", "name": "Test Bay"},
        "members": [
            {"type": "way", "ref": 1, "role": "outer",
             "geometry": [{"lon": p[0], "lat": p[1]} for p in (a, b, c)]},
            {"type": "way", "ref": 2, "role": "outer",
             "geometry": [{"lon": p[0], "lat": p[1]} for p in (c, d, a)]},
        ]}]}
    rel_polys = silhouette.sea_polygons_from_payload(relation, lat=0.0, lon=0.0, radius_m=2000)
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=30.0, sea_polygons=rel_polys, offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Море")
