<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 44498, "completion_tokens": 57705, "total_tokens": 102203, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 54594}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0825954, "allowance": 0.04955724, "tokens": {"input": 44498, "output": 57705, "reasoning": 54594, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, water
from geosite.dem import DemGrid
from geosite.water import Feature, WaterMetrics

_LAT = 51.5138
_LON = -0.0984
_EPSG = 32630


def _site_utm() -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{_EPSG}", always_xy=True)
    x, y = tr.transform(_LON, _LAT)
    return np.array([float(x), float(y)])


def _way_payload_utm(abs_points, *, name: str = "Test River", osm_id: int = 1) -> dict:
    inv = Transformer.from_crs(f"EPSG:{_EPSG}", "EPSG:4326", always_xy=True)
    geometry = []
    for x, y in abs_points:
        lon, lat = inv.transform(float(x), float(y))
        geometry.append({"lon": lon, "lat": lat})
    return {
        "elements": [{
            "type": "way",
            "id": osm_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": geometry,
        }]
    }


def _metric(name: str, kind: str, nearest_m: float, *,
            hidden_share: float | None = None,
            visible: bool | None = None) -> WaterMetrics:
    return WaterMetrics(
        id=f"osm-{name}-{kind}-{nearest_m}",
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
        source="openstreetmap",
        hidden_share=hidden_share,
        visible=visible,
        coords=[(-0.1, _LAT), (-0.09, _LAT)],
    )


class _Resolved:
    lat = _LAT
    lon = _LON
    precision = "district"


def test_cli_osm_file_payload_is_used_for_metrics(monkeypatch):
    # Требование: сохранённый ответ Overpass, переданный как payload/--osm-file,
    # используется для метрик воды и не требует обращения к сети или кешу.
    site = _site_utm()
    payload = _way_payload_utm(
        [site + np.array([500.0, 0.0]), site + np.array([1500.0, 0.0])],
        name="Test River",
    )

    def forbidden_fetch(*args, **kwargs):
        raise AssertionError("fetch_raw вызван, хотя payload уже передан")

    monkeypatch.setattr(cli.water, "fetch_raw", forbidden_fetch)
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(cli.hydro, "assign", lambda *a, **k: [])

    measured = {"x0": float(site[0]), "y0": float(site[1]), "grid_macro": None}
    out = cli._measure_water(_Resolved(), measured, _EPSG, payload=payload)

    assert out.get("water_error") is None
    assert out.get("water_count") == 1
    assert out["water"][0].name == "Test River"


def test_crossings_2km_counts_segment_crossing_circle():
    # Требование: поле crossings_2km должно считать пересечения русла с кругом 2 км,
    # даже если оба узла одного отрезка лежат вне круга, а сам отрезок его пересекает.
    site = _site_utm()
    payload = _way_payload_utm(
        [site + np.array([-3000.0, 0.0]), site + np.array([3000.0, 0.0])],
        name="Long Segment River",
    )
    metrics = water.measure_water(
        _LAT, _LON, epsg=_EPSG, grid=None, site_xy=site, radius_m=8000,
        payload=payload, allow_network=False,
    )
    assert len(metrics) == 1
    assert metrics[0].crossings_2km == 2


def test_measure_water_keeps_long_segment_crossing_window():
    # Требование: окно склейки/измерения сохраняет часть русла внутри окна,
    # даже если оба конца одного прямого way лежат за пределами окна.
    site = _site_utm()
    payload = _way_payload_utm(
        [site + np.array([-20000.0, 0.0]), site + np.array([20000.0, 0.0])],
        name="Very Long River",
    )
    metrics = water.measure_water(
        _LAT, _LON, epsg=_EPSG, grid=None, site_xy=site, radius_m=8000,
        payload=payload, allow_network=False,
    )
    assert len(metrics) == 1
    assert metrics[0].nearest_m <= 1.0


def test_water_area_polygons_are_queried_and_parsed():
    # Требование: доля воды считается по замкнутым полигонам water=*,
    # natural=water, landuse=reservoir и landuse=basin; они должны запрашиваться и разбираться.
    ring = [
        {"lon": 0.0, "lat": 0.0},
        {"lon": 0.01, "lat": 0.0},
        {"lon": 0.01, "lat": 0.01},
        {"lon": 0.0, "lat": 0.01},
        {"lon": 0.0, "lat": 0.0},
    ]
    payload = {
        "elements": [
            {"type": "way", "id": 101, "tags": {"landuse": "reservoir"}, "geometry": ring},
            {"type": "way", "id": 102, "tags": {"water": "pond"}, "geometry": ring},
        ]
    }

    features = water.parse_features(payload)
    assert len(features) == 2
    assert all(f.closed for f in features)

    query = water._query(_LAT, _LON, 8000)
    assert '"landuse"' in query


def test_dedupe_confluences_keeps_distinct_mountains():
    # Требование: схлопываются только дубли одной и той же точки слияния;
    # два разных слияния с одинаковым именем реки и близким расстоянием до участка
    # должны остаться отдельными записями.
    items = [
        {"dist_m": 1000.0, "mountain": "子", "with": "osm-trib-river", "kind": "confluence"},
        {"dist_m": 1040.0, "mountain": "午", "with": "osm-trib-river", "kind": "confluence"},
    ]
    out = water._dedupe_confluences(items, merge_m=50.0)
    assert len(out) == 2


def test_merge_distant_pieces_count_own_ways():
    # Требование: при разрыве больше допустимого получаются отдельные склеенные линии,
    # и каждая линия считает только собственные OSM ways.
    a = Feature(1, "way", "R", "river", {}, [(-0.10, 51.50), (-0.099, 51.50)], False)
    b = Feature(2, "way", "R", "river", {}, [(-0.05, 51.50), (-0.049, 51.50)], False)

    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    assert [line.ways for line in merged] == [1, 1]


def test_one_entry_per_name_marks_whole_line_culvert():
    # Требование: труба — свойство всей линии: если итоговый hidden_share >= 0.8,
    # запись должна иметь kind=culvert и visible=false, а не kind ближайшего куска.
    nearest_open = _metric("Fleet", "river", 100.0, hidden_share=0.1, visible=True)
    farther_buried = _metric("Fleet", "culvert", 200.0, hidden_share=0.93, visible=False)

    out = water._one_entry_per_name([nearest_open, farther_buried])
    assert len(out) == 1
    assert out[0].hidden_share >= 0.8
    assert out[0].visible is False
    assert out[0].kind == "culvert"


def test_outflow_visibility_uses_site_not_grid_origin():
    # Требование: видимость ухода воды считается из точки участка (глаз 2 м),
    # а не из начала координат сетки/UTM.
    res = 50.0
    n = 500
    xmin = -5000.0
    ymax = 20000.0

    cols = np.arange(n, dtype=float) * res + xmin
    rows = ymax - np.arange(n, dtype=float) * res
    xx = cols[None, :]
    yy = rows[:, None]

    data = np.zeros((n, n), dtype="float32")
    # Гряда на пути (0,0) -> точка выхода, но не на пути участок -> точка выхода.
    data[(xx > 500.0) & (xx < 6500.0) & (yy > 500.0) & (yy < 4000.0)] = 100.0

    grid = DemGrid(
        data,
        Affine(res, 0.0, xmin, 0.0, -res, ymax),
        f"EPSG:{_EPSG}",
        res,
    )

    inv = Transformer.from_crs(f"EPSG:{_EPSG}", "EPSG:4326", always_xy=True)
    site_x, site_y = 5000.0, 5000.0
    site_lon, site_lat = inv.transform(site_x, site_y)

    rel_x = np.arange(-9000.0, 9001.0, 700.0)
    coords = [inv.transform(site_x + float(dx), site_y) for dx in rel_x]
    line = water.MergedLine(
        "osm-test-river", "Test River", "river", coords, 1, False, 0.0,
        uid="test-visibility", tags={},
    )

    metric = water.measure_feature(
        line,
        site_xy=np.array([site_x, site_y]),
        lat=site_lat,
        lon=site_lon,
        epsg=_EPSG,
        grid=grid,
    )

    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True
>>>

<<<FILE bugs.json
{
  "test_cli_osm_file_payload_is_used_for_metrics": "cli._measure_water не передаёт payload в water.measure_water: при заданном --osm-file метрики воды берутся через fetch_raw, а не из переданного ответа Overpass.",
  "test_crossings_2km_counts_segment_crossing_circle": "_crossings_with_circle пропускает отрезок, оба конца которого вне круга, даже если он пересекает круг; crossings_2km получает 0 вместо 2.",
  "test_measure_water_keeps_long_segment_crossing_window": "clip_near отбрасывает отрезок с обоими концами вне окна, хотя отрезок пересекает окно; длинный прямой way через участок теряется.",
  "test_water_area_polygons_are_queried_and_parsed": "parse_features/_kind_of не признают water=* и landuse=reservoir/basin водными полигонами, а _query не запрашивает landuse=reservoir/basin.",
  "test_dedupe_confluences_keeps_distinct_mountains": "_dedupe_confluences схлопывает слияния только по совпадению with и близости dist_m, не учитывая разные горы/точки, и теряет реальное второе слияние.",
  "test_merge_distant_pieces_count_own_ways": "merge_by_name присваивает второму и последующим разорванным кускам накопленное число ways (например, 2 вместо 1).",
  "test_one_entry_per_name_marks_whole_line_culvert": "_one_entry_per_name после выбора max hidden_share >= 0.8 обновляет visible, но не kind; труба всей линии остаётся kind=river.",
  "test_outflow_visibility_uses_site_not_grid_origin": "measure_feature вызывает _line_of_sight от координат (0,0) вместо site_xy; видимость ухода воды считается из чужой точки."
}
>>>
