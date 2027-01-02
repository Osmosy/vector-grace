"""Сценарные входы: только вызывают код, без assert."""


def test_scenario_gradient_plane():
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import terrain

    n, res = 41, 100.0
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    g = DemGrid((300 + 0.2 * yy).astype("float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    terrain.gradient(g)


def test_scenario_mountain_sectors_deterministic():
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import terrain

    n, res = 201, 100.0
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    g = DemGrid((100 + 40 * np.sin(xx / 2000) * np.cos(yy / 3000)).astype("float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    for _ in range(2):
        frame = terrain.polar_frame(g, n * res / 2, n * res / 2)
        z0 = g.point_value(n * res / 2, n * res / 2)
        terrain.mountain_sectors(g, frame, z0)


def test_scenario_four_spirits_axis():
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import terrain

    res, n = 200.0, 401
    cx = cy = n * res / 2
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    g = DemGrid((100 + 80 * np.exp(-((xx - cx - 3000) ** 2 + (yy - cy) ** 2) / (2 * 1000 ** 2))).astype("float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    frame = terrain.polar_frame(g, cx, cy)
    z0 = g.point_value(cx, cy)
    terrain.four_spirits(g, frame, z0, facing_deg=0.0, meso_km=8.0)
    terrain.four_spirits(g, frame, z0, facing_deg=180.0, meso_km=8.0)


def test_scenario_dragon_vein():
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import terrain

    res, n = 200.0, 401
    cx = cy = n * res / 2
    peak_x, peak_y = cx + 6000, cy + 6000
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    cone = DemGrid((100 + 150 * np.exp(-((xx - peak_x) ** 2 + (yy - peak_y) ** 2) / (2 * 3000 ** 2))).astype("float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    terrain.dragon_vein(cone, cx, cy, 100.0, max_km=30)
    flat = DemGrid(np.full((n, n), 50.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    terrain.dragon_vein(flat, 10_000, 10_000, 50.0, max_km=10)


def test_scenario_validate_matrix():
    from geosite import validate as V

    def base():
        return {
            "schema": "site_pack/1",
            "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
            "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
            "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                            "source": "model", "confidence": "low", "near_boundary": False},
            "chart_year": {"value": 2026, "source": "current_year"},
            "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                         "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                    "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
            "four_spirits": {"back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                             "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                             "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                             "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                             "left_vs_right": 1.0},
            "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                       "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                       "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                       "confluences": [], "flow_chosen": "downstream_toward_end",
                       "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
            "quality": {"dem": "test", "warnings": [], "notes": []},
            "algo": dict(V.CODE_VERSIONS),
            "attribution": [],
        }

    clean = base()
    clean["_scenario"] = "clean"
    V.validate(clean)

    multi = base()
    multi["_scenario"] = "multi"
    multi["site"]["elev_m"] = 12000.0
    multi["water"][0]["nearest_m"] = -1.0
    V.validate(multi)

    invalid = base()
    invalid["_scenario"] = "invalid"
    invalid["water"][0]["nearest_m"] = -1.0
    V.apply_to_pack(invalid, V.validate(invalid))

    clean2 = base()
    clean2["_scenario"] = "clean"
    V.apply_to_pack(clean2, V.validate(clean2))

    i07a = base()
    i07a["water"][0]["visible"] = True
    i07a["water"][0]["out_mountain"] = i07a["water"][0]["in_mountain"]
    i07a["water"][0]["length_2km_m"] = 800.0
    i07a["water"][0]["crossing_angle_deg"] = 90.0
    V.validate(i07a)

    i07b = base()
    i07b["water"][0]["visible"] = True
    i07b["water"][0]["out_mountain"] = i07b["water"][0]["in_mountain"]
    i07b["water"][0]["length_2km_m"] = 120.0
    i07b["water"][0]["crossing_angle_deg"] = 90.0
    i07b["water"][0]["same_mountain_reason"] = "короткий кусок"
    V.validate(i07b)
    V.warnings(i07b)

    tangent = base()
    tangent["water"][0]["visible"] = True
    tangent["water"][0]["out_mountain"] = tangent["water"][0]["in_mountain"]
    tangent["water"][0]["length_2km_m"] = 900.0
    tangent["water"][0]["crossing_angle_deg"] = 4.0
    tangent["water"][0]["same_mountain_reason"] = "касательная"
    V.validate(tangent)
    V.warnings(tangent)

    area = base()
    area["water"][0]["visible"] = True
    area["water"][0]["out_mountain"] = area["water"][0]["in_mountain"]
    area["water"][0]["length_2km_m"] = 900.0
    area["water"][0]["geom"] = "area"
    V.validate(area)

    far = base()
    far["water"][0]["visible"] = True
    far["water"][0]["out_mountain"] = far["water"][0]["in_mountain"]
    far["water"][0]["length_2km_m"] = 900.0
    far["water"][0]["nearest_m"] = 5000.0
    V.validate(far)

    i04 = base()
    i04["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                      "width_capped": True, "capped_sides": 2, "width_m": 4000.0}
    V.validate(i04)

    i12 = base()
    i12["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                      "width_capped": True, "capped_sides": 1, "width_m": 4850.0}
    V.validate(i12)

    i05a = base()
    i05a["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0, "site_inside": False}
    V.validate(i05a)

    i05b = base()
    i05b["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5}
    V.validate(i05b)

    i05ok = base()
    i05ok["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "site_inside": True}
    V.validate(i05ok)

    i06bad = base()
    i06bad["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"}]
    V.validate(i06bad)

    i06ok = base()
    i06ok["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 900.0, "mountain": "卯"}]
    V.validate(i06ok)

    i10a = base()
    i10a["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01,
                                       "closure_confidence": "low", "width_m": 100.0}
    V.validate(i10a)

    i10b = base()
    del i10b["water"][0]["water_mouth"]["closure_confidence"]
    V.validate(i10b)

    i10c = base()
    i10c["water"][0]["flow_confidence"] = "low"
    V.validate(i10c)

    i10d = base()
    i10d["water"][0]["flow_confidence"] = "low"
    i10d["quality"]["warnings"] = ["water.flow: low — плоский профиль"]
    V.validate(i10d)

    i11 = base()
    i11["algo"]["water"] = "6.0.0"
    V.validate(i11)

    old = base()
    old["_scenario"] = "old_pack_no_climate"
    old["algo"].pop("climate", None)
    V.validate(old)

    i14a = base()
    i14a["_scenario"] = "i14_no_reason"
    i14a["sectors"][0].update({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                               "water_share_confidence": "high", "water_share_reason": None})
    V.validate(i14a)

    i14b = base()
    i14b["_scenario"] = "i14_ok"
    i14b["sectors"][0].update({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                               "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    V.validate(i14b)

    i14c = base()
    i14c["_scenario"] = "i14_high_with_reason"
    i14c["sectors"][0].update({"water_share": 0.2, "water_share_osm": 0.2, "water_share_wc": 0.2,
                               "water_share_confidence": "high", "water_share_reason": "shadow"})
    V.validate(i14c)

    i15a = base()
    i15a["_scenario"] = "i15_out_of_range"
    i15a["sectors"][0].update({"water_share": 1.4, "water_share_osm": 1.4, "water_share_wc": 1.2,
                               "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    V.validate(i15a)

    i15b = base()
    i15b["_scenario"] = "i15_sum_over"
    i15b["land_cover"] = {"water": 0.30, "water_wc": 0.20, "built": 0.70, "tree": 0.10, "open": 0.05}
    V.validate(i15b)

    i15c = base()
    i15c["_scenario"] = "i15_fine"
    i15c["land_cover"] = {"water": 0.30, "water_wc": 0.28, "built": 0.60, "tree": 0.10, "open": 0.02}
    V.validate(i15c)


def test_scenario_calibrate():
    from geosite import calibrate

    calibrate.reason_for(0.0, 0.35, linear_km=1.2)
    calibrate.confidence_for(0.0, 0.35, ring_diff=0.1, reason="axis_line")
    calibrate.reason_for(0.02, 0.09, built_share=0.8)
    calibrate.reason_for(0.02, 0.09, built_share=0.1)
    calibrate.reason_for(0.042, 0.194, built_share=0.8)
    calibrate.reason_for(0.49, 0.39, tidal=True)
    calibrate.reason_for(0.49, 0.39, tidal=False)
    calibrate.choose(0.49, 0.39, reason="tidal_flat")
    calibrate.choose(0.004, 0.12, reason="stale_osm")
    calibrate.choose(0.042, 0.194, reason="stale_osm")
    calibrate.choose(0.10, 0.20, reason="stale_osm")
    calibrate.choose(0.04, 0.06, reason="stale_osm")
    calibrate.choose(0.02, 0.09, reason="shadow")
    calibrate.choose(0.0, 0.35, reason="axis_line")


def test_scenario_pack_helpers():
    from geosite import pack as P

    area_props = {"id": "w1", "name": "Basin", "kind": "dock", "geom": "area",
                  "nearest_m": 800.0, "in_mountain": "坤", "out_mountain": "辰",
                  "tidal": None, "water_mouth": None, "confluences": []}
    line_props = {"id": "w2", "name": "R", "kind": "river", "geom": "line", "nearest_m": 100.0}
    P._strip_area_fields(area_props)
    P._strip_area_fields(line_props)

    P._prune({"closure_index": None, "tidal": None, "foo": None, "bar": [], "baz": {}})

    class Fake:
        def __init__(self, kind, nearest, confluences=()):
            self.kind = kind
            self.nearest_m = nearest
            self.confluences = list(confluences)
            self.id = kind + str(nearest)

    objs = [Fake("river", 2500.0), Fake("river", 3500.0), Fake("dock", 1800.0),
            Fake("dock", 2500.0), Fake("stream", 900.0), Fake("stream", 1500.0),
            Fake("river", 5000.0, confluences=[{"with": "x", "dist_m": 10.0}])]
    P.trim_water(objs)


def test_scenario_sun():
    from geosite import sun

    sun.noons(51.5138, -0.0984)
    sun.noons(-33.8568, 151.2153)
    sun.noon_side(51.5138, -0.0984)
    sun.noon_side(-33.8568, 151.2153)
    sun.noon_side(1.3521, 103.8198)
    sun.block(-33.8568, 151.2153)
