"""Provers: вызывают geosite.validate на подготовленных пакетах и пишут записи в лог.

Каждый prover — самостоятельная функция, вызываемая из test_scenario.py; сбои одного
прovera не должны гасить записи остальных, поэтому каждый обёрнут в try/except и в любом
случае пишет итоговую запись с флагом ok.
"""

from probe import emit

from geosite import validate as V


def _base_pack():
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
                   "crossings_2km": 2, "crossing_angle_deg": 90.0,
                   "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1,
                   "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": dict(V.CODE_VERSIONS),
        "attribution": [],
    }


def _run(req, case, pack, **kwargs):
    """Прогнать validate и записать каждое нарушение отдельной записью."""
    violations = V.validate(pack, **kwargs)
    for v in violations:
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": case, "code": v.get("code"), "path": v.get("path"),
            "message": v.get("message"), "id": v.get("id"),
        })
    if not violations:
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": case, "code": None, "path": None,
            "message": "clean", "id": None,
        })
    return violations


def _safe(fn):
    """Прогнать prover; при ошибке записать её, чтобы остальные provers не пострадали."""
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        emit("PROVER.ERROR", req=[], detail={"prover": fn.__name__, "error": f"{type(exc).__name__}: {exc}"})


# REQ-0001: петля без поворота, но с площадью — по документации это нарушение I-05
def prove_i05_turn(req="REQ-0001"):
    pack = _base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 5.0,
                                "turn_deg": 90.0, "area_k": 0.5, "site_inside": True}
    _run(req, "no-turn", pack)


# REQ-0002: sun в пакете, версии нет
def prove_i11_sun(req="REQ-0002"):
    pack = _base_pack()
    pack["sun"] = {"noons": [], "noon_side": {"side8": "S"}}
    _run(req, "sun-no-version", pack)


# REQ-0003: I-07a/I-07b
def prove_i07(req="REQ-0003"):
    pack = _base_pack()
    pack["water"][0]["visible"] = True
    pack["water"][0]["out_mountain"] = pack["water"][0]["in_mountain"]
    pack["water"][0]["length_2km_m"] = 800.0
    pack["water"][0]["crossing_angle_deg"] = 90.0
    _run(req, "long-same-mountain", pack)

    pack2 = _base_pack()
    pack2["water"][0]["visible"] = False
    pack2["water"][0]["out_mountain"] = pack2["water"][0]["in_mountain"]
    pack2["water"][0]["length_2km_m"] = 800.0
    _run(req, "hidden", pack2)

    pack3 = _base_pack()
    pack3["water"][0]["visible"] = True
    pack3["water"][0]["out_mountain"] = pack3["water"][0]["in_mountain"]
    pack3["water"][0]["length_2km_m"] = 900.0
    pack3["water"][0]["geom"] = "area"
    _run(req, "area", pack3)

    pack4 = _base_pack()
    pack4["water"][0]["visible"] = True
    pack4["water"][0]["out_mountain"] = pack4["water"][0]["in_mountain"]
    pack4["water"][0]["length_2km_m"] = 120.0
    pack4["water"][0]["crossing_angle_deg"] = 90.0
    pack4["water"][0]["same_mountain_reason"] = "короткий кусок"
    _run(req, "short", pack4)
    for w in V.warnings(pack4):
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": "short", "code": None, "path": None, "kind": "warning",
            "reason": "короткий кусок" if "короткий кусок" in w else w,
            "message": w, "id": None,
        })


# REQ-0004: I-12
def prove_i12(req="REQ-0004"):
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "width_capped": True, "capped_sides": 1, "width_m": 4850.0}
    _run(req, "capped-zero", pack)

    pack2 = _base_pack()
    pack2["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                        "width_capped": False, "capped_sides": 0, "width_m": 4850.0}
    _run(req, "no-cap", pack2)


# REQ-0005: I-14
def prove_i14(req="REQ-0005"):
    pack = _base_pack()
    pack["sectors"][0].update({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                               "water_share_confidence": "high", "water_share_reason": None})
    _run(req, "no-reason", pack)

    pack2 = _base_pack()
    pack2["sectors"][0].update({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                                "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    _run(req, "ok", pack2)

    pack3 = _base_pack()
    pack3["sectors"][0].update({"water_share": 0.2, "water_share_osm": 0.2, "water_share_wc": 0.2,
                                "water_share_confidence": "high", "water_share_reason": "shadow"})
    _run(req, "high-with-reason", pack3)


# REQ-0006: I-15 сумма покрова
def prove_i15_sum(req="REQ-0006"):
    for case, cover in (
        ("wc-sum-1.05", {"water": 0.30, "water_wc": 0.20, "built": 0.70, "tree": 0.10, "open": 0.05}),
        ("wc-sum-1.4", {"water_wc": 0.5, "built": 0.4, "tree": 0.3, "open": 0.2}),
        ("osm-only", {"water": 0.9}),
    ):
        pack = _base_pack()
        pack["land_cover"] = cover
        violations = _run(req, case, pack)
        sum_viol = [v for v in violations if v["code"] == "I-15" and "сумма" in v.get("message", "")]
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": case, "code": "I-15", "path": "land_cover",
            "sum_violation": bool(sum_viol),
            "message": sum_viol[0]["message"] if sum_viol else None, "id": None,
        })


# REQ-0007: I-10
def prove_i10(req="REQ-0007"):
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01,
                                       "width_m": 100.0, "enclosure": 0.01}
    _run(req, "no-pair", pack)

    pack2 = _base_pack()
    pack2["water"][0]["flow_confidence"] = "low"
    _run(req, "low-no-warn", pack2)

    pack3 = _base_pack()
    pack3["water"][0]["flow_confidence"] = "low"
    pack3["quality"]["warnings"] = ["water.flow: low — плоский профиль"]
    _run(req, "low-with-warn", pack3)


# REQ-0008: I-06
def prove_i06(req="REQ-0008"):
    pack = _base_pack()
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"},
    ]
    _run(req, "dupe", pack)

    pack2 = _base_pack()
    pack2["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 900.0, "mountain": "卯"},
    ]
    _run(req, "distinct", pack2)


# REQ-0009: I-08
def prove_i08(req="REQ-0009"):
    pack = _base_pack()
    del pack["water"][0]["flow_rule"]
    _run(req, "no-rule", pack)


# REQ-0010: I-09
def prove_i09(req="REQ-0010"):
    pack = _base_pack()
    pack["site"]["elev_m"] = 12_000.0
    _run(req, "range", pack)

    pack2 = _base_pack()
    violations = _run(req, "dem", pack2, dem_point=35.0)
    for v in violations:
        if v["code"] == "I-09" and "DEM" in v.get("message", ""):
            emit("VALIDATE.DONE", req=[req], detail={
                "req": req, "case": "dem", "code": "I-09", "path": v.get("path"),
                "dem_check": True, "message": v.get("message"), "id": None,
            })


# REQ-0011: I-01
def prove_i01(req="REQ-0011"):
    pack = _base_pack()
    pack["sectors"][0]["mountain"] = "XX"
    _run(req, "bad-mountain", pack)

    pack2 = _base_pack()
    pack2["sectors"][0]["to_deg"] = 400.0
    _run(req, "bad-azimuth", pack2)


# REQ-0012: I-02
def prove_i02(req="REQ-0012"):
    pack = _base_pack()
    pack["water"][0]["nearest_m"] = -5.0
    _run(req, "negative", pack)

    pack2 = _base_pack()
    pack2["water"][0]["nearest_m"] = 50_000.0
    _run(req, "beyond-radius", pack2)


# REQ-0013: I-03
def prove_i03(req="REQ-0013"):
    pack = _base_pack()
    pack["sectors"][0]["rings"][0]["hill_share"] = 1.4
    _run(req, "bad-share", pack)


# REQ-0014: I-04
def prove_i04(req="REQ-0014"):
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "width_capped": True, "capped_sides": 2, "width_m": 4000.0}
    _run(req, "both-capped", pack)


# REQ-0015: apply_to_pack
def prove_apply(req="REQ-0015"):
    pack = _base_pack()
    pack["water"][0]["nearest_m"] = -1.0
    violations = V.validate(pack)
    V.apply_to_pack(pack, violations)
    emit("APPLY.DONE", req=[req], detail={
        "req": req, "case": "invalid", "valid": pack["quality"].get("valid"),
        "has_violations": bool(pack["quality"].get("violations")),
        "warn_dupes": 0,
    })
    # повторный прогон: дубли предупреждений
    pack2 = _base_pack()
    pack2["water"][0]["visible"] = True
    pack2["water"][0]["out_mountain"] = pack2["water"][0]["in_mountain"]
    pack2["water"][0]["length_2km_m"] = 120.0
    pack2["water"][0]["same_mountain_reason"] = "короткий кусок"
    V.apply_to_pack(pack2, [])
    V.apply_to_pack(pack2, [])
    warns = pack2["quality"].get("warnings") or []
    dupes = len(warns) - len(set(warns))
    emit("APPLY.DONE", req=[req], detail={
        "req": req, "case": "no-dupe-warn", "valid": pack2["quality"].get("valid"),
        "has_violations": False, "warn_dupes": dupes,
    })


# REQ-0016: «вне круга выборки» не в предупреждениях
def prove_i07b_out_of_circle(req="REQ-0016"):
    pack = _base_pack()
    pack["water"][0]["visible"] = True
    pack["water"][0]["out_mountain"] = pack["water"][0]["in_mountain"]
    pack["water"][0]["length_2km_m"] = 0.0
    pack["water"][0]["same_mountain_reason"] = "вне круга выборки"
    _run(req, "out-of-circle", pack)
    warns = V.warnings(pack)
    for w in warns:
        emit("VALIDATE.DONE", req=[req], detail={
            "req": req, "case": "out-of-circle", "code": None, "path": None, "kind": "warning",
            "reason": w, "message": w, "id": None,
        })


# REQ-0017: I-03 старые имена школ
def prove_i03_spirits(req="REQ-0017"):
    pack = _base_pack()
    _run(req, "neutral-only", pack)

    pack2 = _base_pack()
    pack2["four_spirits"]["tortoise"] = {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 1.4}
    _run(req, "old-name-bad", pack2)


# REQ-0018: I-11 версии
def prove_i11_versions(req="REQ-0018"):
    pack = _base_pack()
    pack["algo"]["water"] = "6.0.0"
    violations = _run(req, "mismatch", pack)
    for v in violations:
        if v["code"] == "I-11" and v.get("path") == "algo.water":
            both = ("6.0.0" in v.get("message", "")) and (V.CODE_VERSIONS["water"] in v.get("message", ""))
            emit("VALIDATE.DONE", req=[req], detail={
                "req": req, "case": "mismatch", "code": "I-11", "path": v.get("path"),
                "has_both_versions": both, "message": v.get("message"), "id": None,
            })

    pack2 = _base_pack()
    pack2["algo"].pop("climate", None)
    _run(req, "old-pack", pack2)


def prove_validate(args, result):
    """Хук после каждого вызова geosite.validate:validate: нейтральная запись о прогоне.

    Нарушения из result не переквалифицируются в требования: свои записи каждый prover
    делает сам, сверяя ответ со своим входом.
    """
    violations = result if isinstance(result, list) else []
    emit("VALIDATE.CALL", req=[], detail={
        "n_violations": len(violations),
        "codes": sorted({v.get("code") for v in violations if isinstance(v, dict)}),
    })


PROVE = {
    "geosite.validate:validate": prove_validate,
}


def run_all():
    """Прогнать все provers; каждый изолирован, ошибка одного не мешает остальным."""
    for fn in (prove_i05_turn, prove_i11_sun, prove_i07, prove_i12, prove_i14,
               prove_i15_sum, prove_i10, prove_i06, prove_i08, prove_i09,
               prove_i01, prove_i02, prove_i03, prove_i04, prove_apply,
               prove_i07b_out_of_circle, prove_i03_spirits, prove_i11_versions):
        _safe(fn)
