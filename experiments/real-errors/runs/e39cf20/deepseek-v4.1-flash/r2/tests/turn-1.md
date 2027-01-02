<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 68838, "completion_tokens": 58980, "total_tokens": 127818, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 54903, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0457137, "allowance": 0.02742822, "tokens": {"input": 68838, "output": 58980, "reasoning": 54903, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid

LAT = 51.5138
LON = -0.0984
EPSG = 32630

_TO_UTM = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_TO_LL = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
SITE_XY = np.array(_TO_UTM.transform(LON, LAT), dtype=float)


def ll(dx: float, dy: float) -> tuple[float, float]:
    """Точка в (lon, lat) на смещении (dx, dy) метров от участка в UTM."""
    x, y = _TO_LL.transform(float(SITE_XY[0] + dx), float(SITE_XY[1] + dy))
    return (x, y)


def geom(points: list[tuple[float, float]]) -> list[dict]:
    return [{"lon": lo, "lat": la} for lo, la in points]


def _metric(name: str, *, kind: str, nearest_m: float, hidden_share: float) -> water.WaterMetrics:
    coords = [ll(-100.0, 0.0), ll(0.0, 0.0)]
    return water.WaterMetrics(
        id=f"osm-{name}-{nearest_m}", name=name, kind=kind, order=None,
        nearest_m=nearest_m, in_mountain=None, out_mountain=None, bend=None,
        bend_kind=None, curvature_radius_m=None, straight_at_site=None,
        confluences=[], water_mouth=None, outflow_visible=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None, flow_chosen=None,
        flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None,
        source="osm", hidden_share=hidden_share,
        visible=(hidden_share is None or hidden_share < 0.8),
        coords=coords, geom="line",
    )


def test_coverage_length_exact_inside_circle():
    # Требование: length_2km_m — это длина русла, лежащая внутри круга 2 км,
    # а не приблизительная сумма отрезков по их серединам.
    coords = [ll(-3000.0, 0.0), ll(-1200.0, 0.0)]
    # Внутри радиуса 2000 м находится часть от x=-2000 до x=-1200, то есть 800 м.
    got = water._coverage_m(coords, SITE_XY, EPSG, 2000.0)
    assert got == pytest.approx(800.0, abs=25.0)


def test_waterbody_site_inside_respects_hole():
    # Требование: остров внутри озера — суша; site_inside не должен быть true,
    # если участок лежит в дыре водоёма.
    outer = [
        ll(-500.0, -500.0), ll(500.0, -500.0), ll(500.0, 500.0),
        ll(-500.0, 500.0), ll(-500.0, -500.0),
    ]
    hole = [
        ll(-100.0, -100.0), ll(100.0, -100.0), ll(100.0, 100.0),
        ll(-100.0, 100.0), ll(-100.0, -100.0),
    ]
    feature = water.Feature(
        1, "relation", "Pond", "lake", {"natural": "water"},
        outer, True, geom="area", holes=[hole], source="osm_relation",
    )
    metric = water.measure_feature(
        feature, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None,
    )
    assert metric is not None
    assert metric.site_inside is False


def test_find_waterbody_links_respects_hole():
    # Требование: вход русла в водоём определяется по площади воды;
    # конец русла внутри острова/дыры не является входом в водоём.
    line = water.Feature(
        10, "way", "Creek", "river", {},
        [ll(-1000.0, 0.0), ll(0.0, 0.0)], False, geom="line",
    )
    outer = [
        ll(-500.0, -500.0), ll(500.0, -500.0), ll(500.0, 500.0),
        ll(-500.0, 500.0), ll(-500.0, -500.0),
    ]
    hole = [
        ll(-100.0, -100.0), ll(100.0, -100.0), ll(100.0, 100.0),
        ll(-100.0, 100.0), ll(-100.0, -100.0),
    ]
    area = water.Feature(
        11, "relation", "Pond", "lake", {"natural": "water"},
        outer, True, geom="area", holes=[hole], source="osm_relation",
    )
    links = water.find_waterbody_links(
        [line, area], site_xy=SITE_XY, crs=EPSG, radius_m=8000.0,
    )
    assert not any(links.values())


def test_one_entry_per_name_updates_kind_after_hidden_share_merge():
    # Требование: при hidden_share ≥ 0.8 вода должна иметь kind: culvert,
    # даже если ближайший/главный кусок сам по себе поверхностный.
    river = _metric("Fleet", kind="river", nearest_m=100.0, hidden_share=0.1)
    tube = _metric("Fleet", kind="culvert", nearest_m=500.0, hidden_share=0.9)

    kept = water._one_entry_per_name([river, tube])
    assert len(kept) == 1
    assert kept[0].hidden_share == pytest.approx(0.9)
    assert kept[0].visible is False
    assert kept[0].kind == "culvert"


def test_nearest_coast_does_not_skip_close_vertex():
    # Требование: nearest_coast_m — ближайшее расстояние до береговой линии;
    # близкая вершина берега не должна пропадать из-за прореживания точек.
    far_lat = LAT + 0.02
    near_lat = LAT + 0.0005
    geometry = [{"lon": LON, "lat": far_lat} for _ in range(81)]
    geometry[1] = {"lon": LON, "lat": near_lat}
    payload = {"elements": [{"type": "way", "id": 7, "geometry": geometry}]}

    got = water.nearest_coast_m(payload, LAT, LON)
    assert got is not None
    assert got < 150.0


def test_relation_with_more_than_eight_outer_polygons_keeps_all():
    # Требование: площадное отношение OSM собирается в мультиполигон целиком;
    # внешние кольца не должны молча теряться после восьмого.
    members = []
    ref = 1
    for cx in (-300.0, 0.0, 300.0):
        for cy in (-300.0, 0.0, 300.0):
            ring = [
                ll(cx - 30.0, cy - 30.0),
                ll(cx + 30.0, cy - 30.0),
                ll(cx + 30.0, cy + 30.0),
                ll(cx - 30.0, cy + 30.0),
            ]
            ring.append(ring[0])
            members.append({
                "type": "way", "ref": ref, "role": "outer",
                "geometry": geom(ring),
            })
            ref += 1

    payload = {
        "elements": [{
            "type": "relation", "id": 1000,
            "tags": {"natural": "water"}, "members": members,
        }]
    }
    features = water.parse_features(payload, lat=LAT, lon=LON, radius_m=8000.0)
    assert len(features) == 9


def test_relation_assembles_split_outer_and_subtracts_inner():
    # Требование: внешние куски отношения склеиваются по узлам независимо от порядка,
    # а внутреннее кольцо вычитается из площади как дыра.
    a = ll(-200.0, -200.0)
    b = ll(200.0, -200.0)
    c = ll(200.0, 200.0)
    d = ll(-200.0, 200.0)
    e = ll(75.0, -25.0)
    f = ll(125.0, -25.0)
    g = ll(125.0, 25.0)
    h = ll(75.0, 25.0)

    members = [
        {"type": "way", "ref": 1, "role": "outer", "geometry": geom([a, b])},
        {"type": "way", "ref": 2, "role": "outer", "geometry": geom([c, b])},
        {"type": "way", "ref": 3, "role": "outer", "geometry": geom([c, d])},
        {"type": "way", "ref": 4, "role": "outer", "geometry": geom([a, d])},
        {"type": "way", "ref": 5, "role": "inner", "geometry": geom([e, f, g, h, e])},
    ]
    payload = {
        "elements": [{
            "type": "relation", "id": 2000,
            "tags": {"natural": "water"}, "members": members,
        }]
    }

    features = water.parse_features(payload, lat=LAT, lon=LON, radius_m=8000.0)
    assert len(features) == 1
    assert len(features[0].holes) == 1

    metric = water.measure_feature(
        features[0], site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None,
    )
    assert metric is not None and metric.area_m2 is not None
    assert metric.area_m2 == pytest.approx(157500.0, abs=500.0)
    assert metric.site_inside is True


def test_water_mouth_hill_height_is_profile_maximum():
    # Требование: высота борта — максимум превышения по всему профилю до конца замера,
    # а не значение в первой найденной точке или в последней точке профиля.
    res, n = 50.0, 141
    x_world = (np.arange(n) + 0.5) * res
    radius = np.abs(x_world - n * res / 2.0)

    profile = np.full(n, 5.0, dtype="float32")
    profile[radius < 1.0] = 0.0
    profile[(radius >= 49.0) & (radius <= 51.0)] = 25.0
    profile[(radius >= 1499.0) & (radius <= 1501.0)] = 90.0

    data = np.tile(profile, (n, 1)).astype("float32")
    grid = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EPSG}", res)
    site = np.array([n * res / 2.0, n * res / 2.0])

    mouth = water._water_mouth(
        grid, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site,
    )
    assert mouth is not None
    assert mouth["left_hill_m"] == pytest.approx(90.0, abs=1.0)
    assert mouth["right_hill_m"] == pytest.approx(90.0, abs=1.0)


def test_short_piece_in_one_mountain_gets_reason_and_low_confidence():
    # Требование I-07b: короткий видимый кусок (< 500 м), у которого вход и выход
    # попали в одну гору, получает причину «короткий кусок» и низкую уверенность течения.
    feature = water.Feature(
        1, "way", "Creek", "river", {},
        [ll(500.0, -30.0), ll(600.0, 30.0)], False, geom="line",
    )
    metric = water.measure_feature(
        feature, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None,
    )
    assert metric is not None
    assert metric.in_mountain is not None
    assert metric.in_mountain == metric.out_mountain
    assert metric.same_mountain_reason == "короткий кусок"
    assert metric.flow_confidence == "low"


def test_outside_of_two_km_clears_unmeasured_entry_exit():
    # Требование I-07b: если в круге 2 км нет ни метра русла, in_mountain/out_mountain
    # не пишутся, а причина отмечается как «вне круга выборки».
    feature = water.Feature(
        2, "way", "Creek", "river", {},
        [ll(-50.0, 3000.0), ll(50.0, 3000.0)], False, geom="line",
    )
    metric = water.measure_feature(
        feature, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None,
    )
    assert metric is not None
    assert metric.same_mountain_reason == "вне круга выборки"
    assert metric.in_mountain is None and metric.out_mountain is None
    assert metric.flow_chosen is None and metric.flow_confidence is None


def test_loop_confidence_marks_margins():
    # Требование: уверенность петли определяется худшим превышением трёх порогов:
    # <10% — low, до 30% — medium, дальше — high.
    margins, confidence = water.loop_confidence(3.0, 180.0, 0.05)
    assert confidence == "low"
    assert margins["ratio"] == pytest.approx(0.0)

    _, confidence = water.loop_confidence(3.6, 216.0, 0.06)
    assert confidence == "medium"

    _, confidence = water.loop_confidence(6.6, 396.0, 0.11)
    assert confidence == "high"


def test_flat_valley_width_records_limit_on_each_side():
    # Требование: при отсутствии подъёма борта на 20 м за 3 км каждая сторона
    # записывается как упёршаяся в предел, то есть по 3 км, с уверенностью low.
    res, n = 50.0, 141
    data = np.full((n, n), 100.0, dtype="float32")
    grid = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EPSG}", res)
    site = np.array([n * res / 2.0, n * res / 2.0])

    mouth = water._water_mouth(
        grid, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site,
    )
    assert mouth is not None
    assert mouth["width_m"] == pytest.approx(6000.0, abs=1.0)
    assert mouth["closure_confidence"] == "low"
>>>
<<<FILE bugs.json
{
  "test_coverage_length_exact_inside_circle": "_coverage_m относит отрезок целиком по его середине: отрезок, пересекающий круг 2 км, может дать 0 м или полную длину вместо длины части внутри круга.",
  "test_waterbody_site_inside_respects_hole": "_measure_waterbody вычисляет site_inside только по внешнему кольцу и не учитывает дыры, поэтому участок внутри острова считается лежащим в воде.",
  "test_find_waterbody_links_respects_hole": "find_waterbody_links строит Polygon без holes, поэтому конец русла внутри острова в водоёме ошибочно считается входом в водоём.",
  "test_one_entry_per_name_updates_kind_after_hidden_share_merge": "_one_entry_per_name поднимает hidden_share до ≥0.8 и ставит visible=false, но не меняет kind на culvert, оставляя поверхностный вид.",
  "test_nearest_coast_does_not_skip_close_vertex": "_coast_distance_m прореживает вершины берега шагом len//40, поэтому пропускает ближайшую вершину и завышает nearest_coast_m.",
  "test_relation_with_more_than_eight_outer_polygons_keeps_all": "_assemble_relation имеет недокументированный limit=8 и молча отбрасывает остальные внешние полигоны мультиполигона OSM."
}
>>>
