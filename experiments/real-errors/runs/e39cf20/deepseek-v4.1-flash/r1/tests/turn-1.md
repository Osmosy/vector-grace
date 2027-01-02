<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 68838, "completion_tokens": 34181, "total_tokens": 103019, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 31686}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0308343, "allowance": 0.01850058, "tokens": {"input": 68838, "output": 34181, "reasoning": 31686, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модуля water на синтетических данных, без сети."""

import json
import urllib.error
import urllib.request

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water
from geosite.water import Feature


def _ring(lon: float, lat: float, half: float):
    """Замкнутое кольцо квадрата в порядке (lon, lat)."""
    return [
        (lon - half, lat - half),
        (lon + half, lat - half),
        (lon + half, lat + half),
        (lon - half, lat + half),
        (lon - half, lat - half),
    ]


def test_overpass_empty_requires_all_mirrors_empty(monkeypatch):
    # Требование: пустой ответ Overpass принимается только после того, как его дали все зеркала.

    class Response:
        def __init__(self, payload: bytes):
            self.payload = payload

        def read(self):
            return self.payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def fake_urlopen(req, *args, **kwargs):
        if "maps.mail.ru" in req.full_url:
            return Response(json.dumps({"elements": []}).encode("utf-8"))
        raise urllib.error.URLError("mirror is down")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_args, **_kwargs: None)

    with pytest.raises(RuntimeError):
        water._ask("[out:json];", retries=1)


def test_linear_river_relation_members_survive_parse():
    # Требование: члены линейного отношения waterway=river|stream|canal сохраняются как русло и получают имя отношения.
    relation = {
        "type": "relation",
        "id": 1001,
        "tags": {"waterway": "river", "name": "Test River"},
        "members": [
            {
                "type": "way",
                "ref": 11,
                "role": "main_stream",
                "geometry": [
                    {"lon": -0.1000, "lat": 51.5000},
                    {"lon": -0.1000, "lat": 51.5010},
                ],
            },
            {
                "type": "way",
                "ref": 12,
                "role": "main_stream",
                "geometry": [
                    {"lon": -0.1000, "lat": 51.5010},
                    {"lon": -0.1000, "lat": 51.5020},
                ],
            },
        ],
    }
    features = water.parse_features(
        {"elements": [relation]}, lat=51.5005, lon=-0.1000, radius_m=8000
    )
    river_lines = [f for f in features if f.geom == "line" and f.kind == "river"]
    assert river_lines, "линейное отношение реки не дало ни одного русла"
    assert any(f.name == "Test River" for f in river_lines)
    assert any(len(f.coords) >= 2 for f in river_lines)


def test_waterbody_site_inside_respects_island_hole():
    # Требование: остров внутри водоёма — суша; участок на острове не находится внутри водной площади.
    lat, lon, crs = 51.5138, -0.0984, 32630
    outer = _ring(lon, lat, 0.010)
    island = _ring(lon, lat, 0.002)
    feature = Feature(
        osm_id=77,
        osm_type="relation",
        name="Test Lake",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[island],
    )
    site_xy = water.to_utm([(lon, lat)], crs)[0]
    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, crs=crs, grid=None
    )
    assert metric is not None
    assert metric.site_inside is False


def test_waterbody_link_does_not_enter_land_island():
    # Требование: конец русла внутри острова не считается входом в водоём, потому что остров — суша.
    lat, lon, crs = 51.5138, -0.0984, 32630
    outer = _ring(lon, lat, 0.010)
    island = _ring(lon, lat, 0.002)
    pond = Feature(
        osm_id=78,
        osm_type="relation",
        name="Pond",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[island],
    )
    brook = Feature(
        osm_id=79,
        osm_type="way",
        name="Brook",
        kind="river",
        tags={"waterway": "river"},
        coords=[(lon, lat), (lon + 0.0003, lat + 0.0003)],
        closed=False,
        geom="line",
    )
    site_xy = water.to_utm([(lon, lat)], crs)[0]
    links = water.find_waterbody_links(
        [brook, pond], site_xy=site_xy, crs=crs, radius_m=8000
    )
    assert not any(links.values()), f"ручей на острове ошибочно связан с водоёмом: {links}"


def test_clip_near_includes_chord_with_both_endpoints_outside():
    # Требование: clip_near возвращает куски ломаной, попадающие в круг, даже если оба конца отрезка вне круга.
    pts = np.array([[-10000.0, 0.0], [10000.0, 0.0]], dtype=float)
    pieces = water.clip_near(pts, 5000.0)
    assert pieces, "отрезок, проходящий через круг, потерян целиком"


def test_circle_crossings_on_chord_with_both_endpoints_outside():
    # Требование: _crossings_with_circle находит обе точки пересечения отрезка с окружностью, когда концы снаружи.
    pts = np.array([[-10000.0, 0.0], [10000.0, 0.0]], dtype=float)
    hits = water._crossings_with_circle(pts, 5000.0)
    assert len(hits) == 2


def test_coverage_length_clips_segment_to_circle():
    # Требование: length_2km_m — длина русла именно внутри круга радиуса 2 км, а не сумма целых сегментов.
    lat, lon, crs, radius = 51.5138, -0.0984, 32630, 2000.0
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{crs}", always_xy=True)
    from_utm = Transformer.from_crs(f"EPSG:{crs}", "EPSG:4326", always_xy=True)
    x0, y0 = to_utm.transform(lon, lat)
    west = from_utm.transform(x0 - 3000.0, y0)
    east = from_utm.transform(x0 + 3000.0, y0)
    coords = [(west[0], west[1]), (east[0], east[1])]
    got = water._coverage_m(coords, np.array([x0, y0]), crs, radius)
    # Отрезок от -3 до +3 км пересекает круг радиуса 2 км на участке длиной ровно 4 км.
    assert got == pytest.approx(4000.0, abs=50.0)


def test_nearest_coast_distance_uses_segments_not_vertices():
    # Требование: ближайшее расстояние до береговой линии измеряется до линии, а не только до её вершин.
    lat, lon = 51.5138, -0.0984
    coast_lat = lat + 0.00001  # около 1.1 м севернее участка
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 1,
                "geometry": [
                    {"lon": lon - 0.02, "lat": coast_lat},
                    {"lon": lon + 0.02, "lat": coast_lat},
                ],
            }
        ]
    }
    dist = water.nearest_coast_m(payload, lat, lon)
    assert dist is not None
    assert dist < 20.0, f"берег проходит почти через участок, а измерено {dist:.1f} м"
<<<FILE bugs.json
{
  "test_overpass_empty_requires_all_mirrors_empty": "_ask возвращает пустой ответ, если его дало хотя бы одно зеркало, а остальные завершились ошибкой; по требованию пустой ответ допустим только при пустом ответе всех зеркал.",
  "test_linear_river_relation_members_survive_parse": "parse_features с координатами участка пропускает линейные отношения waterway=river|stream|canal через сборку полигона: открытые члены не дают polygonize ни одного полигона и вся река теряется.",
  "test_waterbody_site_inside_respects_island_hole": "_measure_waterbody вычисляет site_inside только по внешнему кольцу и игнорирует holes, поэтому участок на острове внутри озера считается находящимся в воде.",
  "test_waterbody_link_does_not_enter_land_island": "find_waterbody_links строит Polygon без holes, поэтому конец русла внутри острова внутри озера ошибочно считается входом в водоём.",
  "test_clip_near_includes_chord_with_both_endpoints_outside": "clip_near проверяет только знаки нахождения концов отрезка и пропускает отрезок, оба конца которого вне круга, хотя сам отрезок проходит через круг.",
  "test_circle_crossings_on_chord_with_both_endpoints_outside": "_crossings_with_circle пропускает отрезок, оба конца которого вне окружности, хотя он пересекает её дважды.",
  "test_coverage_length_clips_segment_to_circle": "_coverage_m суммирует всю длину сегмента, если его середина попала в круг, вместо длины участка внутри круга.",
  "test_nearest_coast_distance_uses_segments_not_vertices": "nearest_coast_m/_coast_distance_m измеряет расстояние только до прореженных вершин береговой линии, а не до её отрезков, и может сильно завышать расстояние."
}
>>>
