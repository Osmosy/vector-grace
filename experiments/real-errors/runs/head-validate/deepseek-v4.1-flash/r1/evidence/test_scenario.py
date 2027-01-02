from geosite import validate as V


def _pack(marker, *, water=None, sectors=None, land_cover=None, quality=None):
    pack = {
        "schema": "site_pack/1",
        "query": {"input": marker, "kind": "point", "resolved_by": "scenario"},
        "site": {
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 30.0,
            "precision": "point",
            "utm_epsg": 32630,
        },
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "model",
            "confidence": "low",
            "near_boundary": False,
        },
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [] if sectors is None else sectors,
        "water": [] if water is None else water,
        "quality": {"warnings": [], "notes": []} if quality is None else quality,
        "algo": dict(V.CODE_VERSIONS),
        "attribution": [],
    }
    if land_cover is not None:
        pack["land_cover"] = land_cover
    return pack


def _water(**over):
    item = {
        "id": "w-scenario",
        "name": "Scenario water",
        "kind": "river",
        "geom": "line",
        "nearest_m": 500.0,
        "in_mountain": "坤",
        "out_mountain": "坤",
        "visible": True,
        "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
        "crossings_2km": 2,
        "loop": None,
        "confluences": [],
        "flow_chosen": "downstream_toward_end",
        "flow_rule": 1,
        "flow_confidence": "high",
        "water_mouth": None,
    }
    item.update(over)
    return item


def _sector(**over):
    item = {"mountain": "子", "from_deg": 352.5, "to_deg": 7.5, "rings": []}
    item.update(over)
    return item


def test_scenario_i05_loop_rules():
    V.validate(
        _pack(
            "SCEN-I05-OK",
            water=[
                _water(
                    id="i05-ok",
                    loop={
                        "gap_m": 1000.0,
                        "along_m": 5000.0,
                        "ratio": 5.0,
                        "turn_deg": 200.0,
                        "area_k": 0.1,
                    },
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I05-RATIO",
            water=[
                _water(
                    id="i05-ratio",
                    loop={
                        "gap_m": 1000.0,
                        "along_m": 1500.0,
                        "ratio": 1.5,
                        "turn_deg": 270.0,
                        "area_k": 0.1,
                    },
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I05-TURN",
            water=[
                _water(
                    id="i05-turn",
                    loop={
                        "gap_m": 1000.0,
                        "along_m": 5000.0,
                        "ratio": 5.0,
                        "turn_deg": 90.0,
                        "area_k": 0.1,
                    },
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I05-AREA",
            water=[
                _water(
                    id="i05-area",
                    loop={
                        "gap_m": 1000.0,
                        "along_m": 5000.0,
                        "ratio": 5.0,
                        "turn_deg": 270.0,
                        "area_k": 0.01,
                    },
                )
            ],
        )
    )


def test_scenario_i07_rules():
    V.validate(_pack("SCEN-I07-VISIBLE", water=[_water(id="i07-vis", visible=True)]))
    V.validate(
        _pack(
            "SCEN-I07-HIDDEN-MINOR",
            water=[_water(id="i07-minor", visible=True, hidden_share=0.2)],
        )
    )
    V.validate(
        _pack(
            "SCEN-I07-HIDDEN-MAX",
            water=[_water(id="i07-max", visible=True, hidden_share=0.95)],
        )
    )
    V.validate(
        _pack(
            "SCEN-I07-SHORT",
            water=[
                _water(
                    id="i07-short",
                    visible=True,
                    length_2km_m=120.0,
                    crossing_angle_deg=90.0,
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I07-TANGENT",
            water=[
                _water(
                    id="i07-tan",
                    visible=True,
                    length_2km_m=900.0,
                    crossing_angle_deg=4.0,
                )
            ],
        )
    )

    old_no_angle = _water(id="i07-old-noangle", visible=True, crossings_2km=2)
    old_no_angle.pop("length_2km_m", None)
    old_no_angle.pop("crossing_angle_deg", None)
    V.validate(_pack("SCEN-I07-OLD-NOANGLE", water=[old_no_angle]))

    old_angle = _water(id="i07-old-angle", visible=True, crossings_2km=2)
    old_angle.pop("length_2km_m", None)
    V.validate(_pack("SCEN-I07-OLD-ANGLE", water=[old_angle]))


def test_scenario_i07b_warnings():
    base = _water(
        id="warn",
        visible=True,
        nearest_m=500.0,
        length_2km_m=120.0,
        same_mountain_reason="короткий кусок",
    )
    V.warnings(_pack("SCEN-WARN-SHORT", water=[base]))

    far = dict(base)
    far["nearest_m"] = 5000.0
    V.warnings(_pack("SCEN-WARN-FAR", water=[far]))

    outside = dict(base)
    outside["same_mountain_reason"] = "вне круга выборки"
    V.warnings(_pack("SCEN-WARN-OUT", water=[outside]))

    area = dict(base)
    area["same_mountain_reason"] = "петля"
    area["geom"] = "area"
    V.warnings(_pack("SCEN-WARN-AREA", water=[area]))

    tangent = dict(base)
    tangent["same_mountain_reason"] = "касательная"
    tangent["length_2km_m"] = 900.0
    tangent["crossing_angle_deg"] = 4.0
    V.warnings(_pack("SCEN-WARN-TANGENT", water=[tangent]))

    hidden = dict(base)
    hidden["same_mountain_reason"] = "петля"
    hidden["visible"] = False
    V.warnings(_pack("SCEN-WARN-HIDDEN", water=[hidden]))


def test_scenario_apply_to_pack():
    pack = _pack(
        "SCEN-APPLY",
        water=[
            _water(
                id="apply-w",
                nearest_m=-5.0,
                length_2km_m=120.0,
                same_mountain_reason="короткий кусок",
            )
        ],
    )
    violations = V.validate(pack)
    V.apply_to_pack(pack, violations)

    clean = _pack("SCEN-APPLY-CLEAN")
    clean_violations = V.validate(clean)
    V.apply_to_pack(clean, clean_violations)


def test_scenario_i10_rules():
    flow_missing = _water(id="i10-flow")
    flow_missing.pop("flow_confidence", None)
    V.validate(_pack("SCEN-I10-FLOW-MISS", water=[flow_missing]))

    V.validate(
        _pack(
            "SCEN-I10-CLOSURE-MISS",
            water=[_water(id="i10-closure", water_mouth={"closure_index": 0.5})],
        )
    )
    V.validate(
        _pack(
            "SCEN-I10-ENCLOSURE-MISS",
            water=[_water(id="i10-enclosure", water_mouth={"enclosure": True})],
        )
    )
    V.validate(
        _pack(
            "SCEN-I10-LOW",
            water=[_water(id="i10-low", flow_confidence="low")],
        )
    )
    V.validate(
        _pack(
            "SCEN-I10-LOW-WARN",
            water=[_water(id="i10-low-w", flow_confidence="low")],
            quality={"warnings": ["water.flow: low"], "notes": []},
        )
    )


def test_scenario_i11_rules():
    pack = _pack("SCEN-I11-MISMATCH", water=[_water(id="i11-w")])
    pack["algo"] = dict(V.CODE_VERSIONS)
    pack["algo"]["water"] = "0.0.0"
    V.validate(pack)

    old = _pack("SCEN-I11-MISSING-CLIMATE", water=[_water(id="i11-w2")])
    old["algo"].pop("climate", None)
    V.validate(old)


def test_scenario_i14_i15_rules():
    V.validate(
        _pack(
            "SCEN-I14-NOREASON",
            sectors=[
                _sector(
                    water_share=0.8,
                    water_share_osm=0.8,
                    water_share_wc=0.1,
                    water_share_confidence="high",
                    water_share_reason=None,
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I14-HIGH",
            sectors=[
                _sector(
                    water_share=0.8,
                    water_share_osm=0.8,
                    water_share_wc=0.1,
                    water_share_confidence="high",
                    water_share_reason="tidal_flat",
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I14-LOW",
            sectors=[
                _sector(
                    water_share=0.8,
                    water_share_osm=0.8,
                    water_share_wc=0.1,
                    water_share_confidence="low",
                    water_share_reason="tidal_flat",
                )
            ],
        )
    )
    V.validate(
        _pack(
            "SCEN-I14-WITHIN-REASONHIGH",
            sectors=[
                _sector(
                    water_share=0.2,
                    water_share_osm=0.2,
                    water_share_wc=0.2,
                    water_share_confidence="high",
                    water_share_reason="shadow",
                )
            ],
        )
    )

    V.validate(
        _pack(
            "SCEN-I15-RANGE",
            land_cover={
                "water": 1.4,
                "water_wc": 0.1,
                "built": 0.1,
                "tree": 0.1,
                "open": 0.1,
            },
        )
    )
    V.validate(
        _pack(
            "SCEN-I15-OVER",
            land_cover={
                "water": 0.30,
                "water_wc": 0.20,
                "built": 0.70,
                "tree": 0.10,
                "open": 0.05,
            },
        )
    )
    V.validate(
        _pack(
            "SCEN-I15-OSM-EXCLUDED",
            land_cover={
                "water": 0.9,
                "water_wc": 0.2,
                "built": 0.4,
                "tree": 0.2,
                "open": 0.1,
            },
        )
    )


def test_scenario_dem_layer_rules():
    miss = _pack(
        "SCEN-DEMLAYER-MISS",
        quality={
            "dem_kind": "dsm_smoothed",
            "dem_confidence": "high",
            "warnings": [],
            "notes": [],
        },
    )
    miss["point"] = {"slope_deg": 1.0}
    miss["dragon_vein"] = {"length_km": 1.0}
    V.validate(miss)

    ok = _pack(
        "SCEN-DEMLAYER-OK",
        quality={
            "dem_kind": "dsm_smoothed",
            "dem_confidence": "high",
            "warnings": [],
            "notes": [],
        },
    )
    ok["point"] = {"slope_deg": 1.0, "dem_layer": "dsm_smoothed"}
    ok["dragon_vein"] = {"length_km": 1.0, "dem_layer": "dsm_smoothed"}
    V.validate(ok)

    V.validate(
        _pack(
            "SCEN-DEMLAYER-LOW",
            quality={
                "dem_kind": "dsm_smoothed",
                "dem_confidence": "low",
                "warnings": [],
                "notes": [],
            },
        )
    )
    V.validate(
        _pack(
            "SCEN-DEMLAYER-LOW-WARN",
            quality={
                "dem_kind": "dsm_smoothed",
                "dem_confidence": "low",
                "warnings": [
                    "рельеф: уверенность полей по рельефу low (П7): слой dsm_smoothed"
                ],
                "notes": [],
            },
        )
    )
