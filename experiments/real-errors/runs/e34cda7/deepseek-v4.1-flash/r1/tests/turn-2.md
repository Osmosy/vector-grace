<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 61319, "completion_tokens": 11449, "total_tokens": 72768, "prompt_tokens_details": {"cached_tokens": 55296}, "completion_tokens_details": {"reasoning_tokens": 5709}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00793874, "allowance": 0.00476324, "tokens": {"input": 6023, "output": 11449, "reasoning": 5709, "cache_read": 55296, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

import json
import math

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import terrain, water, water_pack
from geosite.dem import DemGrid
from geosite.pack import build_pack
from geosite.water import Feature, WaterMetrics


def _site_xy(lat: float, lon: float, epsg: int = 32630) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y], dtype=float)


def _lonlat_points(site_xy: np.ndarray, points, epsg: int = 32630):
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    return [
        tuple(float(v) for v in inv.transform(site_xy[0] + dx, site_xy[1] + dy))
        for dx, dy in points
    ]


def _lonlat_ring(site_xy: np.ndarray, cx: float, cy: float, half: float,
                 epsg: int = 32630):
    return _lonlat_points(
        site_xy,
        [
            (cx - half, cy - half),
            (cx + half, cy - half),
            (cx + half, cy + half),
            (cx - half, cy + half),
            (cx - half, cy - half),
        ],
        epsg=epsg,
    )


def _payload_way(osm_id: int, tags: dict, coords):
    return {
        "elements": [
            {
                "type": "way",
                "id": osm_id,
                "tags": tags,
                "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
            }
        ]
    }


def _metric(**overrides) -> WaterMetrics:
    base = dict(
        id="osm-test-river",
        name="Test",
        kind="river",
        order=None,
        nearest_m=400.0,
        in_mountain="子",
        out_mountain="丑",
        bend=None,
        bend_kind="straight",
        curvature_radius_m=None,
        straight_at_site=True,
        confluences=[],
        water_mouth=None,
        outflow_visible=None,
        flow_dem_dir=None,
        flow_osm_dir="downstream_toward_end",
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
        coords=[(-0.1, 51.5), (-0.09, 51.5)],
    )
    base.update(overrides)
    return WaterMetrics(**base)


class _RadiusFlatGrid:
    def __init__(self, cx: float, cy: float, radius: float):
        self.cx = cx
        self.cy = cy
        self.radius = radius

    def point_value(self, x: float, y: float) -> float:
        if math.hypot(x - self.cx, y - self.cy) <= self.radius:
            return 100.0
        return float("nan")


class _ProfileGrid:
    def __init__(self, cx: float, cy: float, fn):
        self.cx = cx
        self.cy = cy
        self.fn = fn

    def point_value(self, x: float, y: float) -> float:
        return float(self.fn(x - self.cx, y - self.cy))


def _pack_quality(tmp_path, water_objects):
    n, res = 101, 100.0
    data = np.zeros((n, n), dtype="float32")
    grid = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    frame = terrain.polar_frame(grid, 5000, 5000)
    sectors = [
        {"mountain": s.name, "rings": s.rings}
        for s in terrain.mountain_sectors(grid, frame, 0.0)
    ]
    measured = {
        "elev_m": 0.0,
        "elev_meso_m": 0.0,
        "sectors": sectors,
        "grid_macro": grid,
        "x0": 5000.0,
        "y0": 5000.0,
        "point": {
            "slope_deg": 0.0,
            "aspect_deg": 0.0,
            "shape": "плоско / уступ",
            "elev_m": 0.0,
        },
        "four_spirits": {
            "tortoise": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "dragon": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "tiger": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "dragon_vs_tiger": 0.0,
        },
        "dragon_vein": {
            "to_peak": None,
            "length_km": 0.0,
            "drop_m": 0.0,
            "bends": 0,
            "saddles": 0,
            "alive": False,
        },
        "water": water_objects,
    }
    build_pack(
        query={
            "input": "тест",
            "kind": "point",
            "resolved_by": "test",
            "alternatives": [],
        },
        site={
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 0.0,
            "precision": "point",
            "utm_epsg": 32630,
        },
        orientation={
            "facing_true_deg": 180.0,
            "declination_deg": None,
            "facing_mag_deg": None,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "user_compass",
            "confidence": "high",
            "near_boundary": False,
        },
        chart_year={"value": 2026, "source": "current_year"},
        measured=measured,
        warnings=[],
        notes=[],
        dem_resolution_m=100.0,
        out_dir=tmp_path,
    )
    return json.loads((tmp_path / "site_pack.json").read_text(encoding="utf-8"))["quality"]


def test_water_objects_preserve_bend_kind_and_dem_fields():
    # Требование: пакет хранит bend_kind, dem_reason и измеренные dem_slope_m_per_km/dem_slope_snr.
    metric = _metric(
        bend="outer",
        bend_kind="loop",
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason="flat",
    )
    obj = water_pack.to_objects([metric])[0]
    data = obj.model_dump()
    assert data.get("bend_kind") == "loop"
    assert data.get("dem_reason") == "flat"
    assert data.get("dem_slope_m_per_km") == pytest.approx(-0.083)
    assert data.get("dem_slope_snr") == pytest.approx(0.39)


def test_water_objects_preserve_confluence_kind():
    # Требование: у слияния в пакете есть расстояние, гора и тип слияния.
    metric = _metric(
        confluences=[
            {
                "with": "osm-other-river",
                "dist_m": 123.0,
                "mountain": "子",
                "kind": "canal_junction",
            }
        ]
    )
    obj = water_pack.to_objects([metric])[0]
    conf = obj.model_dump()["confluences"][0]
    assert conf.get("kind") == "canal_junction"


def test_outflow_visibility_is_measured_from_site():
    # Требование: видимость ухода воды считается по рельефу из точки участка с глазом 2 м.
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site = _site_xy(lat, lon, epsg)
    coords = _lonlat_points(site, [(x, 0.0) for x in range(-9000, 9001, 1000)], epsg)
    feature = Feature(
        1,
        "way",
        "Test River",
        "river",
        {"waterway": "river"},
        coords,
        False,
        "line",
    )
    grid = _RadiusFlatGrid(site[0], site[1], 13000.0)
    metric = water.measure_feature(
        feature,
        site_xy=site,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_osm_query_requests_landuse_reservoir_and_basin():
    # Требование: площадная вода landuse=reservoir/basin должна попадать в выборку OSM.
    query = water._query(51.5138, -0.0984, 8000)
    assert "landuse" in query
    assert "reservoir" in query
    assert "basin" in query


def test_landuse_reservoir_polygon_is_counted_in_water_share():
    # Требование: доля воды считается по замкнутым полигонам natural=water и landuse=reservoir/basin.
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site = _site_xy(lat, lon, epsg)
    coords = _lonlat_ring(site, 0.0, 1000.0, 75.0, epsg)
    payload = _payload_way(10, {"landuse": "reservoir"}, coords)
    features = water.parse_features(payload)
    result = water_pack.sector_water_share(
        features,
        epsg=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )
    assert result["polygons"] == 1
    assert result["by_mountain"]["子"] > 0
    assert result["area_km2"] > 0.01


def test_closed_waterway_riverbank_is_parsed_as_area_water():
    # Требование: замкнутый waterway=riverbank — поверхность реки, а не отбрасываемая линия.
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site = _site_xy(lat, lon, epsg)
    coords = _lonlat_ring(site, 0.0, 1000.0, 75.0, epsg)
    payload = _payload_way(11, {"waterway": "riverbank"}, coords)
    features = water.parse_features(payload)
    assert len(features) == 1
    assert features[0].geom == "area"
    assert features[0].kind == "river"


def test_water_share_counts_natural_water_and_drops_small_polygons():
    # Требование: natural=water учитывается, а полигоны меньше 2000 м² отбрасываются.
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site = _site_xy(lat, lon, epsg)
    big = _lonlat_ring(site, 0.0, 1000.0, 75.0, epsg)      # 22500 м²
    small = _lonlat_ring(site, 0.0, 1300.0, 10.0, epsg)    # 400 м²
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 20,
                "tags": {"natural": "water"},
                "geometry": [{"lon": lon_, "lat": lat_} for lon_, lat_ in big],
            },
            {
                "type": "way",
                "id": 21,
                "tags": {"natural": "water"},
                "geometry": [{"lon": lon_, "lat": lat_} for lon_, lat_ in small],
            },
        ]
    }
    features = water.parse_features(payload)
    result = water_pack.sector_water_share(
        features,
        epsg=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )
    assert result["polygons"] == 1
    assert result["by_mountain"]["子"] > 0
    assert 0.02 <= result["area_km2"] <= 0.025


def test_closed_area_no_line_is_not_counted_as_water_polygon():
    # Требование: линия русла с area=no площади не имеет и в долю воды не входит.
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site = _site_xy(lat, lon, epsg)
    coords = _lonlat_ring(site, 0.0, 1000.0, 75.0, epsg)
    feature = Feature(
        30,
        "way",
        "Closed linear river",
        "river",
        {"waterway": "river", "area": "no"},
        coords,
        True,
        "line",
    )
    result = water_pack.sector_water_share(
        [feature],
        epsg=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )
    assert result["polygons"] == 0
    assert result["area_km2"] == 0.0
    assert result["by_mountain"]["子"] == 0.0


def test_linear_water_length_is_clipped_to_ring():
    # Требование: length линейной воды — это длина внутри кольца 0.5–2 км, а не целиком отрезка.
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site = _site_xy(lat, lon, epsg)
    coords = _lonlat_points(site, [(0.0, 400.0), (0.0, 2600.0)], epsg)
    feature = Feature(
        40,
        "way",
        "Linear river",
        "river",
        {"waterway": "river"},
        coords,
        False,
        "line",
    )
    lengths = water_pack.linear_water_by_sector(
        [feature],
        epsg=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )
    assert lengths["子"] == pytest.approx(1.5, abs=0.02)


def test_one_entry_per_name_keeps_distinct_water_types():
    # Требование: одна запись — на реку, но озеро и русло с одинаковым именем — разные объекты.
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site = _site_xy(lat, lon, epsg)
    river = _metric(
        id="osm-river",
        name="Same",
        kind="river",
        nearest_m=100.0,
        geom="line",
        coords=[(-0.1, 51.5), (-0.09, 51.5)],
    )
    lake = _metric(
        id="osm-lake",
        name="Same",
        kind="lake",
        nearest_m=200.0,
        geom="area",
        coords=[(-0.1, 51.5), (-0.09, 51.5), (-0.09, 51.51), (-0.1, 51.5)],
    )
    kept = water._one_entry_per_name([river, lake], site_xy=site, epsg=epsg)
    assert len(kept) == 2
    assert {item.kind for item in kept} == {"river", "lake"}


def test_tidal_tag_lookup_matches_normalized_alias():
    # Требование: «River X» и «The X» — один водоток; тег tidal его куска относится к той же реке.
    lat, lon, epsg = 51.5, -0.1, 32630
    site = _site_xy(lat, lon, epsg)
    metric = _metric(name="River Loddon", tidal=None, tidal_source=None)
    feature = Feature(
        50,
        "way",
        "The Loddon",
        "river",
        {"waterway": "river", "tidal": "yes"},
        [(-0.1, 51.5), (-0.099, 51.5)],
        False,
        "line",
    )
    water._resolve_tidal_by_tags([metric], [feature], epsg=epsg, site_xy=site)
    assert metric.tidal is True
    assert metric.tidal_source == "osm_tag"


def test_water_mouth_hill_height_is_max_over_profile():
    # Требование: высота борта — максимум превышения по всему профилю до конца замера.
    site = np.array([5000.0, 5000.0])

    def profile(dx: float, _dy: float) -> float:
        d = abs(dx)
        if 60.0 <= d <= 200.0:
            return 150.0
        if d > 200.0:
            return 125.0
        return 100.0

    grid = _ProfileGrid(site[0], site[1], profile)
    mouth = water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        site,
    )
    assert mouth is not None
    assert mouth["left_hill_m"] == pytest.approx(50.0)
    assert mouth["right_hill_m"] == pytest.approx(50.0)
    assert mouth["width_m"] == pytest.approx(200.0)
    assert mouth["width_capped"] is False


def test_water_mouth_small_enclosure_has_low_confidence():
    # Требование: при enclosure < 0.05 уверенность закрытости не выше low.
    site = np.array([5000.0, 5000.0])

    def profile(dx: float, _dy: float) -> float:
        return 120.5 if abs(dx) >= 2990.0 else 100.0

    grid = _ProfileGrid(site[0], site[1], profile)
    mouth = water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([0.0, -100.0]),
        site,
    )
    assert mouth is not None
    assert mouth["capped_sides"] == 0
    assert mouth["enclosure"] is not None and mouth["enclosure"] < 0.05
    assert mouth["closure_confidence"] == "low"


def test_i07_flags_visible_same_entry_exit(tmp_path):
    # Требование I-07: у видимого водотока вход и выход не могут быть в одной горе.
    metric = _metric(
        id="osm-i07-bad",
        name="Bad",
        kind="river",
        in_mountain="子",
        out_mountain="子",
        hidden_share=0.0,
        visible=True,
        crossings_2km=2,
        loop=None,
    )
    obj = water_pack.to_objects([metric])[0]
    quality = _pack_quality(tmp_path, [obj])
    blob = json.dumps(quality, ensure_ascii=False).replace("-", "")
    assert quality.get("valid") is False
    assert "I07" in blob


def test_i07_honors_hidden_exception(tmp_path):
    # Требование I-07: скрытая вода (hidden_share >= 0.8) не нарушает совпадение входа и выхода.
    metric = _metric(
        id="osm-i07-hidden",
        name="Hidden",
        kind="river",
        in_mountain="子",
        out_mountain="子",
        hidden_share=0.9,
        visible=False,
        crossings_2km=2,
        loop=None,
    )
    obj = water_pack.to_objects([metric])[0]
    quality = _pack_quality(tmp_path, [obj])
    blob = json.dumps(quality, ensure_ascii=False).replace("-", "")
    assert "I07" not in blob


def test_i10_flags_missing_confidence_pair(tmp_path):
    # Требование I-10: flow_chosen обязан сопровождаться flow_confidence.
    metric = _metric(
        id="osm-i10",
        name="Flow",
        kind="river",
        in_mountain="子",
        out_mountain="丑",
        crossings_2km=2,
        flow_chosen="downstream_toward_end",
        flow_confidence=None,
        flow_rule=5,
    )
    obj = water_pack.to_objects([metric])[0]
    quality = _pack_quality(tmp_path, [obj])
    blob = json.dumps(quality, ensure_ascii=False).replace("-", "")
    assert quality.get("valid") is False
    assert "I10" in blob
>>>

<<<FILE bugs.json
{
  "test_water_objects_preserve_bend_kind_and_dem_fields": "water_pack.to_objects не передаёт в WaterObject bend_kind, dem_reason, dem_slope_m_per_km и dem_slope_snr, поэтому обещанные поля измерения пропадают из пакета.",
  "test_water_objects_preserve_confluence_kind": "water_pack.to_objects отбрасывает поле kind у слияний, хотя пакет обязан содержать тип слияния.",
  "test_outflow_visibility_is_measured_from_site": "measure_feature передаёт в _line_of_sight начальную точку (0, 0) в абсолютных UTM-координатах вместо координат участка, поэтому видимость ухода воды не измеряется и получается null.",
  "test_osm_query_requests_landuse_reservoir_and_basin": "Запрос Overpass не выбирает площадные water/landuse=reservoir и landuse=basin, хотя доля воды обязана считаться по этим полигонам.",
  "test_landuse_reservoir_polygon_is_counted_in_water_share": "parse_features классифицирует landuse=reservoir/basin как other и выбрасывает полигон до расчёта доли воды.",
  "test_closed_waterway_riverbank_is_parsed_as_area_water": "Замкнутый waterway=riverbank без natural=water классифицируется как other и не попадает в площадную воду.",
  "test_closed_area_no_line_is_not_counted_as_water_polygon": "polygon_features считает полигоном любой замкнутый объект по координатам, игнорируя geom='line' и area=no, из-за чего линейное русло попадает в площадь воды.",
  "test_linear_water_length_is_clipped_to_ring": "linear_water_by_sector относит весь отрезок по его середине к кольцу/сектору и не обрезает длину по границам кольца и секторов.",
  "test_one_entry_per_name_keeps_distinct_water_types": "_one_entry_per_name группирует только по имени и сливает реку и озеро с одинаковым названием, хотя это разные водные объекты.",
  "test_tidal_tag_lookup_matches_normalized_alias": "_resolve_tidal_by_tags сравнивает имена буквально и не находит тег tidal у куска того же водотока с алиасом («River X» / «The X»).",
  "test_i07_flags_visible_same_entry_exit": "validate не записывает нарушение I-07 для видимого водотока с одинаковыми in_mountain и out_mountain при crossings_2km=2, hidden_share=0 и отсутствии петли; пакет не получает нарушение I-07."
}
>>>
