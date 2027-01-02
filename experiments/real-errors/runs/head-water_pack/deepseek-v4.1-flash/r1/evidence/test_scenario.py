import math

import numpy as np

from geosite import geo, water, water_pack
from geosite.water import Feature, WaterMetrics


LAT = 51.5
LON = 0.0


def _offset_point(dx_m, dy_m):
    lon = LON + dx_m / (111320.0 * math.cos(math.radians(LAT)))
    lat = LAT + dy_m / 111320.0
    return (lon, lat)


def _square(lat, lon, half_m):
    dlat = half_m / 111320.0
    dlon = half_m / (111320.0 * math.cos(math.radians(lat)))
    return [
        (lon - dlon, lat - dlat),
        (lon + dlon, lat - dlat),
        (lon + dlon, lat + dlat),
        (lon - dlon, lat + dlat),
        (lon - dlon, lat - dlat),
    ]


def _circle(lat, lon, radius_m, steps=48):
    pts = []
    dlon_scale = 111320.0 * math.cos(math.radians(lat))
    for k in range(steps + 1):
        a = 2.0 * math.pi * k / steps
        east = radius_m * math.sin(a)
        north = radius_m * math.cos(a)
        pts.append((lon + east / dlon_scale, lat + north / 111320.0))
    return pts


def _line_feature(osm_id, name, coords, kind="river"):
    f = Feature(osm_id, "way", name, kind, {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    f.geom = "line"
    return f


def _area_feature(osm_id, name, coords, kind="lake", holes=None):
    f = Feature(osm_id, "way", name, kind, {"natural": "water"}, coords, True)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    f.geom = "area"
    if holes is not None:
        f.holes = holes
    return f


def test_scenario_closed_waterway_is_not_area():
    epsg = geo.utm_epsg(LAT, LON)
    site = water.to_utm([(LON, LAT)], epsg)[0]

    closed_line = _line_feature(
        9001,
        "Closed Canal",
        _circle(LAT, LON, 1000.0),
        kind="canal",
    )

    water_pack.polygon_features([closed_line])
    water_pack.sector_water_share(
        [closed_line],
        crs=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )
    water_pack.linear_water_by_sector(
        [closed_line],
        crs=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )


def test_scenario_linear_length_is_clipped_to_ring_and_sectors():
    epsg = geo.utm_epsg(LAT, LON)
    site = water.to_utm([(LON, LAT)], epsg)[0]

    northward = _line_feature(
        9002,
        "Northward",
        [_offset_point(0.0, 0.0), _offset_point(0.0, 3000.0)],
        kind="river",
    )
    water_pack.linear_water_by_sector(
        [northward],
        crs=epsg,
        site_xy=site,
        ring_m=(500.0, 2000.0),
    )

    diagonal = _line_feature(
        9006,
        "Diagonal",
        [_offset_point(-800.0, -800.0), _offset_point(800.0, 800.0)],
        kind="river",
    )
    water_pack.linear_water_by_sector(
        [diagonal],
        crs=epsg,
        site_xy=site,
        ring_m=(0.0, 2000.0),
    )


def test_scenario_sector_water_share_small_pond_and_hole():
    epsg = geo.utm_epsg(LAT, LON)
    site = water.to_utm([(LON, LAT)], epsg)[0]

    small = _area_feature(
        9004,
        "Small Pond",
        _square(LAT, LON, 20.0),
        kind="lake",
    )
    water_pack.sector_water_share(
        [small],
        crs=epsg,
        site_xy=site,
        ring_m=(0.0, 2000.0),
    )

    outer = _square(LAT, LON, 800.0)
    hole = _square(LAT, LON, 300.0)
    with_hole = _area_feature(
        9005,
        "Lake With Island",
        outer,
        kind="lake",
        holes=[hole],
    )
    water_pack.sector_water_share(
        [with_hole],
        crs=epsg,
        site_xy=site,
        ring_m=(0.0, 2000.0),
    )


def test_scenario_to_objects_keeps_confluence_kind():
    metric = WaterMetrics(
        id="osm-A-river",
        name="A",
        kind="river",
        order=None,
        nearest_m=500.0,
        in_mountain="坤",
        out_mountain="辰",
        bend="outer",
        bend_kind="bend",
        curvature_radius_m=2000.0,
        straight_at_site=False,
        confluences=[
            {
                "with": "osm-B-river",
                "dist_m": 123.0,
                "mountain": "子",
                "kind": "canal_junction",
            }
        ],
        water_mouth={
            "mountain": "乙",
            "closure_index": 0.01,
            "closure_reason": None,
            "closure_confidence": "low",
            "enclosure": 0.01,
            "width_m": 4850.0,
            "left_hill_m": 5.7,
            "right_hill_m": 44.5,
            "width_capped": True,
            "capped_sides": 1,
            "_x": 0.0,
            "_y": 0.0,
        },
        outflow_visible=True,
        flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end",
        flow_chosen="downstream_toward_end",
        flow_rule=2,
        flow_confidence="medium",
        flow_agree=True,
        flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason=None,
        tidal=True,
        tidal_source="osm_tag",
        tidal_reason="тестовая причина",
        source="osm",
        loop=None,
        between_branches=False,
        crossings_2km=2,
        crossing_angle_deg=90.0,
    )

    water_pack.to_objects([metric])
