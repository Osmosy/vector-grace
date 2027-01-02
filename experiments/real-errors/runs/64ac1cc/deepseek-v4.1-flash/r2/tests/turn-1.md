<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 52884, "completion_tokens": 53756, "total_tokens": 106640, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 50470, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0401862, "allowance": 0.02411172, "tokens": {"input": 52884, "output": 53756, "reasoning": 50470, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Требования к измерению воды: проверки, дополняющие существующие тесты."""

from __future__ import annotations

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water

LAT = 51.5138
LON = -0.0984
EPSG = 32630


def _site_xy() -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x, y = tr.transform(LON, LAT)
    return np.array([x, y], dtype=float)


def _offset_to_lonlat(offsets: list[tuple[float, float]]) -> list[tuple[float, float]]:
    x0, y0 = _site_xy()
    inv = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    out: list[tuple[float, float]] = []
    for dx, dy in offsets:
        lon, lat = inv.transform(float(x0 + dx), float(y0 + dy))
        out.append((lon, lat))
    return out


def _way(
    osm_id: int,
    name: str,
    offsets: list[tuple[float, float]],
    extra_tags: dict | None = None,
) -> dict:
    tags = {"waterway": "river", "name": name}
    if extra_tags:
        tags.update(extra_tags)
    return {
        "type": "way",
        "id": osm_id,
        "tags": tags,
        "geometry": [
            {"lon": lon, "lat": lat}
            for lon, lat in _offset_to_lonlat(offsets)
        ],
    }


def _measure(payload: dict):
    return water.measure_water(
        LAT,
        LON,
        epsg=EPSG,
        grid=None,
        site_xy=_site_xy(),
        payload=payload,
        allow_network=False,
    )


def test_river_crossing_measurement_window_without_inside_node_is_kept():
    # Требование: река, пересекающая окно замера, должна измеряться; обрезка окном
    # не может удалить всю линию только потому, что её узлы лежат за пределами окна.
    payload = {
        "elements": [
            _way(1, "Through Window Test River", [(-20000.0, 0.0), (20000.0, 0.0)])
        ]
    }
    metrics = _measure(payload)
    rivers = [m for m in metrics if m.name == "Through Window Test River"]
    assert rivers, "река, проходящая через участок, пропала после обрезки окном"
    assert rivers[0].nearest_m < 1.0


def test_zero_length_in_two_km_circle_clears_in_and_out_mountains():
    # Требование I-07b: при length_2km_m = 0 русла в круге 2 км нет вовсе,
    # поэтому in_mountain и out_mountain не пишутся, а причина —
    # «вне круга выборки».
    payload = {
        "elements": [
            _way(1, "Zero Coverage Test River", [(-1500.0, 4000.0), (1500.0, 4000.0)])
        ]
    }
    metrics = _measure(payload)
    river = [m for m in metrics if m.name == "Zero Coverage Test River"][0]
    assert river.length_2km_m == 0.0
    assert river.in_mountain is None
    assert river.out_mountain is None
    assert river.same_mountain_reason == "вне круга выборки"


def test_length_in_two_km_circle_is_measured_for_clipped_segment():
    # Требование I-07a: length_2km_m — длина русла именно внутри круга 2 км,
    # а не длина отрезка, у которого середина случайно оказалась внутри круга.
    site = _site_xy()
    x0, y0 = float(site[0]), float(site[1])
    inv = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    lon0, lat0 = inv.transform(x0 - 5000.0, y0)
    lon1, lat1 = inv.transform(x0 + 3000.0, y0)
    coords = [(lon0, lat0), (lon1, lat1)]

    length = water._coverage_m(coords, site, EPSG, 2000.0)
    assert length == pytest.approx(4000.0, abs=10.0)


def test_nearest_water_side_uses_projection_not_segment_start_vertex():
    # Требование: сторона участка, ближайшая гора и азимут воды определяются
    # по ближайшей точке ломаной русла, а не по начальной вершине ближайшего отрезка.
    payload = {
        "elements": [
            _way(1, "Side Projection Test River", [(5000.0, 500.0), (-5000.0, 500.0)])
        ]
    }
    metrics = _measure(payload)
    river = [m for m in metrics if m.name == "Side Projection Test River"][0]

    assert river.nearest_m == pytest.approx(500.0, abs=5.0)
    # Ближайшая точка русла — (0, 500), то есть строго к северу от участка.
    assert river.nearest_azimuth_deg == pytest.approx(0.0, abs=2.0)


def test_circle_crossings_found_for_segment_with_both_endpoints_outside():
    # Требование: вход и выход русла через круг определяются как пересечения
    # ломаной с окружностью; отрезок с концами снаружи может пересекать круг дважды.
    pts = np.array([[-5000.0, 0.0], [5000.0, 0.0]], dtype=float)
    hits = water._crossings_with_circle(pts, 2000.0)

    assert len(hits) == 2
    xs = sorted(float(hit[0]) for hit in hits)
    assert xs[0] == pytest.approx(-2000.0, abs=1.0)
    assert xs[1] == pytest.approx(2000.0, abs=1.0)


def test_merge_uses_piece_nearest_by_geometry_for_tags():
    # Требование: теги склейки (в частности приливность) берутся у куска,
    # ближайшего к участку по геометрии русла, а не по расстоянию до его вершин.
    long_coords = _offset_to_lonlat([(-5000.0, 0.0), (5000.0, 0.0)])
    short_coords = _offset_to_lonlat([(-50.0, 200.0), (50.0, 200.0)])
    long_way = water.Feature(
        osm_id=1,
        osm_type="way",
        name="Tagged Projection River",
        kind="river",
        tags={"waterway": "river", "name": "Tagged Projection River", "tidal": "yes"},
        coords=long_coords,
        closed=False,
        geom="line",
    )
    short_way = water.Feature(
        osm_id=2,
        osm_type="way",
        name="Tagged Projection River",
        kind="river",
        tags={"waterway": "river", "name": "Tagged Projection River", "tidal": "no"},
        coords=short_coords,
        closed=False,
        geom="line",
    )

    merged = water.merge_by_name([long_way, short_way], near=(LAT, LON))
    longest = max(merged, key=lambda line: water._line_len(line.coords))
    assert longest.tags.get("tidal") == "yes"


def test_tidal_tag_is_not_taken_from_farther_tagged_piece_when_nearest_piece_has_no_tag():
    # Требование: тег приливности берётся у куска, ближайшего к участку;
    # если у ближайшего куска тега нет и таблица молчит, tidal остаётся null,
    # а не берётся с более дальнего куска той же реки.
    payload = {
        "elements": [
            _way(1, "Probe Tidal Test Brook", [(500.0, 0.0), (1000.0, 0.0)]),
            _way(
                2,
                "Probe Tidal Test Brook",
                [(1000.0, 0.0), (1500.0, 0.0)],
                {"tidal": "yes"},
            ),
        ]
    }
    metrics = _measure(payload)
    river = [m for m in metrics if m.name == "Probe Tidal Test Brook"][0]
    assert river.tidal is None


def test_water_query_requests_documented_area_polygons():
    # Требование: вода по полигонам OSM включает замкнутые водоёмы
    # landuse=reservoir и landuse=basin, поэтому запрос к Overpass обязан их выбирать.
    query = water._query(LAT, LON, 8000)
    assert "landuse" in query
    assert "reservoir" in query
    assert "basin" in query


def test_loop_detected_for_valid_geometry_with_few_nodes():
    # Требование: петля определяется по ratio >= 3, повороту >= 180°
    # и площади кольца >= 0.05·gap²; число вершин входа не входит в условие.
    pts = np.array(
        [
            [-750.0, -1000.0],
            [-750.0, 1000.0],
            [750.0, 1000.0],
            [750.0, -1000.0],
        ],
        dtype=float,
    )
    loop = water._detect_loop(pts)

    assert loop is not None
    assert loop["is_loop"] is True
    assert loop["ratio"] >= 3.0


def test_confluences_are_measured_through_the_whole_water_radius():
    # Требование: слияния водотоков измеряются в радиусе воды участка (8 км)
    # и собираются по всем кускам, а не только у воды ближе 3 км.
    payload = {
        "elements": [
            _way(1, "Alpha Far Test River", [(-1000.0, 4000.0), (1000.0, 4000.0)]),
            _way(2, "Beta Far Test River", [(0.0, 3200.0), (0.0, 4800.0)]),
        ]
    }
    metrics = _measure(payload)
    alpha = [m for m in metrics if m.name == "Alpha Far Test River"][0]
    beta = [m for m in metrics if m.name == "Beta Far Test River"][0]

    assert alpha.nearest_m < 8000.0
    assert beta.nearest_m < 8000.0
    assert alpha.confluences
    assert beta.confluences
>>> 
<<<FILE bugs.json
{
  "test_river_crossing_measurement_window_without_inside_node_is_kept": "clip_runs_near отбирает только вершины внутри окна: отрезок, пересекающий окно замера без узлов внутри, целиком выбрасывается, и река через участок исчезает из метрик.",
  "test_zero_length_in_two_km_circle_clears_in_and_out_mountains": "При length_2km_m = 0 очистка in_mountain/out_mountain и причина «вне круга выборки» выполняются только внутри условия in_mountain == out_mountain; если концы далёкого куска лежат в разных горах, поля ошибочно заполняются.",
  "test_length_in_two_km_circle_is_measured_for_clipped_segment": "_coverage_m считает весь отрезок по попаданию его середины в круг 2 км, а не фактическую длину части отрезка внутри круга.",
  "test_nearest_water_side_uses_projection_not_segment_start_vertex": "Ближайший азимут, сторона и точка для тегов берутся по pts[nearest_seg] — начальной вершине ближайшего отрезка, а не по проекции участка на этот отрезок.",
  "test_circle_crossings_found_for_segment_with_both_endpoints_outside": "_crossings_with_circle пропускает отрезок, у которого оба конца вне круга, даже если сам отрезок проходит через круг и должен дать два пересечения.",
  "test_merge_uses_piece_nearest_by_geometry_for_tags": "merge_by_name выбирает кусок с тегами по минимуму расстояния до его вершин, поэтому длинный кусок, проходящий рядом с участком, проигрывает более далёкому куску с близкой вершиной.",
  "test_tidal_tag_is_not_taken_from_farther_tagged_piece_when_nearest_piece_has_no_tag": "_resolve_tidal_by_tags ищет ближайший кусок только среди кусков, имеющих тег tidal, и берёт тег с более дальней части реки, хотя ближайший к участку кусок тега не имеет.",
  "test_water_query_requests_documented_area_polygons": "Overpass-запрос воды не выбирает landuse=reservoir и landuse=basin, хотя эти полигоны входят в документированный источник площадной воды.",
  "test_loop_detected_for_valid_geometry_with_few_nodes": "_detect_loop безусловно возвращает None при числе точек меньше 20, хотя петля задаётся отношением длины, поворотом и площадью, а не числом вершин.",
  "test_confluences_are_measured_through_the_whole_water_radius": "measure_water ищет слияния только среди кусков ближе 3 км к участку, поэтому слияние водотоков в пределах заявленного радиуса 8 км не попадает в пакет."
}
>>>
</FILE>
