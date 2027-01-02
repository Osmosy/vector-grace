<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 13752, "completion_tokens": 40721, "total_tokens": 54473, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 37836}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0264954, "allowance": 0.01589724, "tokens": {"input": 13752, "output": 40721, "reasoning": 37836, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверки обещаний модуля water: склейка рек, скрытая вода, слияния, видимость, врата."""

from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import Feature

EPSG = 32630
SITE_LON = -0.1
SITE_LAT = 51.5

_TO_UTM = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_TO_LL = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
_SITE_XY = np.array(_TO_UTM.transform(SITE_LON, SITE_LAT), dtype=float)


def _geom_from_rel(points):
    geom = []
    for dx, dy in points:
        lon, lat = _TO_LL.transform(_SITE_XY[0] + dx, _SITE_XY[1] + dy)
        geom.append({"lon": lon, "lat": lat})
    return geom


def _way_from_rel(points, name, osm_id, kind="river", tags=None):
    geom = _geom_from_rel(points)
    coords = [(g["lon"], g["lat"]) for g in geom]
    feature = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    feature.key = f"osm-{name}-{kind}-{osm_id}"
    return feature


class _FlatAroundSiteGrid:
    def point_value(self, x, y):
        if abs(x - _SITE_XY[0]) <= 12000 and abs(y - _SITE_XY[1]) <= 12000:
            return 0.0
        return float("nan")


class _ValleyGrid:
    """Долина вокруг точки выхода: ось восток-запад на y=7990, борта север/юг."""

    def point_value(self, x, y):
        dx = x - _SITE_XY[0]
        dy = y - _SITE_XY[1]
        if abs(dx) > 15000 or abs(dy) > 15000:
            return float("nan")
        if abs(dy - 7990.0) <= 100.0:
            return 0.0
        return 30.0


class _TwoSlopeGrid:
    """Северный водоток убывает к востоку, южный — возрастает к востоку."""

    def point_value(self, x, y):
        dx = x - _SITE_XY[0]
        dy = y - _SITE_XY[1]
        if abs(dx) > 5000 or abs(dy) > 5000:
            return float("nan")
        if dy > 0:
            return -0.02 * dx
        if dy < 0:
            return 0.02 * dx
        return 0.0


def test_split_merged_lines_report_own_way_count():
    # Требование: каждая полученная после разделения линия должна сообщать число
    # составляющих её ways, а не накопленное число кусков из уже закрытых линий.
    a = _way_from_rel([(-3000.0, 0.0), (-2900.0, 0.0)], "R", 1)
    b = _way_from_rel([(3000.0, 0.0), (3100.0, 0.0)], "R", 2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    assert [m.ways for m in merged] == [1, 1]


def test_merge_stitches_contiguous_pieces_on_both_sides_of_longest():
    # Требование: подряд идущие куски одной реки сшиваются по ближайшим концам,
    # если разрыв не больше max_gap_m; выбор самого длинного стартового куска не должен мешать.
    left = _way_from_rel([(-300.0, 0.0), (-100.0, 0.0)], "R", 1)
    middle = _way_from_rel(
        [(-100.0, 0.0), (-30.0, 0.0), (30.0, 0.0), (100.0, 0.0)], "R", 2
    )
    right = _way_from_rel([(100.0, 0.0), (300.0, 0.0)], "R", 3)
    merged = water.merge_by_name([left, middle, right])
    assert len(merged) == 1
    assert merged[0].ways == 3


def test_hidden_culvert_survives_merging_with_distant_open_piece():
    # Требование: culvert/covered/underground даёт kind=culvert, а разнесённые куски
    # одной реки остаются отдельными линиями; скрытый кусок не должен терять признак.
    hidden = _way_from_rel(
        [(-3000.0, 0.0), (-2900.0, 0.0)],
        "Buried",
        1,
        tags={"tunnel": "culvert", "waterway": "river"},
    )
    visible = _way_from_rel(
        [(3000.0, 0.0), (3100.0, 0.0)],
        "Buried",
        2,
        tags={"waterway": "river"},
    )
    merged = water.merge_by_name([hidden, visible])
    assert len(merged) == 2
    hidden_line = min(merged, key=lambda m: float(np.mean([c[0] for c in m.coords])))
    metric = water.measure_feature(
        hidden_line,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )
    assert metric is not None
    assert metric.kind == "culvert"


def test_outflow_visibility_measured_from_site():
    # Требование: видимость ухода воды считается прямой видимостью по рельефу
    # из точки участка с глазом 2 м; на плоской местности выход должен быть виден.
    points = [(float(x), 0.0) for x in range(-9000, 9001, 500)]
    feature = _way_from_rel(points, "R", 1)
    metric = water.measure_feature(
        feature,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=_FlatAroundSiteGrid(),
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_confluences_found_beyond_three_km():
    # Требование: слияния — это пересечения разных водотоков с расстоянием и горой;
    # в круге измерения 8 км слияние на 5 км не должно пропадать только из-за удалённости русел >3 км.
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 101,
                "tags": {"waterway": "river", "name": "A"},
                "geometry": _geom_from_rel([(4500.0, -1000.0), (5500.0, 1000.0)]),
            },
            {
                "type": "way",
                "id": 102,
                "tags": {"waterway": "river", "name": "B"},
                "geometry": _geom_from_rel([(4500.0, 1000.0), (5500.0, -1000.0)]),
            },
        ]
    }
    metrics = water.measure_water(
        SITE_LAT,
        SITE_LON,
        epsg=EPSG,
        grid=None,
        site_xy=_SITE_XY,
        radius_m=8000,
        payload=payload,
    )
    assert len(metrics) == 2
    assert any(m.confluences for m in metrics)


def test_flow_agree_is_per_feature():
    # Требование: смысл поля flow_agree у водотока — согласие направления OSM и рельефа
    # именно для этого водотока; общая доля кусков выводится отдельно в flow_ways_share.
    xs = [float(x) for x in range(-400, 401, 100)]
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 201,
                "tags": {"waterway": "river", "name": "A"},
                "geometry": _geom_from_rel([(x, 1000.0) for x in xs]),
            },
            {
                "type": "way",
                "id": 202,
                "tags": {"waterway": "river", "name": "B"},
                "geometry": _geom_from_rel([(x, -1000.0) for x in xs]),
            },
        ]
    }
    metrics = water.measure_water(
        SITE_LAT,
        SITE_LON,
        epsg=EPSG,
        grid=_TwoSlopeGrid(),
        site_xy=_SITE_XY,
        radius_m=8000,
        payload=payload,
    )
    by_name = {m.name: m for m in metrics}
    assert by_name["A"].flow_agree is True
    assert by_name["B"].flow_agree is False


def test_water_mouth_uses_local_flow_direction_at_exit():
    # Требование: ширина долины водных врат измеряется поперёк течения в точке выхода
    # из круга 8 км, то есть поперёк локального направления русла у самой точки выхода.
    points = [(0.0, float(y)) for y in range(-9000, 7001, 500)]
    points += [(0.0, 7500.0), (0.0, 7990.0), (500.0, 7990.0)]
    feature = _way_from_rel(points, "R", 1)
    metric = water.measure_feature(
        feature,
        site_xy=_SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=_ValleyGrid(),
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.water_mouth["width_m"] <= 600.0
>>>
<<<FILE bugs.json
{
  "test_split_merged_lines_report_own_way_count": "При разбиении группы на отдельные линии поле ways у последующих линий накапливает куски уже закрытых линий (например, [1, 2] вместо [1, 1]).",
  "test_merge_stitches_contiguous_pieces_on_both_sides_of_longest": "Жадная сшивка начинает с самого длинного куска и присоединяет только к хвосту, не умея сшивать второй конец; соседние куски остаются раздельными.",
  "test_hidden_culvert_survives_merging_with_distant_open_piece": "hidden вычисляется как all(...) по всей группе до разбиения, поэтому скрытый culvert-кусок с тем же именем рядом с открытым дальним куском теряет признак и получает kind river.",
  "test_outflow_visibility_measured_from_site": "measure_feature вызывает _line_of_sight с началом (0,0) вместо абсолютных координат участка site_xy, поэтому при UTM-координатах видимость ухода не вычисляется или вычисляется неверно.",
  "test_confluences_found_beyond_three_km": "measure_water ищет слияния только среди линий ближе 3 км, хотя измеряется круг 8 км и обещаны слияния пересекающихся водотоков в радиусе.",
  "test_flow_agree_is_per_feature": "measure_water перезаписывает пофичевый flow_agree глобальным порогом flow_share >= 0.6, хотя общая доля уже выводится в flow_ways_share.",
  "test_water_mouth_uses_local_flow_direction_at_exit": "Направление течения в точке выхода задаётся хордой от ближайшей к участку точки, а не локальным касательным участком русла у выхода."
}
>>>
