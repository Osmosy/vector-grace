<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 75991, "completion_tokens": 49163, "total_tokens": 125154, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 46444, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04089645, "allowance": 0.02453787, "tokens": {"input": 75991, "output": 49163, "reasoning": 46444, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import geo, pack, water
from geosite.dem import DemGrid

LAT = 51.5138
LON = -0.0984
EPSG = 32630


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x0, y0 = tr.transform(LON, LAT)
    return float(x0), float(y0)


def _lonlat_points(offsets, x0, y0):
    inv = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    return [inv.transform(x0 + dx, y0 + dy) for dx, dy in offsets]


def _line(coords, *, name="R", kind="river", tags=None, hidden_share=0.0):
    return water.MergedLine(
        key=f"osm-{name}-{kind}",
        name=name,
        kind=kind,
        coords=list(coords),
        ways=1,
        hidden=False,
        hidden_share=hidden_share,
        uid=f"osm-{name}-{kind}-0",
        tags=tags or {"waterway": kind},
    )


def test_overpass_query_fetches_landuse_water_polygon_ways():
    # Требование: вода берётся из замкнутых полигонов OSM, включая
    # landuse=reservoir и landuse=basin; поэтому запрос Overpass обязан забирать и way.
    q = water._query(LAT, LON, 8000)
    assert f'way(around:8000,{LAT},{LON})["landuse"' in q


def test_relation_multipolygon_keeps_all_outer_faces():
    # Требование: площадное отношение OSM собирается целиком из всех внешних колец
    # (у Темзы их 88), а не только из первых нескольких.
    x0, y0 = _site_xy()
    members = []
    for i in range(10):
        lon = LON + (i - 4.5) * 0.001
        lat = LAT
        d = 0.0001
        ring = [
            (lon - d, lat - d),
            (lon + d, lat - d),
            (lon + d, lat + d),
            (lon - d, lat + d),
            (lon - d, lat - d),
        ]
        members.append({
            "type": "way",
            "role": "outer",
            "geometry": [{"lon": x, "lat": y} for x, y in ring],
        })
    payload = {
        "elements": [{
            "type": "relation",
            "id": 7001,
            "tags": {"natural": "water", "name": "Ten lakes"},
            "members": members,
        }]
    }
    features = water.parse_features(payload, lat=LAT, lon=LON, radius_m=8000.0)
    assert len(features) == 10


def test_circle_crossings_find_segment_passing_through():
    # Требование: пересечения ломаной с окружностью должны находиться, даже если
    # оба конца отрезка снаружи, а сам отрезок проходит сквозь круг.
    pts = np.array([[-5000.0, 0.0], [5000.0, 0.0]])
    crossings = water._crossings_with_circle(pts, 2000.0)
    assert len(crossings) == 2
    xs = sorted(float(p[0]) for p in crossings)
    assert xs[0] == pytest.approx(-2000.0, abs=1.0)
    assert xs[1] == pytest.approx(2000.0, abs=1.0)


def test_length_in_two_km_uses_clipped_length_not_midpoint():
    # Требование: length_2km_m — это длина русла, лежащая внутри круга 2 км,
    # а не сумма целых отрезков по признаку «середина внутри круга».
    x0, y0 = _site_xy()
    coords = _lonlat_points([(-5000.0, 0.0), (5000.0, 0.0)], x0, y0)
    covered = water._coverage_m(coords, np.array([x0, y0]), EPSG, 2000.0)
    assert covered == pytest.approx(4000.0, rel=0.01)


def test_zero_coverage_omits_in_and_out_mountains_even_if_they_differ():
    # Требование I-07b: если length_2km_m == 0, русла в круге 2 км нет вовсе,
    # поэтому in_mountain/out_mountain не пишутся независимо от их значений.
    x0, y0 = _site_xy()
    offsets = [(-3000.0 + i * 500.0, 3000.0) for i in range(13)]
    coords = _lonlat_points(offsets, x0, y0)
    line = _line(coords, name="Far river")
    metric = water.measure_feature(
        line,
        site_xy=np.array([x0, y0]),
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=None,
    )
    assert metric.length_2km_m == 0.0
    assert metric.in_mountain is None and metric.out_mountain is None


def test_trim_water_keeps_object_at_zero_distance():
    # Требование: в пакет попадают реки до 3 км от участка; вода с nearest_m == 0
    # находится прямо у участка и не может быть отброшена.
    item = SimpleNamespace(geom="line", kind="river", nearest_m=0.0, confluences=[])
    kept = pack.trim_water([item])
    assert kept == [item]


def test_nearest_direction_uses_nearest_point_on_segment():
    # Требование: nearest_azimuth_deg/nearest_mountain описывают направление
    # на ближайшую точку русла, а не на случайную вершину ближайшего отрезка.
    x0, y0 = _site_xy()
    coords = _lonlat_points([(-5000.0, 1000.0), (5000.0, 1000.0)], x0, y0)
    line = _line(coords, name="Parallel river")
    metric = water.measure_feature(
        line,
        site_xy=np.array([x0, y0]),
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=None,
    )
    assert metric.nearest_m == pytest.approx(1000.0, abs=2.0)
    assert geo.angle_distance(metric.nearest_azimuth_deg, 0.0) < 2.0


def test_outflow_visibility_starts_from_site():
    # Требование: видимость ухода воды — прямая видимость по рельефу из точки
    # участка с глазом 2 м; на ровной плоскости выход воды виден.
    x0, y0 = _site_xy()
    n = 441
    res = 50.0
    half = n * res / 2.0
    grid = DemGrid(
        np.zeros((n, n), dtype="float32"),
        Affine(res, 0.0, x0 - half, 0.0, -res, y0 + half),
        f"EPSG:{EPSG}",
        res,
    )
    coords = _lonlat_points([(-9000.0, 0.0), (0.0, 0.0), (9000.0, 0.0)], x0, y0)
    line = _line(coords, name="Thames")
    metric = water.measure_feature(
        line,
        site_xy=np.array([x0, y0]),
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=grid,
    )
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_v_valley_closure_index_matches_documented_formula():
    # Требование: V-долина со склонами 30° даёт closure_index около 0.97;
    # ширина и высоты бортов считаются по формуле из docs/calc/water_mouth.md.
    n = 141
    res = 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2.0
    ys = (np.arange(n) + 0.5) * res
    xx, _ = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    grid = DemGrid(
        z.astype("float32"),
        Affine(res, 0.0, 0.0, 0.0, -res, n * res),
        f"EPSG:{EPSG}",
        res,
    )
    site_xy = np.array([n * res / 2.0, n * res / 2.0])
    mouth = water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        site_xy,
    )
    assert mouth["closure_index"] == pytest.approx(0.97, abs=0.02)
    assert mouth["width_capped"] is False
>>>
<<<FILE bugs.json
{
  "test_overpass_query_fetches_landuse_water_polygon_ways": "Запрос Overpass не включает way с landuse=reservoir|basin, хотя обещано считать такие полигоны воды.",
  "test_relation_multipolygon_keeps_all_outer_faces": "_assemble_relation по умолчанию ограничивает отношение восемью полигонами (limit=8), поэтому остальные внешние кольца теряются и площадь воды занижается.",
  "test_circle_crossings_find_segment_passing_through": "_crossings_with_circle пропускает отрезок, у которого оба конца вне круга, даже если отрезок проходит через круг: проверяется только знак произведения радиальных расстояний, но не расстояние до отрезка.",
  "test_length_in_two_km_uses_clipped_length_not_midpoint": "_coverage_m прибавляет всю длину отрезка, если его середина внутри круга, вместо длины части отрезка внутри круга; length_2km_m получается неверной.",
  "test_zero_coverage_omits_in_and_out_mountains_even_if_they_differ": "При length_2km_m=0 вход и выход обнуляются только если in_mountain совпал с out_mountain; I-07b требует не писать их вовсе при отсутствии русла в круге 2 км.",
  "test_trim_water_keeps_object_at_zero_distance": "trim_water вычисляет nearest = item.nearest_m or 1e9, поэтому вода с nearest_m=0.0 считается бесконечно далёкой и выбрасывается из пакета.",
  "test_nearest_direction_uses_nearest_point_on_segment": "nearest_azimuth_deg и nearest_mountain считаются по первой вершине ближайшего отрезка, а не по ближайшей точке на ломаной.",
  "test_outflow_visibility_starts_from_site": "_line_of_sight вызывается с началом в (0,0) координат UTM вместо абсолютных координат участка site_xy, поэтому видимость ухода воды почти всегда получается null."
}
>>>
