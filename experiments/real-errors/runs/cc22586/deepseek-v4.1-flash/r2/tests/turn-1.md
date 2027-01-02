<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 29461, "completion_tokens": 55501, "total_tokens": 84962, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 52094}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03771975, "allowance": 0.02263185, "tokens": {"input": 29461, "output": 55501, "reasoning": 52094, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверки обещаний модулей воды и валидации пакета."""

from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import geo, water
from geosite import validate as V
from geosite.water import Feature


class _AnalyticGrid:
    """Минимальная сетка высот: только point_value, как у DEM."""

    def __init__(self, xmin, xmax, ymin, ymax, func):
        self.xmin = float(xmin)
        self.xmax = float(xmax)
        self.ymin = float(ymin)
        self.ymax = float(ymax)
        self._func = func

    def point_value(self, x, y):
        x, y = float(x), float(y)
        if x < self.xmin or x > self.xmax or y < self.ymin or y > self.ymax:
            return float("nan")
        return float(self._func(x, y))


def _utm_site(lat, lon, epsg):
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y], dtype=float)


def _rel_feature(rel, site_xy, epsg, *, name="Synthetic", kind="river",
                 tags=None, osm_id=1):
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    coords = []
    for dx, dy in rel:
        lon, lat = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        coords.append((float(lon), float(lat)))
    feature = Feature(osm_id, "way", name, kind, dict(tags or {}), coords, False)
    feature.key = f"osm-{name}-{kind}-{osm_id}"
    return feature


def _valid_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 51.5, "lon": -0.1, "elev_m": 30.0,
                 "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                        "sitting_mountain": "子", "source": "model",
                        "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{
            "mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
            "rings": [{
                "r_km": [2.0, 8.0],
                "max_rel_elev_m": 10.0,
                "mean_rel_elev_m": 2.0,
                "horizon_deg": 0.5,
                "hill_share": 0.2,
                "water_share": None,
                "peaks": [],
            }],
        }],
        "four_spirits": {
            "tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "dragon_vs_tiger": 1.0,
        },
        "water": [{
            "id": "osm-A-river",
            "name": "A",
            "kind": "river",
            "nearest_m": 500.0,
            "in_mountain": "坤",
            "out_mountain": "辰",
            "bend": "outer",
            "bend_kind": "bend",
            "crossings_2km": 2,
            "crossing_angle_deg": 90.0,
            "loop": None,
            "confluences": [],
            "flow_chosen": "downstream_toward_end",
            "flow_rule": 1,
            "flow_confidence": "high",
            "water_mouth": None,
        }],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "4.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_merge_contiguous_way_before_chain_head():
    # Требование: куски одной реки с разрывом не больше 150 м должны склеиваться
    # в одну линию независимо от того, к какому концу уже собранной цепи они примыкают.
    middle = Feature(
        1, "way", "R", "river", {},
        [(-0.100, 51.50), (-0.097, 51.50), (-0.094, 51.50)], False,
    )
    left = Feature(
        2, "way", "R", "river", {},
        [(-0.103, 51.50), (-0.100, 51.50)], False,
    )

    merged = water.merge_by_name([middle, left])

    assert len(merged) == 1, "непрерывный кусок перед началом цепи не приклеен"


def test_circle_crossings_for_segment_through_circle():
    # Требование: вход и выход русла из круга 2 км должны определяться,
    # даже если обе вершины одного отрезка лежат вне круга, а сам отрезок его пересекает.
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _utm_site(lat, lon, epsg)
    feature = _rel_feature([(-3000.0, 0.0), (3000.0, 0.0)],
                           site_xy, epsg, name="Chord", osm_id=11)

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None,
    )

    assert metric is not None
    assert metric.crossings_2km == 2, "отрезок сквозь круг не дал вход и выход"


def test_water_mouth_profile_is_perpendicular_to_local_flow():
    # Требование: профиль водных врат строится поперёк течения в точке выхода
    # из круга 8 км, то есть по касательной русла у выхода.
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _utm_site(lat, lon, epsg)

    cx = 7999.9
    rel = [(float(x), float(-10.0 * x / cx)) for x in np.linspace(0.0, 7900.0, 80)]
    rel += [(cx, -10.0), (cx, 100.0)]  # последний отрезок почти вертикален

    feature = _rel_feature(rel, site_xy, epsg, name="MouthBend", osm_id=17)

    tan30 = math.tan(math.radians(30.0))
    center_abs_x = site_xy[0] + cx
    grid = _AnalyticGrid(
        site_xy[0] - 5000.0, site_xy[0] + 12000.0,
        site_xy[1] - 5000.0, site_xy[1] + 5000.0,
        lambda x, y: 100.0 + abs(x - center_abs_x) * tan30,
    )

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg,
        grid=grid, meso_radius_m=8000.0,
    )

    assert metric is not None
    mouth = metric.water_mouth
    assert mouth is not None, "русло должно выйти из круга 8 км"
    assert mouth.get("closure_index") is not None, (
        "при профиле поперёк местного течения борта должны найтись, а не flat_valley"
    )
    assert mouth["closure_index"] > 0.5


def test_outflow_visibility_uses_site_as_observer():
    # Требование: видимость ухода воды считается по прямой от участка с глазом 2 м
    # до точки выхода воды; на ровном валидном DEM результат должен быть True.
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _utm_site(lat, lon, epsg)

    rel = [(float(dx), 0.0) for dx in np.linspace(-9000.0, 9000.0, 46)]
    feature = _rel_feature(rel, site_xy, epsg, name="Straight", osm_id=23)

    grid = _AnalyticGrid(
        site_xy[0] - 12000.0, site_xy[0] + 12000.0,
        site_xy[1] - 6000.0, site_xy[1] + 6000.0,
        lambda x, y: 100.0,
    )

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg,
        grid=grid, meso_radius_m=8000.0,
    )

    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True, (
        "на ровной местности уход воды виден из участка"
    )


def test_parse_riverbank_polygon_as_water():
    # Требование: водные объекты OSM включают riverbank; такой way запрашивается
    # Overpass и должен разбираться как вода, а не отбрасываться.
    payload = {
        "elements": [{
            "type": "way",
            "id": 101,
            "tags": {"waterway": "riverbank"},
            "geometry": [
                {"lon": -0.102, "lat": 51.500},
                {"lon": -0.101, "lat": 51.501},
                {"lon": -0.100, "lat": 51.500},
                {"lon": -0.102, "lat": 51.500},
            ],
        }],
    }

    features = water.parse_features(payload)

    assert len(features) == 1
    assert features[0].kind == "river"


def test_validate_loop_requires_site_inside():
    # Требование: петлёй считается только участок с ratio >= 3 И site_inside=true;
    # пакет с loop при site_inside=false должен ловиться инвариантом I-05.
    pack = _valid_pack()
    pack["water"][0]["bend_kind"] = "bend"
    pack["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "site_inside": False,
    }

    codes = {item["code"] for item in V.validate(pack)}

    assert "I-05" in codes


def test_measure_marks_culvert_as_hidden_kind():
    # Требование: вода с tunnel=culvert, covered или underground получает kind=culvert
    # и не выдаётся за обычный поверхностный водоток.
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _utm_site(lat, lon, epsg)
    feature = _rel_feature(
        [(-500.0, 0.0), (500.0, 0.0)], site_xy, epsg,
        name="Fleet", osm_id=31, tags={"tunnel": "culvert"},
    )

    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=None,
    )

    assert metric is not None
    assert metric.kind == "culvert"
    assert metric.flow_rule == 0
    assert metric.flow_chosen is None
>>>
<<<FILE bugs.json
{
  "test_merge_contiguous_way_before_chain_head": "merge_by_name продолжает цепь только от её последнего конца и не пробует приклеить кусок к началу; непрерывный way с тем же именем и разрывом 0 м остаётся отдельной линией.",
  "test_circle_crossings_for_segment_through_circle": "_crossings_with_circle пропускает отрезок, оба конца которого лежат вне круга, даже если отрезок проходит сквозь круг; вход и выход круга 2 км теряются, crossings_2km получается 0 вместо 2.",
  "test_water_mouth_profile_is_perpendicular_to_local_flow": "measure_feature передаёт в _water_mouth направление от ближайшей к участку вершины до выхода вместо касательной русла у выхода; профиль строится не поперёк местного течения, и борта ложно не находятся (flat_valley).",
  "test_outflow_visibility_uses_site_as_observer": "measure_feature вызывает _line_of_sight со стартом (0,0), хотя координаты water_mouth абсолютные, а участок находится в site_xy; при DEM вне начала координат видимость становится None.",
  "test_parse_riverbank_polygon_as_water": "_kind_of не распознаёт way с тегом waterway=riverbank без natural=water, хотя Overpass сам запрашивает riverbank; parse_features такой водный объект отбрасывает.",
  "test_validate_loop_requires_site_inside": "validate для I-05 проверяет только ratio и принимает loop с site_inside=false, хотя по W2 петля допустима только при ratio >= 3 и нахождении участка внутри контура."
}
>>>
