<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 81939, "completion_tokens": 52719, "total_tokens": 134658, "prompt_tokens_details": {"cached_tokens": 256}, "completion_tokens_details": {"reasoning_tokens": 49413}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04388462, "allowance": 0.02633077, "tokens": {"input": 81683, "output": 52719, "reasoning": 49413, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверки требований к измерению воды, связей OSM и полям пакета.

Сеть не используется: все ответы Overpass строятся вручную, а сетевые функции
подменяются на время теста.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import geo, water
from geosite.water import Feature


LAT = 51.5138
LON = -0.0984
CRS = 32630

_FWD = Transformer.from_crs("EPSG:4326", f"EPSG:{CRS}", always_xy=True)
_INV = Transformer.from_crs(f"EPSG:{CRS}", "EPSG:4326", always_xy=True)
_X0, _Y0 = _FWD.transform(LON, LAT)


def _site_xy() -> np.ndarray:
    return np.array([float(_X0), float(_Y0)])


def _ll(dx: float, dy: float) -> tuple[float, float]:
    """Локальные метры UTM относительно участка → (lon, lat)."""
    lon, lat = _INV.transform(_X0 + dx, _Y0 + dy)
    return float(lon), float(lat)


def _osm_geom(coords: list[tuple[float, float]]) -> list[dict]:
    return [{"lon": lon, "lat": lat} for lon, lat in coords]


def _square(cx: float, cy: float, half: float) -> list[tuple[float, float]]:
    return [
        _ll(cx - half, cy - half),
        _ll(cx + half, cy - half),
        _ll(cx + half, cy + half),
        _ll(cx - half, cy + half),
        _ll(cx - half, cy - half),
    ]


class _Response:
    def __init__(self, payload: bytes):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self) -> bytes:
        return self._payload


def test_ask_rejects_empty_answer_when_some_mirrors_failed(monkeypatch):
    # Требование: пустой ответ Overpass принимается только после того, как его дали
    # все зеркала; ошибка части зеркал не равна факту «воды нет».
    def fake_urlopen(req, timeout=None):
        url = getattr(req, "full_url", "")
        if "overpass.osm.ch" in url:
            return _Response(b'{"elements": []}')
        raise water.urllib.error.URLError("зеркало недоступно")

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_: None)

    with pytest.raises(RuntimeError):
        water._ask("test-query", retries=1)


def test_waterway_relation_member_gets_relation_name():
    # Требование: члены отношений waterway=river|stream|canal входят в выборку,
    # и кусок без собственного имени получает имя отношения.
    coords = [_ll(-1500, 0), _ll(-750, 0), _ll(0, 0), _ll(750, 0), _ll(1500, 0)]
    payload = {
        "elements": [{
            "type": "relation",
            "id": 501,
            "tags": {"waterway": "river", "name": "Relation River"},
            "members": [{
                "type": "way",
                "ref": 9001,
                "role": "main_stream",
                "geometry": _osm_geom(coords),
            }],
        }]
    }

    metrics = water.measure_water(
        LAT, LON, crs=CRS, grid=None, site_xy=_site_xy(), radius_m=8000,
        payload=payload, allow_network=False,
    )

    assert any(m.name == "Relation River" for m in metrics), (
        "линейное отношение waterway=river должно давать водоток с именем отношения"
    )


def test_multipolygon_relation_keeps_all_outer_polygons():
    # Требование: площадное отношение OSM собирается целиком в MultiPolygon;
    # число полигонов не должно молча обрезаться — иначе доля воды считается неполно.
    members = []
    for i in range(10):
        cx = -900.0 + 200.0 * i
        members.append({
            "type": "way",
            "ref": 1000 + i,
            "role": "outer",
            "geometry": _osm_geom(_square(cx, 0.0, 20.0)),
        })

    payload = {
        "elements": [{
            "type": "relation",
            "id": 777,
            "tags": {"natural": "water", "name": "Ten Ponds"},
            "members": members,
        }]
    }

    features = water.parse_features(payload, lat=LAT, lon=LON, radius_m=8000.0)

    assert len(features) == 10, (
        f"отношение из 10 внешних колец дало {len(features)} полигонов вместо 10"
    )


def test_circle_crossings_and_length_2km_use_clipped_segment():
    # Требование I-07: crossings_2km — пересечения русла с кругом 2 км,
    # а length_2km_m — длина русла внутри этого круга, а не длина целого отрезка.
    coords = [_ll(-3500, 0), _ll(3500, 0)]
    feature = Feature(
        601, "way", "Chord River", "river", {"waterway": "river"},
        coords, False, "line",
    )

    metric = water.measure_feature(
        feature, site_xy=_site_xy(), lat=LAT, lon=LON, crs=CRS, grid=None,
    )
    assert metric is not None

    problems: list[str] = []
    if metric.crossings_2km != 2:
        problems.append(f"crossings_2km={metric.crossings_2km}, ожидалось 2")
    if metric.length_2km_m is None or abs(metric.length_2km_m - 4000.0) > 5.0:
        problems.append(f"length_2km_m={metric.length_2km_m}, ожидалось около 4000")
    assert not problems, "; ".join(problems)


def test_nearest_water_bearing_uses_nearest_point_on_segment():
    # Требование: сторона и ближайшая гора воды определяются по ближайшей точке русла,
    # а не по начальной вершине ближайшего отрезка.
    coords = [_ll(-500, 100), _ll(500, 100)]
    feature = Feature(
        602, "way", "Side River", "river", {"waterway": "river"},
        coords, False, "line",
    )

    metric = water.measure_feature(
        feature, site_xy=_site_xy(), lat=LAT, lon=LON, crs=CRS, grid=None,
    )
    assert metric is not None

    offset = geo.convergence_deg(LAT, LON, CRS)
    expected_bearing = geo.azimuth_xy(0.0, 100.0, offset)
    diff = abs((metric.nearest_azimuth_deg - expected_bearing + 180.0) % 360.0 - 180.0)

    assert diff < 1.0 and metric.nearest_mountain == geo.mountain_name(expected_bearing), (
        f"азимут воды {metric.nearest_azimuth_deg}° / гора {metric.nearest_mountain}; "
        f"ожидалось {expected_bearing:.1f}° / {geo.mountain_name(expected_bearing)}"
    )


def test_coast_distance_is_to_polyline_not_vertices():
    # Требование: nearest_coast_m — ближайшее расстояние до береговой линии,
    # то есть до отрезков ломаной, а не только до отдельных её вершин.
    coast = [_ll(-5000, 100), _ll(5000, 100)]
    payload = {
        "elements": [{
            "type": "way",
            "id": 1,
            "geometry": _osm_geom(coast),
        }]
    }

    dist = water.nearest_coast_m(payload, LAT, LON)

    assert dist is not None
    assert dist == pytest.approx(100.0, abs=15.0), (
        f"расстояние до берегового отрезка {dist:.1f} м вместо ~100 м"
    )


def test_waterbody_site_inside_excludes_island_hole():
    # Требование E-022: остров внутри озера — суша; дыра мультиполигона
    # исключает участок из водоёма.
    outer = _square(0, 0, 100.0)
    inner = _square(0, 0, 20.0)
    feature = Feature(
        603, "relation", "Island Lake", "lake", {"natural": "water"},
        outer, True, "area", holes=[inner],
    )

    metric = water.measure_feature(
        feature, site_xy=_site_xy(), lat=LAT, lon=LON, crs=CRS, grid=None,
    )
    assert metric is not None
    assert metric.site_inside is False, (
        "участок внутри острова (дыры) не должен считаться лежащим в воде"
    )


class _LinearXGrid:
    def __init__(self, x_ref: float, slope: float):
        self.x_ref = x_ref
        self.slope = slope

    def point_value(self, x: float, y: float) -> float:
        return self.slope * (float(x) - self.x_ref)


def test_flow_agree_keeps_per_river_osm_vs_dem():
    # Требование: flow_agree — согласие направления OSM и рельефа у данного водотока;
    # общая доля совпавших кусков пишется отдельно в flow_ways_share и не подменяет его.
    xs = list(range(-3000, 3001, 250))
    agree_geom = [_ll(x, 800.0) for x in xs]               # запад → восток
    disagree_geom = [_ll(x, -800.0) for x in reversed(xs)]  # восток → запад

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 701,
                "tags": {"waterway": "river", "name": "Agree River"},
                "geometry": _osm_geom(agree_geom),
            },
            {
                "type": "way",
                "id": 702,
                "tags": {"waterway": "river", "name": "Disagree River"},
                "geometry": _osm_geom(disagree_geom),
            },
        ]
    }

    # Высота падает к востоку: первая река нарисована по падению, вторая — против.
    grid = _LinearXGrid(x_ref=float(_X0), slope=-0.01)
    metrics = water.measure_water(
        LAT, LON, crs=CRS, grid=grid, site_xy=_site_xy(), radius_m=8000,
        payload=payload, allow_network=False,
    )
    by_name = {m.name: m for m in metrics if m.name}

    agree = by_name["Agree River"]
    assert agree.flow_ways_share == pytest.approx(0.5, abs=0.01)
    assert agree.flow_agree is True, (
        "у реки, нарисованной по падению рельефа, flow_agree должен остаться True, "
        f"получено {agree.flow_agree!r}"
    )
>>>
<<<FILE bugs.json
{
  "test_ask_rejects_empty_answer_when_some_mirrors_failed": "_ask возвращает пустой ответ, если его дало хотя бы одно зеркало, даже когда остальные завершились ошибкой; по требованию пустой ответ принимается только после пустого ответа всех зеркал.",
  "test_waterway_relation_member_gets_relation_name": "Отношения waterway=river|stream|canal разбираются только как площадные через polygonize; линейные члены не дают водотока и не получают имя отношения.",
  "test_multipolygon_relation_keeps_all_outer_polygons": "_assemble_relation жёстко ограничивает результат восемью полигонами (limit=8), поэтому остальные части мультиполигона теряются, включая случаи, обещанные документацией (например, 88 полигонов Темзы).",
  "test_circle_crossings_and_length_2km_use_clipped_segment": "_crossings_with_circle пропускает отрезок с обоими концами вне круга, даже если он проходит через круг; _coverage_m учитывает весь отрезок по положению середины вместо длины части внутри радиуса.",
  "test_nearest_water_bearing_uses_nearest_point_on_segment": "Ближайший азимут и гора воды считаются по начальной вершине ближайшего отрезка, а не по проекции участка на отрезок.",
  "test_coast_distance_is_to_polyline_not_vertices": "_coast_distance_m считает расстояние только до прореженных вершин береговой линии, а не до её отрезков, поэтому длинный береговой сегмент рядом с участком даёт километры вместо метров.",
  "test_waterbody_site_inside_excludes_island_hole": "_measure_waterbody проверяет site_inside только по внешнему кольцу и игнорирует holes; участок на острове внутри озера ошибочно считается находящимся в воде.",
  "test_flow_agree_keeps_per_river_osm_vs_dem": "measure_water перезаписывает вычисленное для конкретной реки flow_agree общим порогом flow_share >= 0.6, хотя общая доля уже хранится в flow_ways_share."
}
>>>
