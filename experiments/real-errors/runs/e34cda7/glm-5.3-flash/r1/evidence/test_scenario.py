"""Свои входы для снятия лога: только вызовы кода проекта, без assert.

Каждый тест кормит функции geosite простыми синтетическими данными, покрывающими
и «хорошие», и «плохие» случаи, чтобы проберы в provers.py записали условия
и для выполненных, и для нарушенных требований.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics


def _make(name, coords, kind="river", tags=None, osm_id=1):
    return Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def test_scenario_merge_good_and_bad():
    a = _make("River R", [(-0.100, 51.50), (-0.0995, 51.50)], osm_id=1)
    b = _make("The R", [(-0.0994, 51.50), (-0.0985, 51.50)], osm_id=2)
    far = _make("River R", [(-0.050, 51.50), (-0.049, 51.50)], osm_id=3)
    hidden = _make("River R", [(-0.0489, 51.50), (-0.048, 51.50)],
                   tags={"tunnel": "culvert"}, osm_id=4)
    water.merge_by_name([a, b, far, hidden], near=(51.50, -0.099))


def test_scenario_loop_variants():
    ang = np.linspace(0, 2 * math.pi, 240)
    ring = np.column_stack([1200 * np.cos(ang), 1200 * (1 - np.sin(ang))])
    water._detect_loop(ring - np.array([0.0, 1200.0]))          # участок в центре кольца
    water._detect_loop(ring - np.array([0.0, -600.0]))          # участок снаружи
    straight = np.array([[x, 0.0] for x in range(0, 10000, 100)])
    water._detect_loop(straight)                                 # прямой участок — нет петли
    gentle = np.column_stack([np.linspace(0, 20000, 400) - 10000,
                              300 * np.sin(np.linspace(0, 20000, 400) / 2000)])
    water._detect_loop(gentle)                                   # мягкий изгиб — не петля


def test_scenario_mouth_valley_flat_and_half():
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    yy = (np.arange(n) + 0.5) * res
    xx, ygrid = np.meshgrid(xs, yy)
    center = np.array([n * res / 2, n * res / 2])

    v = DemGrid((100.0 + np.abs(xx - n * res / 2) * math.tan(math.radians(30))).astype("float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(v, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)

    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)

    gentle = DemGrid((100.0 + np.abs(xx - n * res / 2) * math.tan(math.radians(10))).astype("float32"),
                     Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(gentle, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center)


def test_scenario_measure_visible_hidden_and_crossing():
    # видимая река, дважды пересекающая круг 2 км (I-07 применим)
    line = [(-0.105, 51.50), (-0.100, 51.50), (-0.095, 51.50)]
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    visible = MergedLine("osm-vis-river", "Vis", "river", line, 1, False, 0.0,
                         uid="vis", tags={"waterway": "river"})
    water.measure_feature(visible, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)

    # труба по доле: culvert, невидимая
    buried = MergedLine("osm-bur-river", "Bur", "river", line, 2, False, 0.93,
                        uid="bur", tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)

    # частично засыпанная: остаётся рекой
    mixed = MergedLine("osm-mix-river", "Mix", "river", line, 2, False, 0.10,
                       uid="mix", tags={"waterway": "river", "tunnel": "culvert"})
    water.measure_feature(mixed, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)

    # труба по флагу hidden без hidden_share: kind=culvert при visible=True — баг REQ-0004#C1
    flag = MergedLine("osm-flag-river", "Flag", "river", line, 1, True, None,
                      uid="flag", tags={"waterway": "river", "tunnel": "culvert"})
    water.measure_feature(flag, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)

    # приливная: правило 2
    tidal = MergedLine("osm-tid-river", "Tid", "river", line, 1, False, 0.0,
                       uid="tid", tags={"waterway": "river", "tidal": "yes"})
    water.measure_feature(tidal, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)


def test_scenario_confluences_self_and_cross():
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    a = _make("A", [(0.000, 51.000), (0.010, 51.000)], osm_id=11)
    b = _make("B", [(0.005, 50.995), (0.005, 51.005)], osm_id=22)
    a.uid, b.uid = "a", "b"
    a.key, b.key = "osm-a-river", "osm-b-river"
    water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    # куски одной реки — не слияние
    n1 = _make("R", [(0.000, 51.002), (0.010, 51.002)], osm_id=31)
    n2 = _make("R", [(0.000, 50.998), (0.010, 50.998)], osm_id=32)
    n1.uid, n2.uid = "r-n", "r-s"
    n1.key = n2.key = "osm-r-river"
    water.find_confluences([n1, n2], site_xy=site, epsg=32630, radius_m=8000)


def test_scenario_clip_inside_and_crossing():
    inside = np.array([[x, 0.0] for x in range(0, 300, 100)], dtype=float)
    water.clip_near(inside, 12000.0)
    crossing = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(crossing, 12000.0)


def test_scenario_water_share_synthetic():
    from geosite.water_pack import sector_water_share

    # квадратный «пруд» 300×300 м в 1 км к северу от участка
    d = 150.0
    pond = _make("Pond", [(-d, 1000 - d), (d, 1000 - d), (d, 1000 + d), (-d, 1000 + d),
                          (-d, 1000 - d)], kind="lake", osm_id=99)
    sector_water_share([pond], epsg=32630, site_xy=np.array([0.0, 0.0]),
                       ring_m=(500.0, 2000.0))
    sector_water_share([], epsg=32630, site_xy=np.array([0.0, 0.0]),
                       ring_m=(2000.0, 8000.0))


def test_scenario_one_entry_per_name():
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = MergedLine("osm-r-river", "River R", "river",
                      [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)], 5, False, 0.0,
                      uid="a", tags={})
    stub = MergedLine("osm-r-river", "River R", "river",
                      [(-0.0002, 51.0002), (-0.0002, 51.0010)], 1, False, 0.0,
                      uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    water._one_entry_per_name([m_main, m_stub], site_xy=site, epsg=32630)


def test_scenario_prune_keeps_and_drops():
    from geosite.pack import _prune

    _prune({"closure_index": None, "tidal": None, "dem_reason": None,
            "water_share": None, "outflow_visible": None, "confidence": None,
            "source": None, "flow_dem_dir": None, "closure_reason": None, "exit": None,
            "plain_none": None, "empty_list": [], "empty_dict": {},
            "kept": 1, "nested": {"tidal": None, "inner_none": None}})


def test_scenario_tidal_reach_without_wide_payload():
    site = water.to_utm([(-0.10, 51.51)], 32630)[0]
    metric = WaterMetrics(
        id="osm-thames-river", name="River Thames", kind="river", order=None, nearest_m=400.0,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None, curvature_radius_m=None,
        straight_at_site=True, confluences=[], water_mouth=None, outflow_visible=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None, flow_chosen="downstream_toward_end",
        flow_rule=5, flow_confidence="medium", dem_slope_m_per_km=None, dem_slope_snr=None,
        dem_reason=None, tidal=None, tidal_source=None, source="openstreetmap",
        coords=[(-0.10, 51.51), (-0.09, 51.51)],
    )
    water._resolve_tidal_by_reach([metric], 51.51, -0.10, epsg=32630, site_xy=site,
                                  radius_m=8000, wide_payload=None, allow_network=False)


def test_scenario_to_objects_mouth_fields():
    from geosite.water_pack import to_objects

    metric = WaterMetrics(
        id="osm-A-river", name="A", kind="river", order=None, nearest_m=500.0,
        in_mountain="坤", out_mountain="辰", bend="outer", bend_kind="bend",
        curvature_radius_m=2000.0, straight_at_site=False, confluences=[],
        water_mouth={"mountain": "乙", "closure_index": 0.01, "closure_reason": None,
                     "closure_confidence": "low", "enclosure": 0.01, "width_m": 4850.0,
                     "left_hill_m": 5.7, "right_hill_m": 44.5, "width_capped": True,
                     "capped_sides": 1, "_x": 0.0, "_y": 0.0},
        outflow_visible=True, flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end", flow_chosen="downstream_toward_end",
        flow_rule=2, flow_confidence="medium", flow_agree=True, flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083, dem_slope_snr=0.39, dem_reason=None,
        tidal=True, tidal_source="osm_tag", source="osm",
        loop=None, between_branches=False, crossings_2km=2, crossing_angle_deg=90.0,
    )
    to_objects([metric])
