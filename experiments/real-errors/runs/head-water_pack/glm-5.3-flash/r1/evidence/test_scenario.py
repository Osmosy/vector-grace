"""Сценарные вызовы для снятия лога: только вызывают код, без assert."""

import math

import numpy as np


class _Feat:
    """Минимальный полигон воды: coords, holes — как их ждёт sector_water_share."""

    def __init__(self, coords, holes=None):
        self.coords = coords
        self.holes = holes or []


def _square_m(lat, lon, half_m):
    dlat = half_m / 111132.0
    dlon = half_m / (111132.0 * math.cos(math.radians(lat)))
    return [(lon - dlon, lat - dlat), (lon + dlon, lat - dlat),
            (lon + dlon, lat + dlat), (lon - dlon, lat + dlat),
            (lon - dlon, lat - dlat)]


def _site_xy(lat, lon, epsg):
    from geosite.water import to_utm
    return to_utm([(lon, lat)], epsg)[0]


def test_share_small_polygon_dropped_and_big_kept():
    """REQ-0001#C2/C3/C4: 40×40 м (1600 м²) отброшен, 150×150 м учтён.

    Крупный квадрат — на 1000 м к северо-востоку (азимут 45°), целиком внутри
    одного 15-градусного сектора (границы 37.5° и 52.5°) и внутри кольца 500–2000 м.
    Ожидаемая доля: 22500 / (π(2000²−500²)/24) ≈ 0.046.
    """
    from geosite import geo
    from geosite.water_pack import sector_water_share

    lat, lon = 51.5138, -0.0984
    epsg = geo.utm_epsg(lat, lon)
    dlat = 1000.0 * math.cos(math.radians(45.0)) / 111132.0
    dlon = 1000.0 * math.sin(math.radians(45.0)) / (111132.0 * math.cos(math.radians(lat)))
    big = _Feat(_square_m(lat + dlat, lon + dlon, 75.0))    # 22500 м²
    tiny = _Feat(_square_m(lat + dlat, lon + dlon, 20.0))   # 1600 м² < 2000 м²
    site = _site_xy(lat, lon, epsg)
    return sector_water_share([big, tiny], crs=epsg, site_xy=site,
                              ring_m=(500.0, 2000.0), lat=lat, lon=lon)


def test_share_hole_is_land():
    """REQ-0002: квадрат 3000×3000 с дырой 1000×1000 в круге 2 км: дыра — суша."""
    from geosite import geo
    from geosite.water_pack import sector_water_share

    lat, lon = 51.5138, -0.0984
    epsg = geo.utm_epsg(lat, lon)
    poly = _Feat(_square_m(lat, lon, 1500.0), holes=[_square_m(lat, lon, 500.0)])
    site = _site_xy(lat, lon, epsg)
    return sector_water_share([poly], crs=epsg, site_xy=site,
                              ring_m=(0.0, 2000.0), lat=lat, lon=lon)


def test_mouth_flat_plane():
    """REQ-0003#C2: плоскость — closure_index null, flat_valley, обе стороны упёрлись."""
    from affine import Affine

    from geosite import water
    from geosite.dem import DemGrid

    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    return water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                              np.array([n * res / 2, n * res / 2]))


def test_mouth_v_valley():
    """REQ-0003#C1/C3: долина со склонами 30° — формула и правило уверенности."""
    from affine import Affine

    from geosite import water
    from geosite.dem import DemGrid

    n, res, slope = 141, 50.0, 30.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                "EPSG:32630", res)
    return water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                              np.array([n * res / 2, n * res / 2]))


def test_objects_confidence_pairs():
    """REQ-0004: сборка объектов — пары уверенности рядом с эвристикой."""
    from geosite.water import WaterMetrics
    from geosite.water_pack import to_objects

    metric = WaterMetrics(
        id="osm-A-river", name="A", kind="river", order=None, nearest_m=500.0,
        in_mountain="坤", out_mountain="辰", bend="outer", bend_kind="bend",
        curvature_radius_m=2000.0, straight_at_site=False, confluences=[],
        water_mouth={"mountain": "乙", "closure_index": 0.01, "closure_reason": None,
                     "closure_confidence": "low", "enclosure": 0.01, "width_m": 4850.0,
                     "left_hill_m": 5.7, "right_hill_m": 44.5, "width_capped": True,
                     "capped_sides": 1},
        outflow_visible=True, flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end", flow_chosen="downstream_toward_end",
        flow_rule=2, flow_confidence="medium", flow_agree=True, flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083, dem_slope_snr=0.39, dem_reason=None,
        tidal=True, tidal_source="osm_tag", source="osm",
        loop=None, between_branches=False,
        crossings_2km=2, crossing_angle_deg=90.0,
    )
    return to_objects([metric])


def test_culvert_and_partly_buried():
    """REQ-0005: труба (93% скрыто) и частично скрытая река (10%)."""
    from geosite import water

    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    return [water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100,
                                  crs=32630, grid=None),
            water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100,
                                  crs=32630, grid=None)]


def test_measure_water_i07_reasons():
    """REQ-0006: канал в одной горе с причиной; дальнее русло без входа/выхода."""
    from geosite import geo, water

    lat, lon = 51.5000, -0.1000

    def ring(sign):
        d = 0.002
        return [{"lat": lat + sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon - d}]

    payload = {"elements": [
        {"type": "way", "id": 11,
         "tags": {"natural": "water", "water": "canal", "dock": "yes",
                  "name": "Test Dock"},
         "geometry": ring(2)},
        {"type": "way", "id": 12, "tags": {"waterway": "canal", "name": "Test Dock"},
         "geometry": [{"lat": lat + 0.0045, "lon": lon - 0.0004},
                      {"lat": lat + 0.0045, "lon": lon + 0.0004}]},
        {"type": "way", "id": 21, "tags": {"waterway": "river"},
         "geometry": [{"lat": lat + 0.030, "lon": lon - 0.0005},
                      {"lat": lat + 0.030, "lon": lon + 0.0005}]},
    ]}
    epsg = geo.utm_epsg(lat, lon)
    site = water.to_utm([(lon, lat)], epsg)[0]
    return water.measure_water(lat, lon, crs=epsg, grid=None, site_xy=site,
                               payload=payload, allow_network=False)


def test_confluences_lines_only():
    """REQ-0007: контуры водоёмов и линия — слияний нет, участники только линии."""
    from geosite import geo, water

    lat, lon = 51.5000, -0.1000
    d = 0.0009

    def ring(sign):
        return [{"lat": lat + sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon + d},
                {"lat": lat - sign * d, "lon": lon - d},
                {"lat": lat + sign * d, "lon": lon - d}]

    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "water", "water": "canal"},
         "geometry": ring(2)},
        {"type": "way", "id": 2, "tags": {"natural": "water", "water": "river"},
         "geometry": ring(1)},
        {"type": "way", "id": 3, "tags": {"waterway": "river", "name": "Test Brook"},
         "geometry": [{"lat": lat, "lon": lon - 0.004}, {"lat": lat, "lon": lon},
                      {"lat": lat, "lon": lon + 0.004}]},
    ]}
    epsg = geo.utm_epsg(lat, lon)
    site = water.to_utm([(lon, lat)], epsg)[0]
    feats = water.parse_features(payload)
    return water.find_confluences(feats, site_xy=site, crs=epsg, radius_m=8000)


def test_merge_alias_and_nearest_tags():
    """REQ-0008: псевдонимы склеиваются; теги — у ближайшего к участку куска."""
    from geosite import water

    def make(name, coords, tags=None, osm_id=1):
        f = water.Feature(osm_id, "way", name, "river", tags or {}, coords, False)
        f.key = f"osm-{name}-{osm_id}"
        return f

    alias_a = make("River Loddon", [(-0.10, 51.50), (-0.0995, 51.50)], osm_id=1)
    alias_b = make("The Loddon", [(-0.0993, 51.50), (-0.0985, 51.50)], osm_id=2)
    merged_alias = water.merge_by_name([alias_a, alias_b])

    tidal = make("T", [(-0.10, 51.50), (-0.099, 51.50)],
                 tags={"waterway": "river", "tidal": "yes"}, osm_id=3)
    dry = make("T", [(-0.0989, 51.50), (-0.098, 51.50)],
               tags={"waterway": "river", "tidal": "no"}, osm_id=4)
    merged_tags = water.merge_by_name([tidal, dry], near=(51.50, -0.10))
    return [merged_alias, merged_tags]
