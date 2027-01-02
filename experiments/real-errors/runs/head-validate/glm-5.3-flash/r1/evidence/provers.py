from probe import emit

from geosite import calibrate, validate as V

_ALL = ["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005", "REQ-0006",
        "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010", "REQ-0011", "REQ-0012",
        "REQ-0013", "REQ-0014", "REQ-0015", "REQ-0016"]


def _scenario(args):
    pack = args.get("pack") or {}
    notes = ((pack.get("quality") or {}).get("notes")) or []
    return notes[0] if notes else None


def _arg(args, names, pos):
    """Достать аргумент по возможному имени параметра, иначе по позиции."""
    for n in names:
        if n in args:
            return args[n]
    vals = list(args.values())
    return vals[pos] if len(vals) > pos else None


def prove_validate(args, result):
    pack = args.get("pack") or {}
    codes = [v.get("code") for v in result]
    detail = {
        "scenario": _scenario(args),
        "has_i01": "I-01" in codes,
        "has_i02": "I-02" in codes,
        "has_i03": "I-03" in codes,
        "has_i04": "I-04" in codes,
        "has_i05": "I-05" in codes,
        "has_i06": "I-06" in codes,
        "has_i07": "I-07" in codes,
        "has_i08": "I-08" in codes,
        "has_i09": "I-09" in codes,
        "has_i10": "I-10" in codes,
        "has_i11": "I-11" in codes,
        "has_i12": "I-12" in codes,
        "i10_count": sum(1 for c in codes if c == "I-10"),
        "i14_count": sum(1 for c in codes if c == "I-14"),
        "i15_count": sum(1 for c in codes if c == "I-15"),
        "empty": len(result) == 0,
    }
    for v in result:
        if v.get("code") == "I-11" and v.get("path") == "algo.water":
            msg = str(v.get("message", ""))
            detail["has_i11_water"] = True
            detail["msg_has_old"] = "6.0.0" in msg
            detail["msg_has_code"] = V.CODE_VERSIONS.get("water") is not None and str(V.CODE_VERSIONS["water"]) in msg
    emit("V.VALIDATE", req=_ALL, detail=detail)


def prove_warnings(args, result):
    strings = [str(s) for s in (result or [])]
    detail = {
        "scenario": _scenario(args),
        "n": len(strings),
        "empty": len(strings) == 0,
        "has_short": any("короткий кусок" in s for s in strings),
        "has_tangent": any("касательная" in s for s in strings),
        "has_loop": any("петля" in s for s in strings),
        "has_outside": any("вне круга выборки" in s for s in strings),
    }
    emit("V.WARN", req=_ALL, detail=detail)


def prove_apply(args, result):
    pack = args.get("pack") or {}
    quality = pack.get("quality") or {}
    warns = quality.get("warnings") or []
    detail = {
        "scenario": _scenario(args),
        "valid": quality.get("valid"),
        "violations_count": len(quality.get("violations") or []),
        "warn_count": sum(1 for w in warns if "I-07b" in str(w)),
    }
    emit("V.APPLY", req=_ALL, detail=detail)


def prove_conf(args, result):
    detail = {
        "layer": _arg(args, ["layer", "kind", "dem_kind"], 0),
        "built": _arg(args, ["built_share", "built"], 1),
        "conf": result,
    }
    emit("DEM.CONF", req=_ALL, detail=detail)


def prove_block(args, result):
    r = result or {}
    detail = {
        "source": _arg(args, ["source"], 0),
        "kind": r.get("kind"),
        "res": r.get("resolution_m"),
        "datum": r.get("vertical_datum"),
    }
    emit("DEM.BLOCK", req=_ALL, detail=detail)


def prove_reason(args, result):
    detail = {
        "osm": _arg(args, ["osm_share", "osm"], 0),
        "wc": _arg(args, ["wc_share", "wc"], 1),
        "built": _arg(args, ["built_share", "built"], 2),
        "tidal": _arg(args, ["tidal"], 3),
        "linear_km": _arg(args, ["linear_km"], 4),
        "reason": result,
        "reason_exists": result is not None,
    }
    emit("CAL.REASON", req=_ALL, detail=detail)


def prove_conf_cal(args, result):
    detail = {
        "osm": _arg(args, ["osm_share", "osm"], 0),
        "wc": _arg(args, ["wc_share", "wc"], 1),
        "conf": result,
    }
    emit("CAL.CONF", req=_ALL, detail=detail)


def prove_choose(args, result):
    detail = {
        "osm": _arg(args, ["osm_share", "osm"], 0),
        "wc": _arg(args, ["wc_share", "wc"], 1),
        "reason": _arg(args, ["reason"], 2),
        "chosen": result,
    }
    emit("CAL.CHOOSE", req=_ALL, detail=detail)


def prove_explain(args, result):
    code = _arg(args, ["code"], 0)
    detail = {"code": code, "text": result, "explain_none_exists": result is not None}
    if code == "bridge":
        detail["explain_bridge"] = result
    emit("CAL.EXPLAIN", req=_ALL, detail=detail)
    # Закрытый список причин — константа модуля; снимаем её рядом с explain,
    # отдельной функции reasons в calibrate нет.
    reasons = set(getattr(calibrate, "REASONS", None) or ())
    emit("CAL.REASONS", req=_ALL, detail={
        "n": len(reasons),
        "has_bridge": "bridge" in reasons,
        "has_sea_in_ring": "sea_in_ring" in reasons,
    })


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.validate:apply_to_pack": prove_apply,
    "geosite.dem:relief_confidence": prove_conf,
    "geosite.dem:file_block": prove_block,
    "geosite.calibrate:reason_for": prove_reason,
    "geosite.calibrate:confidence_for": prove_conf_cal,
    "geosite.calibrate:choose": prove_choose,
    "geosite.calibrate:explain": prove_explain,
}
