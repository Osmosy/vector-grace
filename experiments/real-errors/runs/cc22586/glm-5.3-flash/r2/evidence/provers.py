from probe import emit

import numpy as np

from geosite import validate as V, water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# ---------- REQ-0001: водные врата ----------

def _check_mouth(case, m):
    if m is None:
        return  # врата не построены — измерять нечего
    enc = m.get("enclosure")
    conf = m.get("closure_confidence")
    cs = m.get("capped_sides") or 0
    ok = True
    if cs > 0:
        ok = conf == "low"
    elif enc is not None:
        if enc < 0.05:
            ok = conf == "low"
        elif enc >= 0.2:
            ok = conf == "high"
        else:
            ok = conf == "medium"
    hills = [h for h in (m.get("left_hill_m"), m.get("right_hill_m")) if h is not None]
    min_hill = min(hills) if hills else None
    max_hill = max(hills) if hills else None
    # C5: у неупёршейся стороны борт выше порога 20 м. Какая из сторон упёрлась,
    # из результата не видно, поэтому: cs=0 → оба борта > 20; cs=1 → хотя бы один > 20;
    # cs=2 → обе упёрлись, ограничений нет.
    if cs == 0:
        c5_ok = min_hill is not None and min_hill >= 19.95
    elif cs == 1:
        c5_ok = max_hill is not None and max_hill >= 19.95
    else:
        c5_ok = True
    emit("MOUTH.DONE", req=["REQ-0001"], detail={
        "case": case,
        "capped_sides": cs,
        "closure_index": m.get("closure_index"),
        "closure_index_null": m.get("closure_index") is None,
        "closure_reason": m.get("closure_reason"),
        "enclosure": enc,
        "closure_confidence": conf,
        "width_capped": m.get("width_capped"),
        "width_m": m.get("width_m"),
        "min_hill_m": min_hill,
        "max_hill_m": max_hill,
        "conf_formula_ok": ok,
        "c5_ok": c5_ok,
    })


def prove_water_mouth_v_valley(args, result):
    _check_mouth("v_valley", result)


def prove_water_mouth_flat(args, result):
    _check_mouth("flat", result)


def prove_water_mouth_low_slope(args, result):
    _check_mouth("low_slope", result)


# ---------- REQ-0002: пересечения с кругом 2 км ----------

def _case_of_crossings(pts):
    a, b = np.asarray(pts[0], float), np.asarray(pts[1], float)
    span = float(np.hypot(*(b - a)))
    if span > 7000 and abs(a[1] - b[1]) < 1.0 and abs(a[0]) > 3000 and abs(b[0]) > 3000:
        return "chord"
    return "other"


def prove_crossings_with_circle(args, result):
    pts = args.get("pts")
    radius = args.get("radius")
    case = _case_of_crossings(pts) if pts is not None and len(pts) >= 2 else "other"
    if radius is not None and radius != 2000.0:
        return  # требование про круг 2 км
    n = len(result)
    independent = 0
    if pts is not None and radius is not None:
        a, b = np.asarray(pts[0], float), np.asarray(pts[1], float)
        length = float(np.hypot(*(b - a)))
        steps = max(2, int(length / 0.5))
        d_prev = float(np.hypot(*a)) - radius
        for k in range(1, steps + 1):
            mpt = a + (b - a) * (k / steps)
            d = float(np.hypot(*mpt)) - radius
            if (d_prev <= 0 <= d) or (d_prev >= 0 >= d):
                independent += 1
            d_prev = d
    emit("CROSS.COUNT", req=["REQ-0002"], detail={
        "case": case,
        "n_crossings": n,
        "independent_crossings": independent,
        "agree": n == independent,
    })


def _case_of_feature(f):
    name = getattr(f, "name", None) or ""
    if "Chord" in name:
        return "chord"
    if "Horseshoe" in name:
        return "horseshoe"
    if "Culvert" in name:
        return "culvert"
    if "Thames" in name:
        return "thames"
    return "other"


def prove_measure_feature(args, result):
    if result is None:
        return
    m = result
    f = args.get("feature")
    case = _case_of_feature(f)
    hidden_input = water.is_hidden(getattr(f, "tags", {}) or {})
    loop = m.loop or {}
    emit("WATER.MEASURED", req=["REQ-0002", "REQ-0003", "REQ-0004"], detail={
        "case": case,
        "name": m.name,
        "kind": m.kind,
        "hidden_input": hidden_input,
        "crossings_2km": m.crossings_2km,
        "in_mountain": m.in_mountain,
        "out_mountain": m.out_mountain,
        "bend_kind": m.bend_kind,
        "site_inside": bool(loop.get("site_inside")),
        "loop_ratio": loop.get("ratio"),
        "tidal": m.tidal,
        "tidal_null": m.tidal is None,
        "tidal_false": m.tidal is False,
        "tidal_source": m.tidal_source,
    })


# ---------- REQ-0005: инварианты ----------

def prove_validate(args, result):
    pack = args.get("pack") or {}
    codes = {v["code"] for v in result}
    emit("VALIDATE.DONE", req=["REQ-0005"], detail={
        "case": pack.get("_probe_case"),
        "codes": sorted(codes),
        "has_I04": "I-04" in codes,
        "has_I05": "I-05" in codes,
        "has_I12": "I-12" in codes,
    })


# ---------- REQ-0006: склейка ----------

def _merge_case(features):
    names = [getattr(f, "name", None) for f in features]
    if len(features) == 3 and all(n == "R" for n in names):
        return "head"
    if len(features) == 2 and all(n == "R" for n in names):
        return "distant"
    return "other"


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    emit("MERGE.DONE", req=["REQ-0006"], detail={
        "case": _merge_case(features),
        "n_lines": len(result),
        "ways": sum(m.ways for m in result),
        "coords": sum(len(m.coords) for m in result),
        "input_pieces": len(features),
    })


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth_v_valley,
    "geosite.water:_crossings_with_circle": prove_crossings_with_circle,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.validate:validate": prove_validate,
    "geosite.water:merge_by_name": prove_merge_by_name,
}
