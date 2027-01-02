<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 78832, "completion_tokens": 68992, "total_tokens": 147824, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 78592, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 64354, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04166698, "allowance": 0.02500019, "tokens": {"input": 240, "output": 68992, "reasoning": 64354, "cache_read": 78592, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модулей воды и калибровки, не покрытых нынешними тестами."""

from __future__ import annotations

import urllib.error

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water
from geosite.water import Feature, MergedLine

SITE_LAT = 51.5
SITE_LON = -0.1
CRS = 32630


def _xy_for(lat: float, lon: float) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{CRS}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y], dtype=float)


def _site_xy() -> np.ndarray:
    return _xy_for(SITE_LAT, SITE_LON)


def _coords_from_offsets(offsets, lat: float = SITE_LAT, lon: float = SITE_LON):
    sx, sy = _xy_for(lat, lon)
    inv = Transformer.from_crs(f"EPSG:{CRS}", "EPSG:4326", always_xy=True)
    return [(float(lon2), float(lat2))
            for lon2, lat2 in (inv.transform(sx + dx, sy + dy) for dx, dy in offsets)]


def _line(coords, name="R", kind="river", tags=None, hidden_share=None):
    return MergedLine(
        key=f"osm-{name}-{kind}",
        name=name,
        kind=kind,
        coords=list(coords),
        ways=1,
        hidden=False,
        hidden_share=hidden_share,
        tags=dict(tags or {}),
    )


def _ring_offsets(half: float):
    return [(-half, -half), (half, -half), (half, half), (-half, half), (-half, -half)]


def _area_feature(name: str, outer_half: float, hole_half: float | None = None):
    outer = _coords_from_offsets(_ring_offsets(outer_half))
    holes = []
    if hole_half is not None:
        holes.append(_coords_from_offsets(_ring_offsets(hole_half)))
    return Feature(
        osm_id=1,
        osm_type="way",
        name=name,
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=holes,
    )


def _osm_way_lonlat(osm_id: int, name: str, coords, *, tidal: bool = False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {
        "type": "way",
        "id": osm_id,
        "tags": tags,
        "geometry": [{"lon": float(lon), "lat": float(lat)} for lon, lat in coords],
    }


class _ZeroGrid:
    def point_value(self, x, y):
        return 0.0


def _dense_path(vertices, step: float = 50.0) -> np.ndarray:
    out = []
    for (x1, y1), (x2, y2) in zip(vertices, vertices[1:]):
        dx, dy = x2 - x1, y2 - y1
        dist = float(np.hypot(dx, dy))
        n = max(1, int(round(dist / step)))
        for k in range(n):
            t = k / n
            out.append((x1 + dx * t, y1 + dy * t))
    out.append(vertices[-1])
    return np.array(out, dtype=float)


# Требование (docs/calc/invariants.md, I-07a): length_2km_m — длина русла внутри круга 2 км,
# а не длина целого отрезка, у которого середина случайно оказалась внутри круга.
def test_length_2km_counts_only_part_of_segment_inside_circle():
    site_xy = _site_xy()
    coords = _coords_from_offsets([(-3000.0, 0.0), (3000.0, 0.0)])
    metric = water.measure_feature(
        _line(coords),
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        crs=CRS,
        grid=None,
    )
    assert metric is not None
    assert 3900.0 <= metric.length_2km_m <= 4100.0


# Требование (docs/calc/water_share.md): отношение-мультиполигон OSM собирается целиком;
# нигде не обещано молча оставлять только первые восемь полигонов отношения.
def test_relation_multipolygon_is_not_capped_at_eight():
    members = []
    for i in range(10):
        lon = SITE_LON - 0.0045 + i * 0.001
        lat = SITE_LAT
        d = 0.0002
        ring = [
            (lon - d, lat - d),
            (lon + d, lat - d),
            (lon + d, lat + d),
            (lon - d, lat + d),
            (lon - d, lat - d),
        ]
        members.append({
            "type": "way",
            "ref": 100 + i,
            "role": "outer",
            "geometry": [{"lon": x, "lat": y} for x, y in ring],
        })
    payload = {
        "elements": [{
            "type": "relation",
            "id": 900,
            "tags": {"natural": "water", "water": "lake", "name": "Many"},
            "members": members,
        }]
    }
    features = water.parse_features(payload, lat=SITE_LAT, lon=SITE_LON, radius_m=8000)
    assert len(features) == 10


# Требование (docs/calc/water_share.md): площадь считается за вычетом дыр;
# остров внутри озера — суша, поэтому точка на острове не находится внутри воды.
def test_site_on_island_is_not_inside_water():
    site_xy = _site_xy()
    lake = _area_feature("Island Lake", outer_half=100.0, hole_half=10.0)
    metric = water.measure_feature(
        lake,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        crs=CRS,
        grid=None,
    )
    assert metric is not None
    assert metric.site_inside is False


# Требование (find_waterbody_links, E-022): вход русла в водоём определяется по контуру воды;
# дыра мультиполигона — остров, а не вода, поэтому русло внутри острова в водоём не впадает.
def test_river_ending_on_island_does_not_link_to_lake():
    site_xy = _site_xy()
    lake = _area_feature("Island Lake", outer_half=100.0, hole_half=20.0)
    stream_coords = _coords_from_offsets([(-15.0, 0.0), (0.0, 0.0)])
    stream = Feature(
        osm_id=2,
        osm_type="way",
        name="Stream",
        kind="river",
        tags={"waterway": "river"},
        coords=stream_coords,
        closed=False,
        geom="line",
    )
    links = water.find_waterbody_links(
        [stream, lake],
        site_xy=site_xy,
        crs=CRS,
        radius_m=8000.0,
    )
    assert not any(links.values())


# Требование (docs/calc/water_mouth.md, п. 1): профиль строится поперёк течения
# в точке выхода воды, то есть направление берётся по локальному участку русла у выхода.
def test_water_mouth_profile_uses_local_flow_at_exit(monkeypatch):
    site_xy = _site_xy()
    coords = _coords_from_offsets([
        (3000.0, 0.0),
        (3000.0, 4000.0),
        (0.0, 7000.0),
        (0.0, 9000.0),
    ])
    captured = {}

    def fake_mouth(grid, exit_pt, flow_pt, site_xy_arg, offset_deg=0.0, **kwargs):
        captured["exit"] = np.array(exit_pt, dtype=float)
        captured["flow_pt"] = np.array(flow_pt, dtype=float)
        return {
            "mountain": "子",
            "width_m": 0.0,
            "closure_index": None,
            "closure_confidence": "low",
            "_x": float(site_xy_arg[0] + exit_pt[0]),
            "_y": float(site_xy_arg[1] + exit_pt[1]),
        }

    monkeypatch.setattr(water, "_water_mouth", fake_mouth)
    monkeypatch.setattr(water, "_line_of_sight", lambda *a, **k: True)

    water.measure_feature(
        _line(coords),
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        crs=CRS,
        grid=_ZeroGrid(),
    )

    assert captured
    direction = captured["exit"] - captured["flow_pt"]
    assert abs(direction[0]) <= 0.1 * max(abs(direction[1]), 1.0)


# Требование (README, «Видимость ухода воды»): прямая видимость считается из точки участка
# с глазом 2 м, а не из начала координат проекции.
def test_outflow_visibility_starts_at_site(monkeypatch):
    site_xy = _site_xy()
    coords = _coords_from_offsets([(3000.0, 0.0), (0.0, 9000.0)])
    captured = {}

    def fake_mouth(grid, exit_pt, flow_pt, site_xy_arg, offset_deg=0.0, **kwargs):
        return {
            "mountain": "子",
            "width_m": 0.0,
            "closure_index": None,
            "closure_confidence": "low",
            "_x": float(site_xy_arg[0] + 1234.0),
            "_y": float(site_xy_arg[1] - 432.0),
        }

    def fake_los(grid, start, end, **kwargs):
        captured["start"] = np.array(start, dtype=float)
        captured["end"] = np.array(end, dtype=float)
        return True

    monkeypatch.setattr(water, "_water_mouth", fake_mouth)
    monkeypatch.setattr(water, "_line_of_sight", fake_los)

    water.measure_feature(
        _line(coords),
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        crs=CRS,
        grid=_ZeroGrid(),
    )

    assert captured
    assert np.allclose(captured["start"], site_xy, atol=1.0)


# Требование (README, «Направление течения»): приливная река — решает OSM, правило 2;
# если приливность установлена по широкой выгрузке, правило течения тоже должно стать 2.
def test_tidal_reach_resolution_sets_flow_rule_two():
    lat, lon = 51.5138, -0.0984
    site_xy = _xy_for(lat, lon)
    limit = (51.431, -0.308)
    between = [
        (
            limit[0] + (lat - limit[0]) * k / 6,
            limit[1] + (lon - limit[1]) * k / 6,
        )
        for k in range(1, 6)
    ]
    narrow_points = between[3:] + [(lat, lon)]
    wide_points = [limit] + between + [(lat, lon)]
    narrow_coords = [(p[1], p[0]) for p in narrow_points]
    wide_coords = [(p[1], p[0]) for p in wide_points]
    narrow = {"elements": [_osm_way_lonlat(1, "River Thames", narrow_coords)]}
    wide = {"elements": [_osm_way_lonlat(1, "River Thames", wide_coords)]}

    metrics = water.measure_water(
        lat,
        lon,
        crs=CRS,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        payload=narrow,
        wide_payload=wide,
        allow_network=False,
    )
    thames = next(m for m in metrics if m.name == "River Thames")
    assert thames.tidal is True
    assert thames.flow_rule == 2


# Требование (_ask): пустой ответ Overpass принимается только после того, как его дали
# все зеркала; отказ одного зеркала нельзя выдать за подтверждённую пустоту.
def test_empty_overpass_response_requires_all_mirrors_empty(monkeypatch):
    class EmptyResponse:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return b'{"elements": []}'

    def fake_urlopen(req, timeout=0):
        if "known-empty" in req.full_url:
            return EmptyResponse()
        raise urllib.error.URLError("mirror down")

    monkeypatch.setattr(water, "MIRRORS", ["http://known-empty", "http://down"])
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *a, **k: None)

    with pytest.raises(RuntimeError):
        water._ask("query", retries=1)


# Требование (README, «Излучина»): это минимальный разрыв между двумя частями русла,
# разнесёнными по длине не менее чем на 1.5 км, а не пара с максимальным ratio.
def test_loop_reports_minimum_gap_between_reaches():
    path = _dense_path([
        (0.0, 0.0),
        (0.0, 1000.0),
        (500.0, 1000.0),
        (500.0, 0.0),
        (500.0, -500.0),
        (3500.0, -500.0),
        (3500.0, 3500.0),
        (4500.0, 3500.0),
        (4500.0, -500.0),
    ])
    loop = water._detect_loop(path)
    assert loop is not None
    assert 450.0 <= loop["gap_m"] <= 550.0


# Требование (WaterMetrics.nearest_azimuth_deg и nearest_mountain): сторона участка
# определяется по ближайшей точке русла, то есть по проекции на отрезок, а не по его концу.
def test_nearest_azimuth_uses_nearest_point_on_segment():
    site_xy = _site_xy()
    coords = _coords_from_offsets([(5000.0, -5000.0), (5000.0, 5000.0)])
    metric = water.measure_feature(
        _line(coords),
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        crs=CRS,
        grid=None,
    )
    assert metric is not None
    delta = abs((metric.nearest_azimuth_deg - 90.0 + 180.0) % 360.0 - 180.0)
    assert delta < 10.0


# Требование (_resolve_tidal_by_tags и склейка по нормализованному имени): тег приливности
# берётся у куска той же реки, даже если имена различаются как «River X» и «The X».
def test_tidal_tag_resolution_uses_normalized_river_name(monkeypatch, tmp_path):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "osm-cache")
    site_xy = _site_xy()
    near = _coords_from_offsets([(-300.0, 0.0), (100.0, 0.0)])
    far = _coords_from_offsets([(130.0, 0.0), (330.0, 0.0)])
    payload = {
        "elements": [
            _osm_way_lonlat(1, "River Alpha", near, tidal=False),
            _osm_way_lonlat(2, "The Alpha", far, tidal=True),
        ]
    }

    metrics = water.measure_water(
        SITE_LAT,
        SITE_LON,
        crs=CRS,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        payload=payload,
        allow_network=False,
    )
    metric = next(m for m in metrics if m.geom == "line")
    assert metric.tidal is True
    assert metric.tidal_source == "osm_tag"
<<<FILE bugs.json
{
  "test_length_2km_counts_only_part_of_segment_inside_circle": "length_2km_m считается через _coverage_m: учитывается весь отрезок, если его середина внутри круга 2 км, а не только часть отрезка внутри круга",
  "test_relation_multipolygon_is_not_capped_at_eight": "_assemble_relation молча обрезает отношение-мультиполигон до 8 полигонов (limit=8), хотя отношение должно собираться целиком",
  "test_site_on_island_is_not_inside_water": "_measure_waterbody проверяет site_inside только по внешнему кольцу и игнорирует holes, поэтому точка на острове внутри озера считается находящейся внутри воды",
  "test_river_ending_on_island_does_not_link_to_lake": "find_waterbody_links строит Polygon без holes, поэтому русло внутри острова-дыры ошибочно считается входящим в водоём",
  "test_water_mouth_profile_uses_local_flow_at_exit": "measure_feature передаёт в _water_mouth ближайшую к участку вершину русла вместо направления локального участка у точки выхода, поэтому профиль строится не поперёк течения в устье",
  "test_outflow_visibility_starts_at_site": "measure_feature вызывает _line_of_sight от np.zeros(2) вместо site_xy, поэтому прямая видимость считается не из точки участка",
  "test_tidal_reach_resolution_sets_flow_rule_two": "_resolve_tidal_by_reach меняет tidal на true уже после выбора правила течения и не обновляет flow_rule, поэтому приливная река остаётся с правилом 5 вместо 2",
  "test_empty_overpass_response_requires_all_mirrors_empty": "_ask возвращает пустой ответ, если его дало хотя бы одно зеркало, даже когда другие зеркала недоступны; обещано принимать пустоту только после подтверждения всеми зеркалами",
  "test_loop_reports_minimum_gap_between_reaches": "_detect_loop сортирует кандидатов по убыванию ratio и выбирает максимальный ratio, хотя требованием является минимальный разрыв между частями русла, разнесёнными по длине не менее 1.5 км",
  "test_nearest_azimuth_uses_nearest_point_on_segment": "measure_feature берёт азимут по первой вершине ближайшего сегмента (pts[nearest_seg]), а не по ближайшей точке проекции на сегмент",
  "test_tidal_tag_resolution_uses_normalized_river_name": "_resolve_tidal_by_tags сравнивает feature.name и metric.name точно, без нормализации, поэтому тег tidal у «The Alpha» не находится для склеенной реки «River Alpha»"
}
>>>
