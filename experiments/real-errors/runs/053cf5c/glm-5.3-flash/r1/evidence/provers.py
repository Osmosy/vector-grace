"""Проферы: записи в лог после вызовов функций geosite. Код проекта не меняется."""

from probe import emit

TIDAL_SOURCES = {"osm_tag", "known_limit", "table", "osm"}


def _flag(v):
    return bool(v)


def prove_sea_detect(args, result):
    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    radius_km = args.get("radius_km", 8.0) or 8.0
    near_m = radius_km * 1000.0
    wc = args.get("wc_share")
    gsw = args.get("gsw_share")
    sat = max([v for v in (wc, gsw) if isinstance(v, (int, float))], default=None)
    osm_ws = args.get("osm_water_share")
    water = args.get("water") or []
    osm_evidence = any(e.get("kind") in {"coastline", "coastline_wide", "polygon", "tidal"}
                       for e in result.get("evidence") or [])
    tidal_in_evidence = any(e.get("kind") == "tidal" for e in result.get("evidence") or [])
    nearest = result.get("nearest_m")
    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002"], detail={
        "coast_near": _flag(coast_m is not None and coast_m <= near_m),
        "coast_wide_only": _flag(coast_wide_m is not None and coast_wide_m <= 15000.0
                                 and (coast_m is None or coast_m > near_m)),
        "coast_wide_near": _flag((coast_m is not None and coast_m <= 15000.0)
                                 or (coast_wide_m is not None and coast_wide_m <= 15000.0)),
        "sat_high": _flag(sat is not None and sat >= 0.30),
        "osm_evidence": _flag(osm_evidence),
        "osm_explains": _flag(osm_ws is not None and sat is not None
                              and osm_ws >= 0.7 * sat),
        "has_data": _flag(sat is not None or osm_evidence or bool(water)),
        "tidal_water": _flag(any(isinstance(w, dict) and w.get("tidal") is True for w in water)),
        "tidal_in_evidence": _flag(tidal_in_evidence),
        "bay_polygon": _flag(any(isinstance(w, dict) and w.get("kind") == "sea" for w in water)
                             or bool(args.get("sea_polygons"))),
        "present": result.get("present"),
        "confidence": result.get("confidence"),
        "kind": result.get("kind"),
        "deprecated": _flag(result.get("deprecated_sea_in_ring")),
        "nearest_gt_2000": _flag(nearest is not None and nearest > 2000.0),
        "evidence_kinds": sorted({e.get("kind") for e in result.get("evidence") or []}),
    })


def prove_sea_conflict_warning(args, result):
    text = result if isinstance(result, str) else None
    emit("SEA.WARN", req=["REQ-0001"], detail={
        "is_conflict": _flag(text is not None),
        "prefix_ok": _flag(text is not None and text.startswith("sea_conflict")),
        "present": (args.get("sea") or {}).get("present"),
    })


def prove_grid_crs(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    radius = args.get("radius_km", args.get("radius", 8.0))
    try:
        radius = float(radius)
    except (TypeError, ValueError):
        radius = 8.0
    emit("GRID.CRS", req=["REQ-0003"], detail={
        "lat": lat,
        "lon": lon,
        "radius_km": radius,
        "radius_over_50": _flag(radius > 50.0),
        "kind": result.get("kind"),
        "reason": result.get("reason"),
        "crs": str(result.get("crs")),
    })


def prove_convergence_deg(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    crs = str(args.get("crs", ""))
    is_aeqd_centered = ("lat_0=" in crs and ("lat_0=%s" % lat) in crs
                        and ("lon_0=%s" % lon) in crs)
    emit("GEO.CONV", req=["REQ-0004"], detail={
        "lat": lat,
        "lon": lon,
        "crs": crs,
        "epsg_utm": _flag(crs.isdigit()),
        "aeqd_centered": _flag(is_aeqd_centered),
        "gamma": result,
        "gamma_ok": _flag(isinstance(result, (int, float))
                          and abs(result - 2.27) <= 0.05),
    })


def prove_declination(args, result):
    lat = args.get("lat")
    h = result.get("horizontal_nt")
    emit("CLIMATE.DECL", req=["REQ-0005"], detail={
        "lat": lat,
        "deg": result.get("deg"),
        "horizontal_nt": h,
        "confidence": result.get("confidence"),
        "low_field": _flag(h is not None and h < 5000.0),
    })


def prove_model_facing(args, result):
    sectors = (args.get("measured") or {}).get("sectors") or []
    values = []
    for s in sectors:
        rings = s.get("rings") or []
        ring = rings[2] if len(rings) > 2 else (rings[-1] if rings else {})
        values.append((ring or {}).get("max_rel_elev_m"))
    facing, why = result if isinstance(result, tuple) else (None, "")
    why = why or ""
    numeric = [v for v in values if isinstance(v, (int, float))]
    south_val = next((v for s, v in zip(sectors, values)
                      if s.get("mountain") == "午" and isinstance(v, (int, float))), None)
    emit("AXIS.MODEL", req=["REQ-0006"], detail={
        "facing": facing,
        "why": why,
        "hill_south": _flag(south_val is not None and numeric
                            and max(numeric) == south_val),
        "all_void": _flag(bool(values) and not numeric),
        "mentions_mountain": _flag("午" in why),
        "why_says_unmeasured": _flag(("пуст" in why) or ("не измерен" in why)),
    })


def prove_load_osm_file(args, result):
    from pathlib import Path
    path = args.get("path")
    raw = b""
    try:
        raw = Path(path).read_bytes()[:2]
    except Exception:
        pass
    n = len((result or {}).get("elements") or [])
    emit("OSM.LOAD", req=["REQ-0007"], detail={
        "path": str(path),
        "is_gzip": _flag(raw == b"\x1f\x8b"),
        "n_elements": n,
        "has_elements": _flag("elements" in (result or {})),
    })


def prove_measure_water(args, result):
    objs = result.get("water") or []
    kinds = sorted({getattr(o, "kind", None) for o in objs if getattr(o, "kind", None)})
    emit("WATER.MEASURE", req=["REQ-0007"], detail={
        "from_payload": _flag(args.get("payload") is not None),
        "error": result.get("water_error"),
        "n_water": len(objs),
        "kinds": kinds,
        "has_culvert": _flag("culvert" in kinds),
    })


def prove_water_metrics_tidal(args, result):
    metrics = result if isinstance(result, list) else []
    n_true = n_null = bad = null_with_source = 0
    thames_known = thames_no_wide = False
    for m in metrics:
        t = getattr(m, "tidal", None)
        src = getattr(m, "tidal_source", None)
        name = getattr(m, "name", "") or ""
        if t is True:
            n_true += 1
            if src not in TIDAL_SOURCES:
                bad += 1
            if "Thames" in name and src == "known_limit":
                thames_known = True
        elif t is None:
            n_null += 1
            if src is not None:
                null_with_source += 1
            if "Thames" in name and getattr(m, "tidal_reason", None) == "no_wide_payload":
                thames_no_wide = True
    emit("WATER.TIDAL", req=["REQ-0008"], detail={
        "n_metrics": len(metrics),
        "n_tidal_true": n_true,
        "n_tidal_null": n_null,
        "bad_source": bad,
        "null_with_source": null_with_source,
        "thames_known_limit": _flag(thames_known),
        "thames_no_wide": _flag(thames_no_wide),
    })


def prove_mountain_sectors(args, result):
    sectors = result if isinstance(result, list) else []
    north = south = None
    for s in sectors:
        name = getattr(s, "name", None)
        if name == "子":
            north = s
        if name == "午":
            south = s
    north_ring = north.rings[0] if north and getattr(north, "rings", None) else {}
    south_ring = south.rings[0] if south and getattr(south, "rings", None) else {}
    nv = north_ring.get("void_share")
    nmax = north_ring.get("max_rel_elev_m")
    emit("TERRAIN.SECTORS", req=["REQ-0009"], detail={
        "n_sectors": len(sectors),
        "north_void": nv,
        "north_void_gt_half": _flag(nv is not None and nv > 0.5),
        "north_max": nmax,
        # выдуманная высота — положительное число в наполовину пустом кольце
        "north_max_not_fabricated": _flag(nmax is None or nmax == 0.0),
        "south_void": south_ring.get("void_share"),
        "south_void_zero": _flag(south_ring.get("void_share") == 0.0),
    })


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:conflict_warning": prove_sea_conflict_warning,
    "geosite.geo:grid_crs": prove_grid_crs,
    "geosite.geo:convergence_deg": prove_convergence_deg,
    "geosite.climate:declination": prove_declination,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
    "geosite.cli:_measure_water": prove_measure_water,
    "geosite.water:measure_water": prove_water_metrics_tidal,
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
}
