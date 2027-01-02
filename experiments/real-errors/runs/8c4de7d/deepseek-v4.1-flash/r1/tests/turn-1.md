<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 31434, "completion_tokens": 57697, "total_tokens": 89131, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 1024, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 53534, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.07836554, "allowance": 0.04701933, "tokens": {"input": 30410, "output": 57697, "reasoning": 53534, "cache_read": 1024, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к воде, склейке OSM, вратам, потоку и сборке water.geojson."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from geosite import cli, water
from geosite.water import Feature, MergedLine

EPSG = 32630
LAT, LON = 51.5, -0.1


def _feature(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name or osm_id}-{kind}-{osm_id}"
    return f


def _merged(name, coords, kind="river", *, hidden=False, hidden_share=0.0, key=None):
    return MergedLine(key or f"osm-{name}-{kind}", name, kind, coords, 1, hidden, hidden_share)


def _way_element(osm_id, name, coords, tags=None):
    all_tags = {"waterway": "river"}
    all_tags.update(tags or {})
    if name is not None:
        all_tags["name"] = name
    return {
        "type": "way",
        "id": osm_id,
        "tags": all_tags,
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
    }


def _payload(*elements):
    return {"elements": list(elements)}


def _rel_to_lonlat(lat, lon, epsg, rel_coords):
    from pyproj import Transformer

    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    sx, sy = fwd.transform(lon, lat)
    coords = [inv.transform(sx + dx, sy + dy) for dx, dy in rel_coords]
    return np.array([sx, sy], dtype=float), coords


def _loop_ring():
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = np.radians(angle)
        pts.append((1200.0 * np.sin(a), 1200.0 * (1.0 - np.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    return np.array(pts, dtype=float)


def test_merge_stitches_piece_to_head():
    # Требование: куски одного водотока с разрывом не больше max_gap_m сшиваются по ближайшим концам, с какой бы стороны от самого длинного куска они ни примыкали.
    a = _feature("R", [(0.0000, 0.0), (0.0010, 0.0)], osm_id=1)
    b = _feature("R", [(0.0011, 0.0), (0.0021, 0.0), (0.0031, 0.0)], osm_id=2)
    c = _feature("R", [(0.0032, 0.0), (0.0042, 0.0)], osm_id=3)

    merged = water.merge_by_name([a, b, c])

    assert len(merged) == 1


def test_split_merge_reports_ways_per_line():
    # Требование: при разрыве больше max_gap_m куски остаются отдельными линиями, и число ways каждой линии равно числу вошедших в неё кусков.
    a = _feature("R", [(0.0, 0.0), (0.001, 0.0)], osm_id=1)
    b = _feature("R", [(0.05, 0.0), (0.051, 0.0)], osm_id=2)

    merged = water.merge_by_name([a, b])

    assert len(merged) == 2
    assert sorted(m.ways for m in merged) == [1, 1]


def test_anonymous_water_keeps_name_none():
    # Требование: безымянный водоток не получает выдуманное имя — поле name остаётся None, а анонимные куски не склеиваются.
    a = _feature(None, [(0.0, 0.0), (0.0005, 0.0)], osm_id=1)
    b = _feature(None, [(0.0006, 0.0), (0.0010, 0.0)], osm_id=2)

    merged = water.merge_by_name([a, b])

    assert len(merged) == 2
    assert [m.name for m in merged] == [None, None]


def test_circle_crossing_with_both_endpoints_outside():
    # Требование: пересечения ломаной с кругом радиуса 2 км находятся на каждом отрезке; хорда, у которой оба конца вне круга, пересекает окружность дважды.
    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]])

    cross = water._crossings_with_circle(pts, 2000.0)

    assert len(cross) == 2
    assert sorted(float(p[0]) for p in cross) == pytest.approx([-2000.0, 2000.0])


def test_loop_exposes_site_inside():
    # Требование: у найденной петли пользователь видит поле site_inside — лежит ли участок внутри её контура.
    ring = _loop_ring()

    inside = water._detect_loop(ring - np.array([0.0, 1200.0]))
    outside = water._detect_loop(ring - np.array([0.0, -600.0]))

    assert inside is not None
    assert outside is not None
    assert inside.get("site_inside") is True
    assert outside.get("site_inside") is False


def test_outflow_visibility_measured_from_site(monkeypatch):
    # Требование: видимость ухода воды считается по прямой видимости из точки участка с глазом 2 м, а не из начала координат.
    site_xy, coords = _rel_to_lonlat(LAT, LON, EPSG, [(0.0, 0.0), (10000.0, 0.0)])
    feature = _merged("VisRiver", coords)

    captured = {}

    def fake_mouth(grid, exit_pt, flow_pt, site_xy_arg, **kwargs):
        return {
            "_x": float(site_xy_arg[0] + 8000.0),
            "_y": float(site_xy_arg[1]),
            "closure_index": None,
        }

    def fake_line_of_sight(grid, start, end, **kwargs):
        captured["start"] = np.asarray(start, dtype=float).copy()
        captured["end"] = np.asarray(end, dtype=float).copy()
        return False

    monkeypatch.setattr(water, "_water_mouth", fake_mouth)
    monkeypatch.setattr(water, "_line_of_sight", fake_line_of_sight)

    metric = water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=object(),
    )

    assert metric is not None
    assert np.allclose(captured["start"], site_xy)
    assert metric.outflow_visible is False


def test_tidal_osm_tag_selects_flow_rule_two():
    # Требование: для приливной реки направление течения выбирается правилом 2 (решает OSM), с уверенностью medium.
    site_xy, coords = _rel_to_lonlat(LAT, LON, EPSG, [(100.0, 0.0), (300.0, 0.0)])
    payload = _payload(
        _way_element(1, "TidalZzz", coords, {"tidal": "yes"}),
    )

    metrics = water.measure_water(
        LAT, LON,
        epsg=EPSG,
        grid=None,
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
        wide_payload={},
    )

    assert len(metrics) == 1
    metric = metrics[0]
    assert metric.tidal is True
    assert metric.flow_rule == 2
    assert metric.flow_confidence == "medium"


def test_tidal_tag_found_across_name_aliases():
    # Требование: тег OSM tidal относится ко всему склеенному водотоку, даже если его куски названы «River X» и «The X».
    site_xy, coords = _rel_to_lonlat(
        LAT, LON, EPSG,
        [(100.0, 0.0), (300.0, 0.0), (500.0, 0.0), (520.0, 0.0), (700.0, 0.0)],
    )
    long_coords = coords[:3]
    short_coords = coords[3:]
    payload = _payload(
        _way_element(1, "River Zzz", long_coords),
        _way_element(2, "The Zzz", short_coords, {"tidal": "yes"}),
    )

    metrics = water.measure_water(
        LAT, LON,
        epsg=EPSG,
        grid=None,
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
        wide_payload={},
    )

    assert len(metrics) == 1
    assert metrics[0].tidal is True


def test_water_geometry_matches_package_ids(monkeypatch):
    # Требование: геометрия для water.geojson записывается под тем же id, что объект в пакете, и соответствует именно этому водотоку.
    site_xy, coords = _rel_to_lonlat(
        LAT, LON, EPSG,
        [(800.0, 0.0), (900.0, 0.0), (100.0, 0.0), (200.0, 0.0)],
    )
    far_coords = coords[:2]
    near_coords = coords[2:]
    payload = _payload(
        _way_element(1, "FarBrook", far_coords),
        _way_element(2, "NearBrook", near_coords),
    )
    monkeypatch.setattr(cli.water, "fetch_raw", lambda *args, **kwargs: payload)

    measured = {
        "x0": float(site_xy[0]),
        "y0": float(site_xy[1]),
        "grid_macro": None,
    }
    place = SimpleNamespace(lat=LAT, lon=LON)

    result = cli._measure_water(place, measured, EPSG)
    near_obj = next(obj for obj in result["water"] if obj.name == "NearBrook")
    geom = result["water_geometry"][near_obj.id]

    assert np.allclose(np.asarray(geom, dtype=float), np.asarray(near_coords, dtype=float))


def test_flow_agreement_is_per_watercourse():
    # Требование: поле flow_agree сообщает, совпало ли направление OSM с уклоном рельефа для данного водотока, а не глобальную долю по всей выгрузке.
    rel_a = [(100.0 + i * 100.0, 0.0) for i in range(10)]
    rel_b = [(1000.0 - i * 100.0, 1000.0) for i in range(10)]
    site_xy, coords = _rel_to_lonlat(LAT, LON, EPSG, rel_a + rel_b)
    coords_a = coords[:len(rel_a)]
    coords_b = coords[len(rel_a):]
    payload = _payload(
        _way_element(1, "DownhillBrook", coords_a),
        _way_element(2, "UphillBrook", coords_b),
    )

    class GradGrid:
        def __init__(self, sx):
            self.sx = sx

        def point_value(self, x, y):
            return 1000.0 - 0.1 * (x - self.sx)

    metrics = water.measure_water(
        LAT, LON,
        epsg=EPSG,
        grid=GradGrid(float(site_xy[0])),
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
        wide_payload={},
    )
    by_name = {m.name: m for m in metrics}
    down = by_name["DownhillBrook"]

    assert down.flow_osm_dir == "downstream_toward_end"
    assert down.flow_dem_dir == "downstream_toward_end"
    assert down.flow_agree is True


def test_water_mouth_takes_max_bank_height_and_caps_side():
    # Требование: высота борта — максимум превышения по всему профилю до 3 км; если вторая сторона не поднялась на 20 м, ширина равна 3 км, width_capped=true и уверенность low.
    class MouthGrid:
        def __init__(self, x0):
            self.x0 = x0

        def point_value(self, x, y):
            d = x - self.x0
            if d > 0.0:
                if 2300.0 <= d <= 2600.0:
                    return 150.0
                if d >= 1850.0:
                    return 130.0
            return 100.0

    site_xy = np.array([1000.0, 1000.0])
    mouth = water._water_mouth(
        MouthGrid(1000.0),
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        site_xy,
    )

    assert mouth["width_m"] == pytest.approx(4850.0)
    assert mouth["left_hill_m"] == pytest.approx(0.0)
    assert mouth["right_hill_m"] == pytest.approx(50.0)
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["closure_index"] is not None
    assert mouth["closure_confidence"] == "low"


def test_confluence_counts_near_common_endpoint():
    # Требование: совпадающие концы линий в пределах 0.5 м считаются слиянием, даже если отрезки не пересекаются внутри.
    from pyproj import Transformer

    a = _feature("A", [(-0.100, 51.5), (-0.098, 51.5)], osm_id=101)
    b = _feature("B", [(-0.098, 51.500003), (-0.097, 51.501)], osm_id=102)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    site_xy = np.array(tr.transform(-0.098, 51.5))

    result = water.find_confluences([a, b], site_xy=site_xy, epsg=EPSG, radius_m=5000.0)

    a_key = next(key for key in result if "A" in key)
    assert len(result[a_key]) == 1
    assert result[a_key][0]["dist_m"] < 1.0
<<<FILE bugs.json
{
  "test_merge_stitches_piece_to_head": "merge_by_name наращивает цепочку только с хвоста: кусок, примыкающий к началу самого длинного куска, не сшивается, хотя разрыв меньше max_gap_m.",
  "test_split_merge_reports_ways_per_line": "При разрыве длинной цепочки последняя отдельная линия получает ways, равное общему числу всех кусков имени, а не числу кусков в ней.",
  "test_anonymous_water_keeps_name_none": "Безымянный водоток получает выдуманное имя вида «#osm_id» вместо None.",
  "test_circle_crossing_with_both_endpoints_outside": "_crossings_with_circle пропускает отрезок, у которого оба конца вне круга, хотя такой отрезок может пересечь окружность дважды.",
  "test_loop_exposes_site_inside": "Результат _detect_loop не содержит обещанного поля site_inside; вместо него пишется site_position, поэтому по полю пакета нельзя узнать, лежит ли участок внутри контура петли.",
  "test_outflow_visibility_measured_from_site": "measure_feature передаёт в _line_of_sight начало (0, 0) вместо координат участка site_xy, поэтому видимость ухода воды считается не из точки участка.",
  "test_tidal_osm_tag_selects_flow_rule_two": "Тег tidal теряется при склейке в MergedLine и применяется уже после выбора правила течения: приливная река получает правило 5, а не правило 2.",
  "test_tidal_tag_found_across_name_aliases": "_resolve_tidal_by_tags сравнивает имена кусков точно, поэтому тег tidal куска «The X» не находится у склеенного водотока с отображаемым именем «River X».",
  "test_water_geometry_matches_package_ids": "Геометрия water.geojson строится zip-ом отсортированного и схлопнутого списка metrics с неотсортированным списком merge_by_name; id объекта в пакете получает геометрию другого водотока.",
  "test_flow_agreement_is_per_watercourse": "measure_water перезаписывает flow_agree каждого водотока глобальным условием flow_convention_share >= 0.6, уничтожая попарное согласие OSM и рельефа для конкретной реки."
}
>>>
