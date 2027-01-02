import numpy as np

from probe import emit


def _mentions(text, word):
    return word.lower() in (text or "").lower()


def prove_site_reach(args, result):
    if result is None:
        emit("HYDRO.SITE_REACH", req=["REQ-0001"], detail={})
        return
    reaches = args.get("reaches")
    nearest_distance = None
    if reaches:
        nearest_distance = min(r.get("distance_m", float("inf")) for r in reaches)
    emit(
        "HYDRO.SITE_REACH",
        req=["REQ-0001"],
        detail={
            "order": result.get("order"),
            "discharge_m3s": result.get("discharge_m3s"),
            "distance_m": result.get("distance_m"),
            "hyriv_id": result.get("hyriv_id"),
            "nearest_distance_m": nearest_distance,
        },
    )


def prove_reaches_within(args, result):
    for item in result or []:
        detail = {"distance_m": item.get("distance_m")}
        if item.get("ORD_STRA") is not None:
            detail["order"] = item.get("ORD_STRA")
        if item.get("DIS_AV_CMS") is not None:
            detail["discharge_m3s"] = item.get("DIS_AV_CMS")
        emit("HYDRO.REACHES_WITHIN", req=["REQ-0001"], detail=dict(detail))


def prove_assign(args, result):
    metrics = args.get("metrics") or []
    warnings = result or []
    joined = " | ".join(warnings)
    any_assigned = False
    for m in metrics:
        order = getattr(m, "order", None)
        detail = {"name": getattr(m, "name", None)}
        if order is not None:
            detail["order"] = order
            detail["discharge_m3s"] = getattr(m, "discharge_m3s", None)
            detail["agree_share"] = getattr(m, "hydro_agree", None)
            any_assigned = True
        detail["any_assigned"] = order is not None
        detail["warning_mentions_site_hydro"] = _mentions(joined, "site.hydro")
        detail["warning_mentions_hydrorivers"] = _mentions(joined, "HydroRIVERS")
        emit("HYDRO.ASSIGN", req=["REQ-0002", "REQ-0004"], detail=dict(detail))
    emit("HYDRO.ASSIGN", req=["REQ-0002", "REQ-0004"], detail={
        "any_assigned": any_assigned,
        "warning_mentions_site_hydro": _mentions(joined, "site.hydro"),
        "warning_mentions_hydrorivers": _mentions(joined, "HydroRIVERS"),
        "n_warnings": len(warnings),
    })


def prove_distance(args, result):
    emit("HYDRO.DIST", req=["REQ-0003"], detail={"d": result})


PROVE = {
    "geosite.hydro:site_reach": prove_site_reach,
    "geosite.hydro:reaches_within": prove_reaches_within,
    "geosite.hydro:assign": prove_assign,
    "geosite.hydro:_distance_m": prove_distance,
}
